from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.models import Piece, RawAsset, ScheduleSlot, VideoVariation
from app.schemas import EditPlanBundle
from app.services.analytics import compute_analytics_summary, import_tiktok_csv, record_metric
from app.services.delivery.exporter import export_variation_package
from app.services.drive_sync import _classify_tooltip, extract_drive_folder_id
from app.services.editor import render_variation
from app.services.planner import apply_edit_plan, generate_offline_plan
from app.services.preparer import generate_storyboard, prepare_asset, probe_media
from app.services.scheduler import generate_smart_schedule
from app.services.subtitles import TimelineMapping, build_ass_subtitles, map_words_to_output_timeline
from app.services.transcriber import compute_speech_intervals, detect_silences


@pytest.fixture()
def db_session(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("WHISPER_ENABLED", "false")
    from app.config import get_settings

    get_settings.cache_clear()

    db_file = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        get_settings.cache_clear()


def _make_synthetic_video(out_path: Path, duration_sec: float = 5.0, vertical: bool = True) -> Path:
    """Creates a synthetic H.264 video with alternating audio tone + silence for real FFmpeg tests."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    size = "720x1280" if vertical else "1280x720"
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"testsrc2=size={size}:rate=30:duration={duration_sec}",
        "-f",
        "lavfi",
        "-i",
        f"aevalsrc='if(lt(mod(t,2.5),1.5),0.15*sin(2*PI*440*t),0)':s=48000:d={duration_sec}",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        str(out_path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return out_path


def test_drive_url_parsing_and_tooltip_classification():
    fid = extract_drive_folder_id("https://drive.google.com/drive/folders/1wQ633RlvdcPILcMXccUsZxTQ6ENfnH6x?usp=sharing")
    assert fid == "1wQ633RlvdcPILcMXccUsZxTQ6ENfnH6x"

    name, kind = _classify_tooltip("Calça Aladim  Shared folder")
    assert name == "Calça Aladim"
    assert kind == "folder"

    name2, kind2 = _classify_tooltip("IMG_2397.MOV Video")
    assert name2 == "IMG_2397.MOV"
    assert kind2 == "video"

    name3, kind3 = _classify_tooltip("IMG_2522.JPG Image")
    assert name3 == "IMG_2522.JPG"
    assert kind3 == "image"


def test_duplicate_filename_dedup_and_media_preparation(db_session, tmp_path: Path):
    """Verifies identical filenames (like 3x IMG_2397.MOV in Vestido preto) stay unique by drive_file_id."""
    piece = Piece(name="Vestido preto", slug="vestido-preto", drive_folder_id="folder_vp")
    db_session.add(piece)
    db_session.flush()

    vid1 = _make_synthetic_video(tmp_path / "raw1.mov", duration_sec=4.5)
    vid2 = _make_synthetic_video(tmp_path / "raw2.mov", duration_sec=4.0)

    a1 = RawAsset(
        piece_id=piece.id,
        drive_file_id="1KXzS7wGT5KGFDhwum_A",
        filename="IMG_2397.MOV",
        media_type="video",
        local_path=str(vid1),
    )
    a2 = RawAsset(
        piece_id=piece.id,
        drive_file_id="1wJ0E5gsNE08_B",
        filename="IMG_2397.MOV",
        media_type="video",
        local_path=str(vid2),
    )
    db_session.add_all([a1, a2])
    db_session.commit()

    prepare_asset(db_session, a1, enable_whisper=False)
    prepare_asset(db_session, a2, enable_whisper=False)

    assert a1.status == "prepared"
    assert a2.status == "prepared"
    assert a1.duration_sec and a1.duration_sec >= 4.0
    assert a1.storyboard_path and Path(a1.storyboard_path).exists()
    assert a1.storyboard_path != a2.storyboard_path

    silences = detect_silences(vid1)
    assert len(silences) >= 1
    active = compute_speech_intervals(4.5, silences)
    assert len(active) >= 1


def test_ass_subtitles_safe_zones_and_word_timeline_mapping(tmp_path: Path):
    words_by_asset = {
        1: [
            {"word": "Ignorar", "start": 2.0, "end": 2.4},  # Falls during hook -> must be hidden (anti-collision)
            {"word": "Olha", "start": 5.1, "end": 5.4},
            {"word": "esse", "start": 5.4, "end": 5.7},
            {"word": "caimento", "start": 5.7, "end": 6.2},
        ]
    }
    # Test 1.2x talking speed timeline projection (Fran's fixed rule)
    timeline = [TimelineMapping(asset_id=1, src_start=1.5, src_end=7.5, out_start=0.0, out_end=5.0, speed=1.2)]
    mapped = map_words_to_output_timeline(words_by_asset, timeline)
    assert len(mapped) == 4
    # (5.1 - 1.5) / 1.2 = 3.0s
    assert mapped[1]["start"] == pytest.approx(3.0, abs=0.01)

    ass_path = build_ass_subtitles(
        output_path=tmp_path / "out.ass",
        total_duration_sec=8.0,
        hook_text="parece loja cara | CALÇA ALADIM | tecido fluido",
        hook_duration_sec=2.8,
        overlay_phrase="TECIDOS LEVES | caimento impecável",
        cta_text="clica aqui no | CARRINHO LARANJA",
        mapped_words=mapped,
        subtitles_enabled=True,
    )
    content = ass_path.read_text(encoding="utf-8")
    assert "PlayResX: 1080" in content
    assert "PlayResY: 1920" in content
    # Symmetric MarginL=90, MarginR=90, MarginV=690 keeps centered subtitles safely above TikTok Shop's 660px cart
    assert ",90,90,690,1" in content
    assert "Montserrat" in content
    assert "HookCard" in content
    assert "CtaBadge" in content
    assert "caimento" in content
    # Anti-collision: word during hook (0.42s..0.75s < 2.8s) must NOT collide with hook
    assert "Ignorar" not in content


def test_fran_estilo_d_graphics_and_lower_body_rules(tmp_path: Path):
    from PIL import Image
    from app.services.fran_graphics import (
        is_lower_body_piece,
        render_fran_cart_arrow_pngs,
        render_fran_highlight_png,
        render_fran_hook_png,
        resolve_fonts_dir,
    )

    fonts_dir = resolve_fonts_dir()
    assert (fonts_dir / "GreatVibes-Regular.ttf").exists()
    assert (fonts_dir / "Montserrat[wght].ttf").exists()
    assert (fonts_dir / "CormorantGaramond-Italic[wght].ttf").exists()

    assert is_lower_body_piece("Calça Aladim") is True
    assert is_lower_body_piece("Saia babado") is True
    assert is_lower_body_piece("Kimono branco e azul") is False
    assert is_lower_body_piece("Vestido preto") is False

    hook_path, hw, hh = render_fran_hook_png(
        "parece loja cara | CALÇA ALADIM | tecido fluido no corpo",
        tmp_path / "hook.png",
        piece_name="Calça Aladim",
    )
    assert hook_path.exists() and hw == 1080 and hh > 150

    hl_path, lw, lh = render_fran_highlight_png(
        "MODELAGEM PREMIUM | ajusta no corpo sem apertar",
        tmp_path / "hl.png",
    )
    assert hl_path.exists() and lw == 1080 and lh > 100

    seta = render_fran_cart_arrow_pngs(
        "clica aqui no | CARRINHO LARANJA",
        tmp_path / "seta_txt.png",
        tmp_path / "seta_arrow.png",
    )
    assert Path(seta["txt_path"]).exists()
    assert Path(seta["arrow_path"]).exists()
    arrow_im = Image.open(seta["arrow_path"])
    assert arrow_im.mode == "RGBA" and arrow_im.size == (230, 250)
    assert seta["txt_y"] < seta["arrow_y"] < 1478


def test_full_neon_plan_render_schedule_and_export(db_session, tmp_path: Path):
    """End-to-end test: Neon EditPlanBundle -> FFmpeg 1080x1920 render -> 5/day anti-repetition calendar -> EDITADOS export."""
    vid_a = _make_synthetic_video(tmp_path / "calca_a.mov", duration_sec=5.0)
    vid_b = _make_synthetic_video(tmp_path / "vestido_b.mov", duration_sec=5.0)

    p1 = Piece(name="Calça Aladim", slug="calca-aladim", drive_folder_id="f1")
    p2 = Piece(name="Vestido azul", slug="vestido-azul", drive_folder_id="f2")
    db_session.add_all([p1, p2])
    db_session.flush()

    a1 = RawAsset(
        piece_id=p1.id,
        drive_file_id="asset_f1_1",
        filename="IMG_0594.MOV",
        media_type="video",
        local_path=str(vid_a),
        duration_sec=5.0,
        width=720,
        height=1280,
        fps=30.0,
        has_audio=True,
        has_speech=True,
        words_json=json.dumps([{"word": "Caimento", "start": 0.5, "end": 1.0}, {"word": "perfeito", "start": 1.0, "end": 1.6}]),
        status="prepared",
    )
    a2 = RawAsset(
        piece_id=p2.id,
        drive_file_id="asset_f2_1",
        filename="IMG_5364.MOV",
        media_type="video",
        local_path=str(vid_b),
        duration_sec=5.0,
        width=720,
        height=1280,
        fps=30.0,
        has_audio=True,
        has_speech=False,
        status="prepared",
    )
    db_session.add_all([a1, a2])
    db_session.commit()

    # 1. Import a Gemini Neon plan
    bundle = EditPlanBundle.model_validate(
        {
            "generated_by": "gemini-neon-antigravity",
            "variations": [
                {
                    "piece_name": "Calça Aladim",
                    "variation_code": "V1_PROVADOR",
                    "title": "Provador real Calça Aladim",
                    "format_type": "talking_head",
                    "audio_mode": "clean_voice",
                    "remove_silences": False,
                    "subtitles_enabled": True,
                    "hook_text": "Olha esse caimento no corpo",
                    "cta_text": "Link no carrinho laranja",
                    "caption": "calça aladim com caimento lindo",
                    "hashtags": ["#calcaaladim", "#tiktokshopbrasil"],
                    "segments": [{"asset_id": a1.id, "start_sec": 0.2, "end_sec": 3.8, "zoom": 1.0}],
                },
                {
                    "piece_name": "Calça Aladim",
                    "variation_code": "V2_VISUAL",
                    "title": "Visual curto Calça Aladim",
                    "format_type": "visual_tryon",
                    "audio_mode": "mute_for_trending",
                    "remove_silences": False,
                    "subtitles_enabled": False,
                    "hook_text": "POV: achado de moda",
                    "overlay_phrase": "Super fluida pro verão",
                    "cta_text": "Link no carrinho",
                    "caption": "achadinho calça aladim",
                    "hashtags": ["#calcaaladim", "#modafeminina"],
                    "segments": [{"asset_id": a1.id, "start_sec": 1.0, "end_sec": 4.2, "zoom": 1.05}],
                },
                {
                    "piece_name": "Vestido azul",
                    "variation_code": "V1_LOOK",
                    "title": "Look Vestido azul",
                    "format_type": "visual_tryon",
                    "audio_mode": "mute_for_trending",
                    "hook_text": "O vestido azul mais lindo do TikTok Shop",
                    "cta_text": "Deixei no carrinho",
                    "caption": "vestido azul fresco",
                    "hashtags": ["#vestidoazul", "#tiktokshopbrasil"],
                    "segments": [{"asset_id": a2.id, "start_sec": 0.3, "end_sec": 3.5, "zoom": 1.0}],
                },
            ],
        }
    )
    applied = apply_edit_plan(db_session, bundle)
    assert applied["created"] == 3

    # 2. Real FFmpeg render on all 3 variations
    for vid in applied["variation_ids"]:
        rendered = render_variation(db_session, vid)
        assert rendered.status == "ready"
        assert rendered.render_path and Path(rendered.render_path).exists()
        assert rendered.thumb_path and Path(rendered.thumb_path).exists()
        probe = probe_media(Path(rendered.render_path))
        assert probe.width == 1080
        assert probe.height == 1920
        assert probe.duration_sec >= 2.5

    # 3. Smart schedule enforcing >= 36h between same-piece variations
    sched = generate_smart_schedule(
        db_session,
        posts_per_day=5,
        min_hours_between_same_piece=36,
        start_date_str="2026-12-10",
    )
    assert sched["scheduled_count"] == 3

    slots = db_session.query(ScheduleSlot).order_by(ScheduleSlot.scheduled_at.asc()).all()
    p1_times = [
        s.scheduled_at
        for s in slots
        if db_session.get(VideoVariation, s.variation_id).piece_id == p1.id
    ]
    assert len(p1_times) == 2
    gap_hours = abs((p1_times[1] - p1_times[0]).total_seconds()) / 3600.0
    assert gap_hours >= 36.0

    # 4. Export EDITADOS package + posting sheet
    first_var = db_session.get(VideoVariation, applied["variation_ids"][0])
    exported = export_variation_package(db_session, first_var, slot=slots[0])
    assert Path(exported["mp4_path"]).exists()
    sheet_content = Path(exported["sheet_path"]).read_text(encoding="utf-8")
    assert "CARRINHO DO TIKTOK SHOP" in sheet_content
    assert "Calça Aladim" in sheet_content


def test_offline_planner_and_analytics_feedback_loop(db_session, tmp_path: Path):
    vid = _make_synthetic_video(tmp_path / "saia.mov", duration_sec=8.0)
    p = Piece(name="Saia babado", slug="saia-babado", drive_folder_id="fs1")
    db_session.add(p)
    db_session.flush()
    a = RawAsset(
        piece_id=p.id,
        drive_file_id="asset_saia_1",
        filename="IMG_0722.MOV",
        media_type="video",
        local_path=str(vid),
        duration_sec=8.0,
        has_audio=True,
        has_speech=False,
        status="prepared",
    )
    db_session.add(a)
    db_session.commit()

    plan = generate_offline_plan(db_session, piece_ids=[p.id], variations_per_piece=3)
    assert len(plan.variations) == 3
    codes = {v.variation_code for v in plan.variations}
    assert len(codes) == 3

    # Record metrics + CSV import and verify feedback loop rankings
    record_metric(
        db_session,
        {
            "piece_name": "Saia babado",
            "format_type": "talking_head",
            "hook_text": "Olha esse caimento real",
            "posted_at": datetime(2026, 12, 2, 20, 15, tzinfo=timezone.utc),
            "posted_hour": 20,
            "views": 18500,
            "retention_3s_pct": 64.5,
            "product_clicks": 420,
            "orders": 19,
            "gmv_brl": 1890.0,
            "commission_brl": 226.8,
        },
    )
    csv_sample = (
        "piece_name,format_type,hook_text,posted_hour,views,retention_3s_pct,product_clicks,orders,gmv_brl\n"
        "Calça Aladim,visual_tryon,POV achadinho chic,12,9200,58.0,160,7,680.50\n"
    )
    imp = import_tiktok_csv(db_session, csv_sample)
    assert imp["imported"] == 1

    summary = compute_analytics_summary(db_session)
    assert summary["total_records"] == 2
    assert summary["totals"]["orders"] == 26
    assert summary["top_formats"][0]["format_type"] == "talking_head"
    assert summary["top_hours"][0]["hour"] == 20
    assert any("talking_head" in line for line in summary["creative_guidance_for_neon"])


def test_fastapi_endpoints_smoke(db_session):
    def override_db():
        yield db_session

    app.dependency_overrides[get_db] = override_db
    try:
        client = TestClient(app)
        r_health = client.get("/api/health")
        assert r_health.status_code == 200
        assert r_health.json()["status"] == "ok"

        r_home = client.get("/")
        assert r_home.status_code == 200
        assert "Fran Calheira" in r_home.text

        r_pb = client.get("/api/docs/playbook")
        assert r_pb.status_code == 200
        assert "Safe Zones" in r_pb.text

        r_pieces = client.get("/api/pieces")
        assert r_pieces.status_code == 200
        assert "pieces" in r_pieces.json()

        r_sched = client.get("/api/schedule")
        assert r_sched.status_code == 200
        assert "days" in r_sched.json()
    finally:
        app.dependency_overrides.clear()


def test_optional_vps_basic_auth(db_session, monkeypatch: pytest.MonkeyPatch):
    import base64
    from app.config import get_settings

    monkeypatch.setenv("PANEL_USERNAME", "fran")
    monkeypatch.setenv("PANEL_PASSWORD", "segredo123")
    get_settings.cache_clear()

    def override_db():
        yield db_session

    app.dependency_overrides[get_db] = override_db
    try:
        client = TestClient(app)
        # Health remains accessible
        assert client.get("/api/health").status_code == 200
        # Panel & API require auth when PANEL_PASSWORD is set
        assert client.get("/").status_code == 401
        assert client.get("/api/pieces").status_code == 401

        token = base64.b64encode(b"fran:segredo123").decode("ascii")
        ok_resp = client.get("/api/pieces", headers={"Authorization": f"Basic {token}"})
        assert ok_resp.status_code == 200
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()


def test_unplanned_pieces_detection_for_automation(db_session):
    from app.services.watcher import get_unplanned_pieces

    p1 = Piece(name="Peça Nova", slug="peca-nova", drive_folder_id="f_new")
    p2 = Piece(name="Peça Já Editada", slug="peca-ja-editada", drive_folder_id="f_done")
    db_session.add_all([p1, p2])
    db_session.flush()

    db_session.add_all(
        [
            RawAsset(piece_id=p1.id, drive_file_id="a_new_1", filename="IMG_1.MOV", media_type="video", status="prepared"),
            RawAsset(piece_id=p2.id, drive_file_id="a_done_1", filename="IMG_2.MOV", media_type="video", status="prepared"),
            VideoVariation(piece_id=p2.id, variation_code="V1", title="Já pronta", segments_json="[]"),
        ]
    )
    db_session.commit()

    pending = get_unplanned_pieces(db_session)
    assert len(pending) == 1
    assert pending[0]["piece_name"] == "Peça Nova"


def test_sqlite_auto_migration_adds_creatok_columns(tmp_path: Path):
    """Ensures existing VPS SQLite databases upgrade cleanly with new CreatOK columns without losing rows."""
    from sqlalchemy import inspect, text
    from app.database import init_db

    legacy_db = tmp_path / "legacy_vps.db"
    eng = create_engine(f"sqlite:///{legacy_db}", connect_args={"check_same_thread": False})
    with eng.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE pieces ("
                "id INTEGER PRIMARY KEY, name VARCHAR(255) NOT NULL, slug VARCHAR(255) NOT NULL, "
                "status VARCHAR(40) DEFAULT 'discovered')"
            )
        )
        conn.execute(
            text(
                "CREATE TABLE schedule_slots ("
                "id INTEGER PRIMARY KEY, variation_id INTEGER NOT NULL, scheduled_at DATETIME NOT NULL, "
                "status VARCHAR(40) DEFAULT 'scheduled')"
            )
        )
        conn.execute(text("INSERT INTO pieces (id, name, slug) VALUES (1, 'Kimono', 'kimono')"))

    init_db(target_engine=eng)

    insp = inspect(eng)
    piece_cols = {c["name"] for c in insp.get_columns("pieces")}
    slot_cols = {c["name"] for c in insp.get_columns("schedule_slots")}
    assert "creatok_product_id" in piece_cols
    assert "creatok_product_title" in piece_cols
    assert "creatok_job_id" in slot_cols
    assert "creatok_music_title" in slot_cols

    with eng.connect() as conn:
        row = conn.execute(text("SELECT name FROM pieces WHERE id = 1")).fetchone()
        assert row is not None and row[0] == "Kimono"


def test_creatok_auto_match_and_shop_envelope_voice_protection():
    from datetime import timedelta
    from app.services.delivery.creatok_publisher import (
        _extract_product_image,
        auto_match_piece_product,
        build_creatok_shop_envelope,
    )

    # Image extraction across common TikTok Shop / CreatOK payload shapes
    assert _extract_product_image({"image_url": "https://cdn.example.com/a.jpg"}) == "https://cdn.example.com/a.jpg"
    assert (
        _extract_product_image({"main_images": [{"url_list": ["https://p16-oec-va.ibyteimg.com/tos-maliva/dress.webp"]}]})
        == "https://p16-oec-va.ibyteimg.com/tos-maliva/dress.webp"
    )

    catalog = [
        {"product_id": "17291001", "product_title": "Vestido Longo Midi Linho Preto Elegante"},
        {"product_id": "17291002", "product_title": "Calça Aladim Feminina Fluida Pantalona Verão"},
        {"product_id": "17291003", "product_title": "Kimono Estampado Branco e Azul Praia"},
    ]
    matched = auto_match_piece_product("Calça Aladim", catalog)
    assert matched is not None
    assert matched["product_id"] == "17291002"

    matched2 = auto_match_piece_product("Kimono branco e azul", catalog)
    assert matched2 is not None
    assert matched2["product_id"] == "17291003"

    no_match = auto_match_piece_product("Bota Couro Caramelo Inverno", catalog)
    assert no_match is None

    # Must NOT link wrong-color dress
    wrong_color = auto_match_piece_product(
        "Vestido preto",
        [{"product_id": "99", "product_title": "Vestido Longo Azul Fluido"}],
    )
    assert wrong_color is None

    # Must NOT guess when two black dresses tie closely (leaves for visual photo confirmation)
    ambiguous = auto_match_piece_product(
        "Vestido preto",
        [
            {"product_id": "101", "product_title": "Vestido Preto Curto Tubinho"},
            {"product_id": "102", "product_title": "Vestido Preto Longo Fenda"},
        ],
    )
    assert ambiguous is None

    future_dt = datetime.now(timezone.utc) + timedelta(days=3)
    sample_music = {"music_id": "7412345678", "title": "Aesthetic Fashion BR"}

    # Visual muted video -> attaches official music + BRT schedule + is_ai_generated=False
    env_visual = build_creatok_shop_envelope(
        connection_uid="conn_fran_br",
        idempotency_key="fran_v1_abc",
        file_id="v_file_001",
        file_kind="video_file",
        product_id="17291002",
        product_title="Calça Aladim Feminina Fluida",
        caption="achadinho calça aladim #tiktokshopbrasil",
        audio_mode="mute_for_trending",
        scheduled_at_utc=future_dt,
        selected_music=sample_music,
    )
    assert env_visual["kind"] == "tiktok_shop_video"
    assert env_visual["timezone"] == "BRT"
    assert env_visual["provider_options"]["is_ai_generated"] is False
    assert env_visual["provider_options"]["selected_music"] == sample_music
    assert "schedule" in env_visual and env_visual["schedule"]["at"] > 0

    # Talking-head video -> MUST NEVER attach selected_music so Fran's voice stays intact
    env_voice = build_creatok_shop_envelope(
        connection_uid="conn_fran_br",
        idempotency_key="fran_v2_def",
        file_id="v_file_002",
        file_kind="video_file",
        product_id="17291002",
        product_title="Calça Aladim Feminina Fluida",
        caption="provador real falando da calça",
        audio_mode="clean_voice",
        scheduled_at_utc=None,
        selected_music=sample_music,
    )
    assert "selected_music" not in env_voice["provider_options"]
    assert "schedule" not in env_voice


def test_creatok_publish_end_to_end_mocked(db_session, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from datetime import timedelta
    from app.services.delivery import creatok_publisher as cp

    mp4_path = tmp_path / "calca_v2.mp4"
    mp4_path.write_bytes(b"fake-mp4-data")

    piece = Piece(name="Calça Aladim", slug="calca-aladim", drive_folder_id="f_ck")
    db_session.add(piece)
    db_session.flush()

    var = VideoVariation(
        piece_id=piece.id,
        variation_code="V2_VISUAL",
        title="Look Calça Aladim",
        format_type="visual_tryon",
        audio_mode="mute_for_trending",
        caption="calça aladim linda no corpo",
        hashtags_json=json.dumps(["#calcaaladim", "#tiktokshopbrasil"]),
        segments_json="[]",
        render_path=str(mp4_path),
        status="scheduled",
    )
    db_session.add(var)
    db_session.flush()

    slot = ScheduleSlot(
        variation_id=var.id,
        scheduled_at=datetime.now(timezone.utc) + timedelta(days=2),
        slot_label="Noite",
        status="scheduled",
    )
    db_session.add(slot)
    db_session.commit()

    captured_envelope: dict = {}

    def fake_run_creatok(args: list[str], timeout_sec: int = 180) -> dict:
        cmd_key = " ".join(args[:3])
        if cmd_key == "auth status":
            return {"ok": True, "data": {"authenticated": True, "credential_kind": "oauth"}}
        if cmd_key == "publish connection list":
            return {"ok": True, "data": {"connections": [{"uid": "conn_fran_br", "platform": "tiktok_shop", "region": "BR"}]}}
        if cmd_key == "publish product list":
            return {
                "ok": True,
                "data": {
                    "products": [
                        {"product_id": "17291002", "product_title": "Calça Aladim Feminina Fluida"}
                    ]
                },
            }
        if cmd_key == "publish music trending":
            return {
                "ok": True,
                "data": {"items": [{"music_id": "m_99", "title": "Aesthetic Fashion BR"}]},
            }
        if cmd_key == "assets create --type":
            return {"ok": True, "data": {"file": {"objectKey": "oss/fran/video_123.mp4"}}}
        if cmd_key == "publish video prepare":
            file_idx = args.index("--file") + 1
            prep_payload = json.loads(Path(args[file_idx]).read_text(encoding="utf-8"))
            assert prep_payload["object_key"] == "oss/fran/video_123.mp4"
            assert int(prep_payload["file_size"]) > 0
            assert prep_payload["file_name"].endswith(".mp4")
            return {"ok": True, "data": {"file_id": "vid_file_777", "file_kind": "video_file"}}
        if cmd_key == "publish job submit":
            file_idx = args.index("--file") + 1
            captured_envelope.update(json.loads(Path(args[file_idx]).read_text(encoding="utf-8")))
            return {"ok": True, "data": {"job": {"job_id": "job_fran_999"}}}
        raise AssertionError(f"Unexpected creatok CLI args: {args}")

    monkeypatch.setattr(cp, "_find_creatok_bin", lambda: "/usr/local/bin/creatok")
    monkeypatch.setattr(cp, "_run_creatok", fake_run_creatok)
    monkeypatch.setattr(cp, "fetch_tokchart_brazil", lambda limit=12: [{"title": "Hit Viral BR", "source": "tokchart_br"}])

    res = cp.publish_variation_via_creatok(db_session, var, slot=slot)
    assert res["job_id"] == "job_fran_999"
    assert res["product_id"] == "17291002"
    assert res["music_title"] == "Aesthetic Fashion BR"
    assert res["scheduled"] is True

    # Verify DB persistence & strict envelope contract
    db_session.refresh(piece)
    db_session.refresh(slot)
    db_session.refresh(var)
    assert piece.creatok_product_id == "17291002"
    assert slot.creatok_job_id == "job_fran_999"
    assert slot.creatok_music_title == "Aesthetic Fashion BR"
    assert slot.status == "scheduled_creatok"
    assert var.status == "delivered"
    assert captured_envelope["timezone"] == "BRT"
    assert captured_envelope["provider_options"]["is_ai_generated"] is False
    assert captured_envelope["provider_options"]["selected_music"]["music_id"] == "m_99"
    assert "schedule" in captured_envelope

    # Verify FastAPI CreatOK endpoints
    def override_db():
        yield db_session

    app.dependency_overrides[get_db] = override_db
    try:
        client = TestClient(app)
        st = client.get("/api/delivery/status").json()
        assert st["creatok"]["authenticated"] is True
        assert st["creatok"]["connection_uid"] == "conn_fran_br"

        mus = client.get("/api/delivery/creatok/music").json()
        assert len(mus["official_selectable_music"]) == 1
        assert mus["tokchart_brazil_radar"][0]["title"] == "Hit Viral BR"

        # Clear entire calendar and ensure slot is removed while rendered variation resets to ready
        clr = client.delete("/api/schedule")
        assert clr.status_code == 200
        assert clr.json()["cleared_count"] == 1
        assert client.get("/api/schedule").json()["total_slots"] == 0
        db_session.refresh(var)
        assert var.status == "ready"
        assert var.render_path == str(mp4_path)
    finally:
        app.dependency_overrides.clear()


def test_never_mute_talking_segments_guardrail(db_session):
    from app.services.planner import fix_muted_talking_variations

    piece = Piece(name="Vestido Falado", slug="vestido-falado", drive_folder_id="f_talk")
    db_session.add(piece)
    db_session.flush()

    talking_words = [
        {"word": "Olha", "start": 1.0, "end": 1.3},
        {"word": "esse", "start": 1.3, "end": 1.6},
        {"word": "caimento", "start": 1.6, "end": 2.1},
        {"word": "maravilhoso", "start": 2.1, "end": 2.7},
        {"word": "no", "start": 2.7, "end": 2.9},
        {"word": "corpo", "start": 2.9, "end": 3.4},
    ]
    a_talk = RawAsset(
        piece_id=piece.id,
        drive_file_id="a_talk_1",
        filename="IMG_TALK.MOV",
        media_type="video",
        duration_sec=10.0,
        has_audio=True,
        has_speech=True,
        speech_ratio=0.7,
        words_json=json.dumps(talking_words),
        status="prepared",
    )
    a_silent = RawAsset(
        piece_id=piece.id,
        drive_file_id="a_sil_1",
        filename="IMG_SIL.MOV",
        media_type="video",
        duration_sec=8.0,
        has_audio=True,
        has_speech=False,
        speech_ratio=0.0,
        words_json="[]",
        status="prepared",
    )
    db_session.add_all([a_talk, a_silent])
    db_session.commit()

    # 1. Attempting to mute a segment where Fran is speaking -> auto-protected to clean_voice!
    bundle = EditPlanBundle.model_validate(
        {
            "generated_by": "gemini-neon-antigravity",
            "variations": [
                {
                    "piece_name": "Vestido Falado",
                    "variation_code": "V2_BAD_MUTE",
                    "title": "Tentativa muda errada",
                    "format_type": "visual_tryon",
                    "audio_mode": "mute_for_trending",
                    "subtitles_enabled": False,
                    "segments": [{"asset_id": a_talk.id, "start_sec": 0.5, "end_sec": 5.0}],
                },
                {
                    "piece_name": "Vestido Falado",
                    "variation_code": "V3_TRUE_VISUAL",
                    "title": "Visual real sem fala",
                    "format_type": "visual_tryon",
                    "audio_mode": "mute_for_trending",
                    "subtitles_enabled": False,
                    "segments": [{"asset_id": a_silent.id, "start_sec": 0.5, "end_sec": 5.0}],
                },
            ],
        }
    )
    res = apply_edit_plan(db_session, bundle)
    assert len(res["auto_fixed_audio"]) == 1

    v_bad = db_session.query(VideoVariation).filter_by(variation_code="V2_BAD_MUTE").first()
    v_vis = db_session.query(VideoVariation).filter_by(variation_code="V3_TRUE_VISUAL").first()
    assert v_bad.audio_mode == "clean_voice"
    assert v_bad.subtitles_enabled is True
    assert v_vis.audio_mode == "mute_for_trending"

    # 2. Simulate legacy muted-talking row already in VPS DB -> fix_muted_talking_variations repairs it!
    v_bad.audio_mode = "mute_for_trending"
    v_bad.subtitles_enabled = False
    db_session.commit()

    fixed = fix_muted_talking_variations(db_session)
    assert len(fixed) == 1
    assert fixed[0]["variation_id"] == v_bad.id
    db_session.refresh(v_bad)
    assert v_bad.audio_mode == "clean_voice"
    assert v_bad.subtitles_enabled is True


def test_split_multi_piece_folder_and_drive_resync_protection(db_session, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Splitting 'Silva Braz' creates independent pieces, hides the empty container, and survives Drive re-syncs."""
    from app.services import drive_sync as ds
    from app.services.planner import split_piece_into_groups
    from app.services.watcher import get_unplanned_pieces

    container = Piece(
        name="Silva Braz",
        slug="silva-braz",
        drive_folder_id="folder_sb",
        drive_url="https://drive.google.com/drive/folders/folder_sb",
        status="prepared",
    )
    db_session.add(container)
    db_session.flush()

    f1 = tmp_path / "sb1.mov"
    f2 = tmp_path / "sb2.mov"
    f3 = tmp_path / "sb3.mov"
    for f in (f1, f2, f3):
        f.write_bytes(b"fake-video")

    a1 = RawAsset(piece_id=container.id, drive_file_id="df_sb_1", filename="IMG_1.MOV", media_type="video", local_path=str(f1), status="prepared")
    a2 = RawAsset(piece_id=container.id, drive_file_id="df_sb_2", filename="IMG_2.MOV", media_type="video", local_path=str(f2), status="prepared")
    a3 = RawAsset(piece_id=container.id, drive_file_id="df_sb_3", filename="IMG_3.MOV", media_type="video", local_path=str(f3), status="prepared")
    db_session.add_all([a1, a2, a3])
    db_session.flush()

    stale_var = VideoVariation(
        piece_id=container.id,
        variation_code="V1_MIXED",
        title="Misturado antigo",
        segments_json=json.dumps([{"asset_id": a1.id, "start_sec": 0.0, "end_sec": 5.0}]),
        status="ready",
    )
    db_session.add(stale_var)
    db_session.commit()

    # 1. Split into 2 distinct clothing pieces
    res = split_piece_into_groups(
        db_session,
        source_piece=container,
        groups=[
            {"piece_name": "Silvia Braz - Vestido Bege", "asset_ids": [a1.id, a2.id]},
            {"piece_name": "Silvia Braz - Conjunto Linho", "asset_ids": [a3.id]},
        ],
        clear_old_variations=True,
    )
    assert res["source_status"] == "split"
    assert res["remaining_assets"] == 0
    assert res["removed_old_variations"] == 1
    assert len(res["pieces"]) == 2

    # 2. Unplanned queue only shows the 2 real child pieces (NOT the emptied container)
    unplanned_names = [p["piece_name"] for p in get_unplanned_pieces(db_session)]
    assert "Silva Braz" not in unplanned_names
    assert "Silvia Braz - Vestido Bege" in unplanned_names
    assert "Silvia Braz - Conjunto Linho" in unplanned_names

    # 3. API GET /api/pieces hides the emptied split container by default
    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        resp = client.get("/api/pieces")
        assert resp.status_code == 200
        api_names = [p["name"] for p in resp.json()["pieces"]]
        assert "Silva Braz" not in api_names
        assert set(api_names) == {"Silvia Braz - Vestido Bege", "Silvia Braz - Conjunto Linho"}
    finally:
        app.dependency_overrides.pop(get_db, None)

    # 4. Re-syncing the exact same Google Drive folder must NEVER duplicate or pull assets back!
    def _fake_list_drive(fid: str):
        if fid == "root_folder_12345":
            return [ds.DriveEntry(file_id="folder_sb", name="Silva Braz", kind="folder")]
        if fid == "folder_sb":
            return [
                ds.DriveEntry(file_id="df_sb_1", name="IMG_1.MOV", kind="video"),
                ds.DriveEntry(file_id="df_sb_2", name="IMG_2.MOV", kind="video"),
                ds.DriveEntry(file_id="df_sb_3", name="IMG_3.MOV", kind="video"),
            ]
        return []

    monkeypatch.setattr(ds, "list_drive_folder", _fake_list_drive)
    sync_res = ds.sync_drive_root(
        db_session,
        drive_url="https://drive.google.com/drive/folders/root_folder_12345",
        download_files=True,
    )
    assert sync_res["assets_added"] == 0
    db_session.refresh(container)
    db_session.refresh(a1)
    db_session.refresh(a3)
    assert container.status == "split"
    assert a1.piece_id != container.id
    assert a3.piece_id != container.id

    # 5. If Fran later drops a brand-new 4th file into Silva Braz on Drive, it wakes up automatically!
    def _fake_list_drive_with_new(fid: str):
        if fid == "root_folder_12345":
            return [ds.DriveEntry(file_id="folder_sb", name="Silva Braz", kind="folder")]
        if fid == "folder_sb":
            return [
                ds.DriveEntry(file_id="df_sb_1", name="IMG_1.MOV", kind="video"),
                ds.DriveEntry(file_id="df_sb_2", name="IMG_2.MOV", kind="video"),
                ds.DriveEntry(file_id="df_sb_3", name="IMG_3.MOV", kind="video"),
                ds.DriveEntry(file_id="df_sb_4_NEW", name="IMG_4.MOV", kind="video"),
            ]
        return []

    monkeypatch.setattr(ds, "list_drive_folder", _fake_list_drive_with_new)
    sync_res_new = ds.sync_drive_root(
        db_session,
        drive_url="https://drive.google.com/drive/folders/root_folder_12345",
        download_files=False,
    )
    assert sync_res_new["assets_added"] == 1
    db_session.refresh(container)
    assert container.status == "discovered"
    assert "Silva Braz" in [p["piece_name"] for p in get_unplanned_pieces(db_session)]


def test_speech_safe_cuts_sentence_snapping_and_ptbr_subtitles(db_session):
    """Ensures talking cuts never clip mid-word, endings complete the sentence, and fashion typos are fixed."""
    from app.services.editor import (
        _expand_segments_with_silence_removal,
        _snap_segments_to_speech_boundaries,
    )
    from app.services.subtitles import normalize_ptbr_fashion_word

    piece = Piece(name="Calça Aladim", slug="calca-aladim")
    db_session.add(piece)
    db_session.flush()

    words = [
        {"word": "Olha", "start": 1.0, "end": 1.3},
        {"word": "essa", "start": 1.35, "end": 1.6},
        {"word": "calça", "start": 1.65, "end": 2.0},
        {"word": "aladinho", "start": 2.05, "end": 2.5},
        {"word": "de", "start": 2.55, "end": 2.7},
        {"word": "vizcose.", "start": 2.75, "end": 3.2},
        # 1.2s genuine dead pause here (3.2 -> 4.4)
        {"word": "Ela", "start": 4.4, "end": 4.65},
        {"word": "veste", "start": 4.7, "end": 5.05},
        {"word": "super", "start": 5.1, "end": 5.45},
        {"word": "bem", "start": 5.5, "end": 5.8},
        {"word": "no", "start": 5.85, "end": 6.0},
        {"word": "corpo!", "start": 6.05, "end": 6.5},
    ]
    asset = RawAsset(
        piece_id=piece.id,
        drive_file_id="df_speech_safe_1",
        filename="IMG_TALK.MOV",
        media_type="video",
        duration_sec=8.0,
        has_audio=True,
        has_speech=True,
        words_json=json.dumps(words),
        # Simulate aggressive legacy silencedetect that falsely flagged 1.5..1.8 right inside speech!
        silences_json=json.dumps([{"start": 1.5, "end": 1.85, "duration": 0.35}]),
        status="prepared",
    )
    db_session.add(asset)
    db_session.commit()

    assets_map = {asset.id: asset}

    # 1. Segment starts mid-word (1.15 inside "Olha" 1.0..1.3) and ends mid-sentence (5.2 inside "super" before "bem no corpo!")
    raw_segs = [{"asset_id": asset.id, "start_sec": 1.15, "end_sec": 5.2, "zoom": 1.0}]
    snapped = _snap_segments_to_speech_boundaries(raw_segs, assets_map, audio_mode="clean_voice")
    assert snapped[0]["start_sec"] <= 1.0  # Pulled back before "Olha"
    assert snapped[0]["end_sec"] >= 6.5    # Extended to complete "...no corpo!" + breathing tail

    # 2. Word-shielded silence removal ignores the false 1.5..1.85 silence inside speech,
    #    and ONLY splits on the real 1.2s pause (3.2 -> 4.4) with generous breathing padding!
    expanded = _expand_segments_with_silence_removal(
        snapped,
        assets_map=assets_map,
        remove_silences=True,
        pad_sec=0.18,
        min_pause_sec=0.55,
        allow_zoom=False,
    )
    assert len(expanded) == 2
    assert expanded[0]["start_sec"] <= 1.0
    assert expanded[0]["end_sec"] >= 3.35   # Includes "vizcose." + tail
    assert expanded[1]["start_sec"] <= 4.26 # Includes lead-in before "Ela"
    assert expanded[1]["end_sec"] >= 6.65   # Includes "corpo!" + tail

    # 3. PT-BR fashion subtitle normalizer fixes recurring Whisper mistakes while preserving punctuation
    assert normalize_ptbr_fashion_word("vizcose.") == "viscose."
    assert normalize_ptbr_fashion_word("aladinho,") == "Aladim,"
    assert normalize_ptbr_fashion_word("petite") == "Petit"
    assert normalize_ptbr_fashion_word("barrel!") == "Ballon!"
    assert normalize_ptbr_fashion_word("tique-toque") == "TikTok"


def test_split_single_video_into_two_pieces_and_resync_protection(db_session, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Cuts 1 multi-outfit video file into 2 independent Piece rows with separate carts and survives Drive re-sync."""
    from app.services import drive_sync as ds
    from app.services.planner import split_asset_by_time
    from app.services.watcher import get_unplanned_pieces

    vid = _make_synthetic_video(tmp_path / "duas_calcas.mov", duration_sec=6.0)
    container = Piece(
        name="Duas Calças",
        slug="duas-calcas",
        drive_folder_id="folder_2calcas",
        status="prepared",
    )
    db_session.add(container)
    db_session.flush()

    asset = RawAsset(
        piece_id=container.id,
        drive_file_id="df_two_pants_1",
        filename="IMG_DUAS_CALCAS.MOV",
        media_type="video",
        local_path=str(vid),
        duration_sec=6.0,
        has_audio=True,
        status="prepared",
    )
    db_session.add(asset)
    db_session.commit()

    res = split_asset_by_time(
        db_session,
        asset_id=asset.id,
        parts=[
            {"piece_name": "Calça Aladim Preta", "start_sec": 0.0, "end_sec": 2.8},
            {"piece_name": "Calça Wide Leg Bege", "start_sec": 3.0, "end_sec": 5.8},
        ],
        clear_old_variations=True,
        prepare_new=True,
        enable_whisper=False,
    )
    assert res["source_piece_status"] == "split"
    assert res["remaining_active_assets"] == 0
    assert len(res["parts"]) == 2
    for part in res["parts"]:
        assert Path(part["local_path"]).exists()

    unplanned_names = [p["piece_name"] for p in get_unplanned_pieces(db_session)]
    assert "Duas Calças" not in unplanned_names
    assert "Calça Aladim Preta" in unplanned_names
    assert "Calça Wide Leg Bege" in unplanned_names

    # Re-syncing Drive must NOT re-add the original df_two_pants_1!
    def _fake_list_drive(fid: str):
        if fid == "root_folder_99999":
            return [ds.DriveEntry(file_id="folder_2calcas", name="Duas Calças", kind="folder")]
        if fid == "folder_2calcas":
            return [ds.DriveEntry(file_id="df_two_pants_1", name="IMG_DUAS_CALCAS.MOV", kind="video")]
        return []

    monkeypatch.setattr(ds, "list_drive_folder", _fake_list_drive)
    sync_res = ds.sync_drive_root(
        db_session,
        drive_url="https://drive.google.com/drive/folders/root_folder_99999",
        download_files=False,
    )
    assert sync_res["assets_added"] == 0
    db_session.refresh(container)
    assert container.status == "split"


