/* ==========================================================================
   Fran Calheira · TikTok Shop Studio — Admin Express Controller
   ========================================================================== */

const state = {
  pieces: [],
  variations: [],
  schedule: { days: [], slots: [], total_slots: 0 },
  analytics: null,
  records: [],
  settings: {},
  deliveryStatus: null,
  docs: { playbook: "", fran: "" },
  selectedVariations: new Set(),
  reviewStatusFilter: "",
  cartFilter: "all",
  creatokProducts: [],
  officialMusicTracks: [],
  radarTracks: [],
  activeMusicAudio: null,
};

const FORMAT_LABELS = {
  talking_head: "Falado · 1,2x",
  visual_tryon: "Visual",
  detail_closeup: "Detalhe",
  problem_solution: "Dor → Solução",
  styling_multi: "Coleção",
};

const STATUS_META = {
  discovered: { label: "No Drive", cls: "" },
  downloaded: { label: "Baixado", cls: "tag-amber" },
  prepared: { label: "Pronto p/ IA", cls: "tag-sage" },
  planned: { label: "Sem Render", cls: "tag-amber" },
  rendering: { label: "Renderizando...", cls: "tag-accent" },
  ready: { label: "Pronto", cls: "tag-accent" },
  approved: { label: "Aprovado", cls: "tag-sage" },
  scheduled: { label: "Na Agenda", cls: "tag-sage" },
  scheduled_creatok: { label: "No TikTok Shop", cls: "tag-sage" },
  delivered: { label: "No TikTok Shop", cls: "tag-sage" },
  posted: { label: "Postado", cls: "tag-sage" },
  notified: { label: "Telegram", cls: "tag-sage" },
  error: { label: "Erro", cls: "tag-danger" },
};

async function api(path, options = {}) {
  const res = await fetch(path, options);
  const ct = res.headers.get("content-type") || "";
  const data = ct.includes("application/json") ? await res.json() : await res.text();
  if (!res.ok) {
    const msg = typeof data === "object" && data.detail ? data.detail : String(data || res.statusText);
    throw new Error(msg);
  }
  return data;
}

function toast(message, isError = false) {
  const region = document.getElementById("toast-region");
  const el = document.createElement("div");
  el.className = `toast${isError ? " error" : ""}`;
  el.textContent = message;
  region.appendChild(el);
  setTimeout(() => el.remove(), 4200);
}

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function tagHtml(status) {
  const meta = STATUS_META[status] || { label: status, cls: "" };
  return `<span class="tag ${meta.cls}">${esc(meta.label)}</span>`;
}

function openModal(id) {
  document.getElementById(id).classList.remove("hidden");
}

function stopMusicPreview() {
  if (state.activeMusicAudio) {
    try {
      state.activeMusicAudio.pause();
      state.activeMusicAudio.src = "";
    } catch {
      // ignore
    }
    state.activeMusicAudio = null;
  }
  document.querySelectorAll(".btn-music-play.playing").forEach((b) => {
    b.classList.remove("playing");
    b.textContent = "▶ Ouvir";
  });
}

function closeModal(id) {
  if (id === "modal-preview") {
    stopMusicPreview();
  }
  if (id === "modal-edit-var") {
    const vid = document.getElementById("edit-var-video");
    if (vid) {
      _detachPairedMusic(vid);
      try {
        vid.pause();
        vid.removeAttribute("src");
        vid.load();
      } catch {
        // ignore
      }
    }
  }
  document.getElementById(id).classList.add("hidden");
}

function pieceById(id) {
  return state.pieces.find((p) => p.id === id) || null;
}

/* --- Navigation --- */
function switchTab(tab) {
  document.querySelectorAll(".nav-item").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === tab);
  });
  document.querySelectorAll(".tab-panel").forEach((p) => {
    p.classList.toggle("active", p.id === `panel-${tab}`);
  });
}

/* --- Data Loading --- */
async function refreshAll() {
  await Promise.all([
    loadSettings(),
    loadDeliveryStatus(),
    loadPieces(),
    loadVariations(),
    loadSchedule(),
    loadAnalytics(),
  ]);
  renderAttentionBar();
}

async function loadSettings() {
  const data = await api("/api/settings");
  state.settings = data.values || {};
  const form = document.getElementById("form-settings");
  if (form) {
    Object.entries(state.settings).forEach(([k, v]) => {
      if (form.elements[k]) form.elements[k].value = v ?? "";
    });
  }
  const ppd = document.getElementById("sched-ppd");
  if (ppd && state.settings.posts_per_day) ppd.value = state.settings.posts_per_day;
  const gap = document.getElementById("sched-gap");
  if (gap && state.settings.min_hours_between_same_piece) {
    gap.value = state.settings.min_hours_between_same_piece;
  }
}

async function loadDeliveryStatus() {
  const st = await api("/api/delivery/status");
  state.deliveryStatus = st;
  const setDot = (id, on) => {
    const dot = document.querySelector(`#${id} .dot`);
    if (dot) dot.classList.toggle("on", Boolean(on));
  };
  setDot("dot-creatok", st.creatok && st.creatok.authenticated && st.creatok.connection_uid);
  setDot("dot-telegram", st.telegram_configured);
}

async function loadPieces() {
  const data = await api("/api/pieces");
  state.pieces = data.pieces || [];
  const unlinked = state.pieces.filter((p) => !p.creatok_product_id).length;
  const badge = document.getElementById("badge-carrinhos");
  if (badge) {
    badge.textContent = unlinked > 0 ? `${unlinked} p/ vincular` : String(state.pieces.length);
    badge.classList.toggle("warn", unlinked > 0);
  }
  populatePieceFilter();
  renderPieces();
  if (state.variations.length) renderVariations();
  renderAttentionBar();
}

async function loadVariations() {
  const pieceId = document.getElementById("filter-var-piece")?.value || "";
  const status = state.reviewStatusFilter || "";
  const params = new URLSearchParams();
  if (pieceId) params.set("piece_id", pieceId);
  if (status) params.set("status", status);
  const qs = params.toString() ? `?${params.toString()}` : "";
  const data = await api(`/api/variations${qs}`);
  state.variations = data.variations || [];
  document.getElementById("badge-revisao").textContent = String(state.variations.length);
  renderVariations();
  renderAttentionBar();
}

async function loadSchedule() {
  const data = await api("/api/schedule");
  state.schedule = data;
  document.getElementById("badge-calendario").textContent = String(data.total_slots || 0);
  renderSchedule();
  renderAttentionBar();
}

async function loadAnalytics() {
  const [summary, recs] = await Promise.all([
    api("/api/analytics/summary"),
    api("/api/analytics/records"),
  ]);
  state.analytics = summary;
  state.records = recs.records || [];
  renderAnalytics();
}

async function loadDocs() {
  try {
    const [pb, fran] = await Promise.all([
      api("/api/docs/playbook"),
      api("/api/docs/fran-guide"),
    ]);
    state.docs.playbook = pb;
    state.docs.fran = fran;
  } catch {
    // Non-blocking
  }
}

/* --- Smart Attention Banner --- */
function renderAttentionBar() {
  const bar = document.getElementById("attention-bar");
  if (!bar) return;

  const unlinked = state.pieces.filter((p) => !p.creatok_product_id).length;
  const pendingSlots = (state.schedule.slots || []).filter((s) => s.status === "scheduled").length;
  const readyUnscheduled = state.variations.filter((v) => v.status === "ready").length;

  if (unlinked > 0) {
    bar.className = "attention-bar";
    bar.innerHTML = `
      <span><strong>${unlinked} peça(s)</strong> ainda estão sem produto vinculado no carrinho do TikTok Shop.</span>
      <div class="attention-actions">
        <button class="btn btn-primary btn-sm" onclick="goFilterUnlinkedCarts()">Vincular agora</button>
      </div>`;
    return;
  }

  if (pendingSlots > 0) {
    bar.className = "attention-bar ready-state";
    bar.innerHTML = `
      <span><strong>${pendingSlots} vídeo(s)</strong> estão prontos na Agenda esperando envio para o TikTok Shop (CreatOK).</span>
      <div class="attention-actions">
        <button class="btn btn-primary btn-sm" onclick="switchTab('calendario')">Ir para Agenda</button>
      </div>`;
    return;
  }

  if (readyUnscheduled > 0) {
    bar.className = "attention-bar ready-state";
    bar.innerHTML = `
      <span><strong>${readyUnscheduled} vídeo(s)</strong> renderizados aguardando sua aprovação.</span>
      <div class="attention-actions">
        <button class="btn btn-secondary btn-sm" onclick="switchTab('revisao')">Revisar</button>
      </div>`;
    return;
  }

  bar.className = "attention-bar hidden";
  bar.innerHTML = "";
}

window.goFilterUnlinkedCarts = function () {
  state.cartFilter = "unlinked";
  document.querySelectorAll("#cart-filter-pills .seg-pill").forEach((b) => {
    b.classList.toggle("active", b.dataset.cart === "unlinked");
  });
  renderPieces();
  switchTab("carrinhos");
};

/* --- Renderers --- */
function populatePieceFilter() {
  const sel = document.getElementById("filter-var-piece");
  if (!sel) return;
  const current = sel.value;
  sel.innerHTML =
    `<option value="">Todas as peças</option>` +
    state.pieces.map((p) => `<option value="${p.id}">${esc(p.name)}</option>`).join("");
  sel.value = current;
}

function renderVariations() {
  const container = document.getElementById("variations-container");
  if (!container) return;

  if (!state.variations.length) {
    container.innerHTML = `
      <div class="empty-state">
        <h3>Nenhum vídeo neste filtro</h3>
        <p>Troque o filtro acima ou aguarde a rotina automática do Gemini Neon processar novas peças.</p>
      </div>`;
    return;
  }

  container.innerHTML = state.variations
    .map((v) => {
      const checked = state.selectedVariations.has(v.id) ? "checked" : "";
      const fmt = FORMAT_LABELS[v.format_type] || v.format_type;
      const dur = v.rendered_duration_sec ? `${v.rendered_duration_sec.toFixed(1)}s` : "—";
      const piece = pieceById(v.piece_id);
      const hasCart = Boolean(piece && piece.creatok_product_id);
      const cartText = hasCart
        ? piece.creatok_product_title || piece.creatok_product_id
        : "Sem carrinho vinculado";

      const cacheBust = encodeURIComponent(v.updated_at || "");
      const videoSrc = v.video_url ? `${v.video_url}?preview=1&t=${cacheBust}` : "";
      const thumbSrc = v.thumb_url ? `${v.thumb_url}?t=${cacheBust}` : "";
      const musicPlayUrl =
        v.audio_mode !== "clean_voice" && v.selected_music && v.selected_music.play_url
          ? v.selected_music.play_url
          : "";

      const previewInner = v.video_url
        ? `<button type="button" class="video-poster-btn" data-var-id="${v.id}" data-video-src="${esc(videoSrc)}" data-thumb-src="${esc(thumbSrc)}" data-music-url="${esc(musicPlayUrl)}" onclick="playCardVideo(this)" aria-label="Assistir ${esc(v.piece_name)} ${esc(v.variation_code)}">
             ${thumbSrc ? `<img src="${esc(thumbSrc)}" alt="${esc(v.piece_name)}" loading="lazy" />` : ""}
             <span class="play-circle" aria-hidden="true">&#9654;</span>
           </button>`
        : `<div class="var-placeholder">
             <p>Vídeo ainda não renderizado</p>
             <button class="btn btn-primary btn-sm" onclick="renderOne(${v.id}, this)">Renderizar MP4</button>
           </div>`;

      const approveBtn =
        v.video_url && !["scheduled", "delivered", "posted"].includes(v.status)
          ? `<button class="btn btn-primary btn-sm" onclick="approveOne(${v.id}, this)">Aprovar</button>`
          : "";

      return `
        <article class="var-card" data-var-card-id="${v.id}">
          <div class="var-card-head">
            <label class="var-check-wrap">
              <input type="checkbox" ${checked} onchange="toggleVarSelect(${v.id}, this.checked)" />
              <div style="min-width:0">
                <span class="var-piece-name">${esc(v.piece_name)}</span>
                <span class="var-code">${esc(v.variation_code)} · ${dur}</span>
              </div>
            </label>
            ${tagHtml(v.status)}
          </div>

          <div class="var-cart-strip ${hasCart ? "" : "missing"}">
            <span class="var-cart-label" title="${esc(cartText)}">${hasCart ? "Carrinho: " : ""}${esc(cartText)}</span>
            <button class="var-cart-btn" onclick="openCreatokProductModal(${v.piece_id})">${hasCart ? "Trocar" : "Vincular"}</button>
          </div>

          <div class="var-preview">
            ${previewInner}
            <div class="safezone-overlay">
              <div class="sz-top">TOPO (270px)</div>
              <div class="sz-right"></div>
              <div class="sz-bottom">CARRINHO LARANJA + LEGENDA TIKTOK SHOP (660px)</div>
            </div>
          </div>

          <div class="var-body">
            <div class="var-meta-tags">
              <span class="tag tag-accent">${esc(fmt)}</span>
              ${
                v.audio_mode === "clean_voice"
                  ? `<span class="tag">Voz limpa</span>`
                  : `<button type="button" class="tag ${v.selected_music_title ? "tag-sage" : "tag-amber"}" style="border:none; cursor:pointer" onclick="openMusicRadar('', ${v.id})" title="Ouvir e escolher a música oficial do TikTok Shop">${
                      v.selected_music_title
                        ? `♪ ${esc(v.selected_music_title.slice(0, 26))}`
                        : `♪ Escolher música`
                    }</button>`
              }
            </div>
            ${v.hook_text ? `<p class="var-hook">${esc(v.hook_text.replace(/\|/g, " · "))}</p>` : ""}
            ${v.caption ? `<p class="var-caption">${esc(v.caption)}</p>` : ""}
            ${v.error_message ? `<span class="tag tag-danger">${esc(v.error_message.slice(0, 110))}</span>` : ""}
          </div>

          <div class="var-footer">
            <div class="var-footer-left">
              ${approveBtn}
              <button class="btn btn-secondary btn-sm" onclick="openEditVar(${v.id})">Editar</button>
            </div>
            ${v.video_url ? `<a class="btn btn-ghost btn-sm" href="${esc(v.video_url)}?download=1" download>Baixar</a>` : ""}
          </div>
        </article>`;
    })
    .join("");
}

function renderSchedule() {
  const container = document.getElementById("calendar-container");
  const days = state.schedule.days || [];
  if (!days.length) {
    container.innerHTML = `
      <div class="empty-state">
        <h3>Agenda vazia</h3>
        <p>Aprove os vídeos na aba <strong>Revisar</strong> ou clique em <strong>Gerar Grade</strong> acima.</p>
      </div>`;
    return;
  }

  container.innerHTML = days
    .map((day) => {
      const [y, m, d] = day.date.split("-");
      const formattedDate = `${d}/${m}/${y}`;
      const rowsHtml = day.slots
        .map((s) => {
          const fmt = FORMAT_LABELS[s.format_type] || s.format_type;
          const cartLabel = s.creatok_product_title || "Sem carrinho vinculado";
          const sentToCreatok = Boolean(s.creatok_job_id || s.status === "scheduled_creatok");
          const musicTxt = s.creatok_music_title
            ? ` · ♪ ${s.creatok_music_title}`
            : s.audio_mode === "clean_voice"
              ? " · Voz limpa"
              : " · Música auto";
          const musicBtn =
            s.audio_mode !== "clean_voice" && !sentToCreatok
              ? `<button class="btn btn-secondary btn-sm" onclick="openMusicRadar('', ${s.variation_id})">Música</button>`
              : "";
          const thumbHtml = s.thumb_url
            ? `<img class="slot-thumb" src="${esc(s.thumb_url)}" alt="${esc(s.piece_name)}" />`
            : `<div class="slot-thumb"></div>`;

          return `
            <div class="slot-row">
              <div>
                <span class="slot-time">${esc(s.local_time)}</span>
                <span class="slot-sub">${esc(s.slot_label)}</span>
              </div>
              ${thumbHtml}
              <div>
                <div class="slot-info-title">
                  <span>${esc(s.piece_name)}</span>
                  <span class="var-code">${esc(s.variation_code)}</span>
                  ${tagHtml(s.status)}
                </div>
                <div class="slot-info-meta">
                  ${esc(fmt)} · Carrinho: <strong>${esc(cartLabel)}</strong>${esc(musicTxt)}
                </div>
              </div>
              <div class="slot-actions">
                ${musicBtn}
                <button class="btn ${sentToCreatok ? "btn-secondary" : "btn-primary"} btn-sm" onclick="deliverSlot(${s.id}, 'creatok', this)">${sentToCreatok ? "Reenviar Shop" : "TikTok Shop"}</button>
                <button class="btn btn-secondary btn-sm" onclick="deliverSlot(${s.id}, 'telegram', this)">Telegram</button>
                <button class="btn btn-ghost btn-sm" onclick="unscheduleSlot(${s.id})">Desagendar</button>
              </div>
            </div>`;
        })
        .join("");

      return `
        <section class="day-block">
          <div class="day-header">
            <h2 class="day-title">${formattedDate}</h2>
            <span class="tag">${day.slots.length} vídeo(s)</span>
          </div>
          <div class="slot-list">${rowsHtml}</div>
        </section>`;
    })
    .join("");
}

function renderPieces() {
  const container = document.getElementById("pieces-container");
  const summaryEl = document.getElementById("carrinhos-summary");
  const linkedCount = state.pieces.filter((p) => p.creatok_product_id).length;
  const unlinkedCount = state.pieces.length - linkedCount;
  if (summaryEl) {
    summaryEl.textContent = `${state.pieces.length} peça(s) · ${linkedCount} com carrinho · ${unlinkedCount} pendente(s)`;
  }

  let list = state.pieces;
  if (state.cartFilter === "unlinked") list = list.filter((p) => !p.creatok_product_id);
  else if (state.cartFilter === "linked") list = list.filter((p) => Boolean(p.creatok_product_id));

  if (!list.length) {
    container.innerHTML = `
      <div class="empty-state">
        <h3>${state.cartFilter === "unlinked" ? "Tudo vinculado!" : "Nenhuma peça encontrada"}</h3>
        <p>${state.cartFilter === "unlinked" ? "Todas as peças já têm produto do carrinho vinculado." : "Clique em Checar Drive acima para sincronizar."}</p>
      </div>`;
    return;
  }

  container.innerHTML = list
    .map((p) => {
      const sbAsset = (p.assets || []).find((a) => a.storyboard_url);
      const coverInner = sbAsset
        ? `<img src="${esc(sbAsset.storyboard_url)}" alt="${esc(p.name)}" loading="lazy" />`
        : `<div class="piece-cover-empty">Aguardando preparo do Gemini Neon</div>`;
      const hasCart = Boolean(p.creatok_product_id);

      return `
        <article class="piece-card ${hasCart ? "" : "unlinked"}">
          <div class="piece-cover" onclick="openPieceStoryboards(${p.id})" title="Ver storyboards da peça">
            ${coverInner}
            <span class="piece-cover-count">${p.variation_count} vídeo(s) · ${p.video_count} bruto(s)</span>
          </div>
          <div class="piece-body">
            <div class="piece-head">
              <h3 class="piece-title">${esc(p.name)}</h3>
              ${tagHtml(p.status)}
            </div>
            <div class="piece-cart-box ${hasCart ? "" : "missing"}">
              ${
                hasCart
                  ? `<strong>Carrinho:</strong> ${esc(p.creatok_product_title || p.creatok_product_id)}`
                  : `<strong>Sem carrinho vinculado</strong> — clique abaixo para escolher pela foto`
              }
            </div>
          </div>
          <div class="piece-actions">
            <button class="btn ${hasCart ? "btn-secondary" : "btn-primary"} btn-sm" onclick="openCreatokProductModal(${p.id})">${hasCart ? "Trocar Carrinho" : "Vincular Carrinho"}</button>
            <button class="btn btn-ghost btn-sm" onclick="openPieceStoryboards(${p.id})">Storyboards</button>
          </div>
        </article>`;
    })
    .join("");
}

function renderAnalytics() {
  const s = state.analytics;
  if (!s) return;
  const t = s.totals || {};
  document.getElementById("kpi-views").textContent = Number(t.views || 0).toLocaleString("pt-BR");
  document.getElementById("kpi-ret").textContent = `${t.avg_retention_3s_pct || 0}%`;
  document.getElementById("kpi-clicks").textContent = Number(t.product_clicks || 0).toLocaleString("pt-BR");
  document.getElementById("kpi-gmv").textContent = `${t.orders || 0} · R$ ${Number(t.gmv_brl || 0).toFixed(2)}`;

  document.getElementById("neon-guidance-list").innerHTML = (s.creative_guidance_for_neon || [])
    .map((line) => `<li>${esc(line)}</li>`)
    .join("");

  document.querySelector("#table-top-formats tbody").innerHTML =
    (s.top_formats || [])
      .map(
        (f) => `<tr>
          <td>${esc(FORMAT_LABELS[f.format_type] || f.format_type)}</td>
          <td>${f.videos}</td>
          <td>${f.avg_views}</td>
          <td>${f.orders}</td>
          <td>R$ ${f.gmv_brl.toFixed(2)}</td>
        </tr>`
      )
      .join("") || `<tr><td colspan="5" class="muted">Sem dados ainda.</td></tr>`;

  document.querySelector("#table-top-hours tbody").innerHTML =
    (s.top_hours || [])
      .map(
        (h) => `<tr>
          <td>${esc(h.label)}</td>
          <td>${h.videos}</td>
          <td>${h.avg_views}</td>
          <td>${h.orders}</td>
          <td>R$ ${h.gmv_brl.toFixed(2)}</td>
        </tr>`
      )
      .join("") || `<tr><td colspan="5" class="muted">Sem dados ainda.</td></tr>`;

  document.querySelector("#table-metric-records tbody").innerHTML =
    state.records
      .map(
        (r) => `<tr>
          <td><strong>${esc(r.piece_name)}</strong></td>
          <td>${esc(FORMAT_LABELS[r.format_type] || r.format_type)}</td>
          <td>${r.posted_hour !== null && r.posted_hour !== undefined ? `${String(r.posted_hour).padStart(2, "0")}h` : "—"}</td>
          <td>${Number(r.views || 0).toLocaleString("pt-BR")}</td>
          <td>${r.retention_3s_pct || 0}%</td>
          <td>${r.product_clicks || 0}</td>
          <td>${r.orders || 0}</td>
          <td>R$ ${Number(r.gmv_brl || 0).toFixed(2)}</td>
          <td><button class="btn btn-ghost btn-sm" onclick="deleteMetric(${r.id})">Excluir</button></td>
        </tr>`
      )
      .join("") || `<tr><td colspan="9" class="muted">Importe o CSV do TikTok Studio ou registre um post acima.</td></tr>`;
}

/* --- Actions --- */
window.switchTab = switchTab;

function _detachPairedMusic(videoEl) {
  if (!videoEl) return;
  const audio = videoEl._pairedAudio;
  if (audio) {
    try {
      audio.pause();
      audio.src = "";
    } catch {
      // ignore
    }
    videoEl._pairedAudio = null;
  }
  if (videoEl._pairedCleanup) {
    try {
      videoEl._pairedCleanup();
    } catch {
      // ignore
    }
    videoEl._pairedCleanup = null;
  }
}

function _attachPairedMusic(videoEl, musicUrl) {
  _detachPairedMusic(videoEl);
  if (!videoEl || !musicUrl) return;

  const audio = new Audio(musicUrl);
  audio.preload = "auto";
  audio.loop = true;
  videoEl._pairedAudio = audio;

  const syncPlay = () => {
    try {
      if (Number.isFinite(audio.duration) && audio.duration > 0) {
        audio.currentTime = videoEl.currentTime % audio.duration;
      } else {
        audio.currentTime = videoEl.currentTime || 0;
      }
      audio.muted = videoEl.muted;
      audio.volume = videoEl.volume;
      const p = audio.play();
      if (p && typeof p.catch === "function") p.catch(() => {});
    } catch {
      // ignore
    }
  };
  const syncPause = () => {
    try {
      audio.pause();
    } catch {
      // ignore
    }
  };
  const syncSeek = () => {
    try {
      if (Number.isFinite(audio.duration) && audio.duration > 0) {
        audio.currentTime = videoEl.currentTime % audio.duration;
      } else {
        audio.currentTime = videoEl.currentTime || 0;
      }
    } catch {
      // ignore
    }
  };
  const syncEnded = () => {
    try {
      audio.pause();
      audio.currentTime = 0;
    } catch {
      // ignore
    }
  };
  const syncVol = () => {
    audio.muted = videoEl.muted;
    audio.volume = videoEl.volume;
  };

  videoEl.addEventListener("play", syncPlay);
  videoEl.addEventListener("pause", syncPause);
  videoEl.addEventListener("seeking", syncSeek);
  videoEl.addEventListener("seeked", syncSeek);
  videoEl.addEventListener("ended", syncEnded);
  videoEl.addEventListener("volumechange", syncVol);

  videoEl._pairedCleanup = () => {
    videoEl.removeEventListener("play", syncPlay);
    videoEl.removeEventListener("pause", syncPause);
    videoEl.removeEventListener("seeking", syncSeek);
    videoEl.removeEventListener("seeked", syncSeek);
    videoEl.removeEventListener("ended", syncEnded);
    videoEl.removeEventListener("volumechange", syncVol);
  };
}

window.playCardVideo = function (btn) {
  const videoSrc = btn.dataset.videoSrc;
  const thumbSrc = btn.dataset.thumbSrc || "";
  const musicUrl = btn.dataset.musicUrl || "";
  if (!videoSrc) return;

  // Pause & unload any other active <video> (+ paired audio) so 100% of bandwidth goes to the current video
  document.querySelectorAll(".var-preview video").forEach((other) => {
    const parent = other.parentElement;
    const savedBtn = other._posterBtn;
    _detachPairedMusic(other);
    try {
      other.pause();
      other.removeAttribute("src");
      other.load();
    } catch {
      // ignore
    }
    if (parent && savedBtn) {
      other.replaceWith(savedBtn);
    } else {
      other.remove();
    }
  });

  const video = document.createElement("video");
  video.src = videoSrc;
  if (thumbSrc) video.poster = thumbSrc;
  video.controls = true;
  video.playsInline = true;
  video.autoplay = true;
  video.preload = "auto";
  video._posterBtn = btn;
  video.addEventListener("error", () => {
    if (!video._retriedMaster && video.src.includes("preview=1")) {
      video._retriedMaster = true;
      video.src = video.src.replace("preview=1&", "").replace("?preview=1", "");
      video.load();
      video.play().catch(() => {});
      return;
    }
    _detachPairedMusic(video);
    toast("Falha ao carregar o vídeo. Tente clicar em Baixar ou re-renderizar.", true);
  });

  if (musicUrl) {
    _attachPairedMusic(video, musicUrl);
  }

  btn.replaceWith(video);
  const playPromise = video.play();
  if (playPromise && typeof playPromise.catch === "function") {
    playPromise.catch(() => {});
  }
};

window.copyText = async function (txt) {
  try {
    await navigator.clipboard.writeText(txt);
    toast("Copiado!");
  } catch {
    toast("Não foi possível copiar automaticamente.", true);
  }
};

window.toggleVarSelect = function (varId, checked) {
  if (checked) state.selectedVariations.add(varId);
  else state.selectedVariations.delete(varId);
};

window.renderOne = async function (varId, btn) {
  if (btn) {
    btn.disabled = true;
    btn.textContent = "Renderizando...";
  }
  try {
    await api(`/api/variations/${varId}/render`, { method: "POST" });
    toast("Vídeo renderizado!");
    await loadVariations();
  } catch (err) {
    toast(err.message, true);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = "Renderizar MP4";
    }
  }
};

window.approveOne = async function (varId, btn) {
  if (btn) {
    btn.disabled = true;
    btn.textContent = "Agendando...";
  }
  try {
    await api("/api/variations/approve-batch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ variation_ids: [varId], auto_schedule: true }),
    });
    toast("Vídeo aprovado e colocado na Agenda!");
    await Promise.all([loadVariations(), loadSchedule()]);
  } catch (err) {
    toast(err.message, true);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = "Aprovar";
    }
  }
};

function _setEditModalVideo(videoUrl, thumbUrl, autoPlay = false, musicUrl = "") {
  const vid = document.getElementById("edit-var-video");
  if (!vid) return;
  _detachPairedMusic(vid);
  const stamp = Date.now();
  if (videoUrl) {
    vid.src = `${videoUrl}?preview=1&t=${stamp}`;
    if (thumbUrl) vid.poster = `${thumbUrl}?t=${stamp}`;
    else vid.removeAttribute("poster");
    if (musicUrl) _attachPairedMusic(vid, musicUrl);
    vid.load();
    if (autoPlay) {
      const p = vid.play();
      if (p && typeof p.catch === "function") p.catch(() => {});
    }
  } else {
    vid.pause();
    vid.removeAttribute("src");
    vid.removeAttribute("poster");
    vid.load();
  }
}

function _setEditRenderState(mode, text) {
  const overlay = document.getElementById("edit-render-overlay");
  const overlayText = document.getElementById("edit-render-overlay-text");
  const statusEl = document.getElementById("edit-render-status");
  if (overlay) overlay.classList.toggle("hidden", mode !== "loading");
  if (overlayText && mode === "loading") overlayText.textContent = text;
  if (statusEl) {
    statusEl.className = "edit-render-status";
    if (mode === "loading") statusEl.classList.add("is-loading");
    else if (mode === "done") statusEl.classList.add("is-done");
    else if (mode === "error") statusEl.classList.add("is-error");
    statusEl.innerHTML = text;
  }
}

function _renderEditSegments(pieceId, segments) {
  const listEl = document.getElementById("edit-segments-list");
  if (!listEl) return;
  const piece = pieceById(pieceId);
  const videoAssets = piece ? (piece.assets || []).filter((a) => a.media_type === "video") : [];
  const segs = Array.isArray(segments) && segments.length ? segments : [];

  listEl.innerHTML = segs
    .map((seg, idx) => {
      const optionsHtml = videoAssets.length
        ? videoAssets
            .map((a) => {
              const dur = a.duration_sec ? ` (${a.duration_sec.toFixed(1)}s)` : "";
              const kind = a.has_speech ? "Falado" : "Visual";
              return `<option value="${a.id}" ${Number(a.id) === Number(seg.asset_id) ? "selected" : ""}>${esc(a.filename)}${dur} · ${kind}</option>`;
            })
            .join("")
        : `<option value="${Number(seg.asset_id)}" selected>Asset #${Number(seg.asset_id)}</option>`;
      return `
        <div class="asset-row edit-seg-row" data-zoom="${Number(seg.zoom || 1.0)}" style="gap:6px; padding:6px 8px; flex-wrap:wrap">
          <select class="seg-asset" style="flex:1; min-width:140px; padding:5px 7px; font-size:12px">${optionsHtml}</select>
          <label style="display:inline-flex; align-items:center; gap:4px; font-size:12px">
            <span class="muted">Início</span>
            <input type="number" class="seg-start" step="0.1" min="0" value="${Number(seg.start_sec || 0).toFixed(1)}" style="width:66px; padding:5px 6px; font-size:12px" />s
          </label>
          <label style="display:inline-flex; align-items:center; gap:4px; font-size:12px">
            <span class="muted">Fim</span>
            <input type="number" class="seg-end" step="0.1" min="0.2" value="${Number(seg.end_sec || 4).toFixed(1)}" style="width:66px; padding:5px 6px; font-size:12px" />s
          </label>
          <button type="button" class="btn btn-ghost btn-sm" onclick="removeEditSegmentRow(this)" title="Remover este corte" style="padding:4px 8px; color:var(--danger)">&times;</button>
        </div>`;
    })
    .join("");
}

window.removeEditSegmentRow = function (btn) {
  const listEl = document.getElementById("edit-segments-list");
  if (!listEl) return;
  if (listEl.querySelectorAll(".edit-seg-row").length <= 1) {
    toast("O vídeo precisa manter pelo menos 1 corte.", true);
    return;
  }
  btn.closest(".edit-seg-row")?.remove();
};

function _collectEditSegments() {
  const rows = document.querySelectorAll("#edit-segments-list .edit-seg-row");
  const segs = [];
  rows.forEach((row) => {
    const assetId = Number(row.querySelector(".seg-asset")?.value);
    const startSec = Number(row.querySelector(".seg-start")?.value || 0);
    const endSec = Number(row.querySelector(".seg-end")?.value || 0);
    const zoom = Number(row.dataset.zoom || 1.0);
    if (assetId && endSec > startSec + 0.2) {
      segs.push({
        asset_id: assetId,
        start_sec: Math.max(0, startSec),
        end_sec: endSec,
        zoom: Math.min(1.25, Math.max(1.0, zoom)),
      });
    }
  });
  return segs;
}

window.openEditVar = function (varId) {
  const v = state.variations.find((x) => x.id === varId);
  if (!v) return;

  // Pause any playing grid video (+ paired audio) before opening the studio modal
  document.querySelectorAll(".var-preview video").forEach((other) => {
    _detachPairedMusic(other);
    try {
      other.pause();
    } catch {
      // ignore
    }
  });

  const form = document.getElementById("form-edit-var");
  form.dataset.pieceId = String(v.piece_id);
  document.getElementById("edit-var-heading").textContent = `${v.piece_name} · ${v.variation_code}`;
  form.elements.id.value = v.id;
  form.elements.audio_mode.value = v.audio_mode || "mute_for_trending";
  form.elements.hook_text.value = v.hook_text || "";
  if (form.elements.hook_position) form.elements.hook_position.value = v.hook_position || "top";
  form.elements.overlay_phrase.value = v.overlay_phrase || "";
  form.elements.cta_text.value = v.cta_text || "";
  form.elements.caption.value = v.caption || "";
  form.elements.hashtags.value = (v.hashtags || []).join(" ");
  form.elements.remove_silences.checked = Boolean(v.remove_silences);
  form.elements.subtitles_enabled.checked = Boolean(v.subtitles_enabled);

  _renderEditSegments(v.piece_id, v.segments || []);

  const modalMusicUrl =
    v.audio_mode !== "clean_voice" && v.selected_music && v.selected_music.play_url
      ? v.selected_music.play_url
      : "";
  _setEditModalVideo(v.video_url, v.thumb_url, false, modalMusicUrl);
  _setEditRenderState(
    "idle",
    v.video_url
      ? `Edite a chamada ou os cortes (segundos) ao lado e clique em <strong>Salvar &amp; Re-renderizar MP4</strong> para assistir a nova versão aqui mesmo.`
      : `Este vídeo ainda não foi renderizado. Clique em <strong>Salvar &amp; Re-renderizar MP4</strong>.`
  );

  const approveBtn = document.getElementById("btn-edit-modal-approve");
  if (approveBtn) {
    approveBtn.dataset.varId = String(v.id);
    const canApprove = Boolean(v.video_url) && !["scheduled", "delivered", "posted"].includes(v.status);
    approveBtn.classList.toggle("hidden", !canApprove);
  }
  const delBtn = document.getElementById("btn-edit-modal-delete");
  if (delBtn) delBtn.dataset.varId = String(v.id);
  openModal("modal-edit-var");
};

window.openPieceStoryboards = function (pieceId) {
  const piece = pieceById(pieceId);
  if (!piece) return;
  const titleEl = document.getElementById("modal-preview-title");
  const bodyEl = document.getElementById("modal-preview-body");
  titleEl.textContent = `Storyboards · ${piece.name}`;
  const sbs = (piece.assets || []).filter((a) => a.storyboard_url);
  if (!sbs.length) {
    bodyEl.innerHTML = `<p class="muted">Ainda não há storyboards gerados para esta peça.</p>`;
  } else {
    bodyEl.innerHTML = sbs
      .map(
        (a) => `
        <div style="margin-bottom:16px">
          <div class="field-label" style="margin-bottom:6px">${esc(a.filename)} · ${a.duration_sec ? `${a.duration_sec.toFixed(1)}s` : ""} ${a.has_speech ? "· Falado" : "· Visual"}</div>
          <img class="storyboard-img" src="${esc(a.storyboard_url)}" alt="${esc(a.filename)}" />
        </div>`
      )
      .join("");
  }
  openModal("modal-preview");
};

window.openCreatokProductModal = async function (pieceId, refresh = false, query = "") {
  const piece = pieceById(pieceId);
  const titleEl = document.getElementById("modal-preview-title");
  const bodyEl = document.getElementById("modal-preview-body");
  titleEl.textContent = `Vincular Carrinho · ${piece ? piece.name : "Peça"}`;
  bodyEl.innerHTML = `<p class="muted">Carregando vitrine do TikTok Shop...</p>`;
  openModal("modal-preview");

  try {
    const params = new URLSearchParams();
    if (refresh) params.set("refresh", "true");
    if (query) params.set("query", query);
    const qs = params.toString() ? `?${params.toString()}` : "";
    const res = await api(`/api/delivery/creatok/products${qs}`);
    const products = res.products || [];
    state.creatokProducts = products;

    const firstSb = piece && (piece.assets || []).find((a) => a.storyboard_url);
    const currentLinkedHtml =
      piece && piece.creatok_product_id
        ? `<div class="asset-row" style="margin-bottom:10px; background:var(--sage-soft); border:1px solid var(--sage)">
             <div style="min-width:0; flex:1">
               <span class="tag tag-sage">Vinculado atualmente</span>
               <strong style="display:block; margin-top:4px">${esc(piece.creatok_product_title || piece.creatok_product_id)}</strong>
               <span class="var-code">ID: ${esc(piece.creatok_product_id)}</span>
             </div>
             <button class="btn btn-ghost btn-sm" onclick="unlinkPieceCreatokProduct(${pieceId})">Desvincular</button>
           </div>`
        : "";

    const refVisualHtml = firstSb
      ? `<div style="margin-bottom:12px; padding:10px; border:1px solid var(--border); border-radius:var(--radius-md); background:var(--surface-subtle)">
           <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:6px">
             <span class="field-label">Peça gravada pela Fran (${esc(piece.name)}) — compare com a foto abaixo</span>
             <a class="btn btn-ghost btn-sm" href="${esc(firstSb.storyboard_url)}" target="_blank" rel="noopener">Abrir Grande</a>
           </div>
           <img src="${esc(firstSb.storyboard_url)}" alt="${esc(piece.name)}" style="width:100%; max-height:165px; object-fit:cover; border-radius:var(--radius-sm); border:1px solid var(--border)" />
         </div>`
      : "";

    const listHtml = products.length
      ? products
          .map((prod, idx) => {
            const isCurrent = piece && piece.creatok_product_id === prod.product_id;
            const thumbHtml = prod.image_url
              ? `<a href="${esc(prod.image_url)}" target="_blank" rel="noopener" title="Abrir foto em tamanho real" style="flex-shrink:0">
                   <img src="${esc(prod.image_url)}" alt="${esc(prod.product_title)}" style="width:62px; height:62px; object-fit:cover; border-radius:8px; border:1px solid var(--border); display:block" />
                 </a>`
              : `<div style="width:62px; height:62px; border-radius:8px; border:1px dashed var(--border-strong); display:grid; place-items:center; font-size:10px; color:var(--ink-muted); flex-shrink:0">Sem foto</div>`;
            const metaBits = [
              prod.price ? `<strong>${esc(prod.price)}</strong>` : "",
              prod.shop_name ? esc(prod.shop_name) : "",
              `ID: ${esc(prod.product_id)}`,
            ]
              .filter(Boolean)
              .join(" · ");
            return `
              <div class="asset-row" style="gap:12px; padding:10px; ${isCurrent ? "border:1px solid var(--sage); background:var(--sage-soft)" : ""}">
                ${thumbHtml}
                <div style="min-width:0; flex:1">
                  <strong style="display:block; font-size:13px; line-height:1.3">${esc(prod.product_title)}</strong>
                  <div class="var-code" style="margin-top:3px">${metaBits}</div>
                </div>
                ${
                  isCurrent
                    ? `<span class="tag tag-sage">Vinculado</span>`
                    : `<button class="btn btn-primary btn-sm" onclick="linkPieceToCreatokProduct(${pieceId}, ${idx})">Vincular</button>`
                }
              </div>`;
          })
          .join("")
      : `<p class="muted">Nenhum produto encontrado na vitrine. Clique em "Sincronizar Vitrine".</p>`;

    bodyEl.innerHTML = `
      ${currentLinkedHtml}
      ${refVisualHtml}
      <div class="toolbar" style="margin-bottom:12px">
        <div class="toolbar-group" style="flex:1">
          <input type="text" id="creatok-prod-search" value="${esc(query)}" placeholder="Buscar produto na vitrine..." style="min-width:220px; flex:1" />
          <button class="btn btn-secondary btn-sm" onclick="openCreatokProductModal(${pieceId}, false, document.getElementById('creatok-prod-search').value.trim())">Buscar</button>
        </div>
        <button class="btn btn-secondary btn-sm" onclick="openCreatokProductModal(${pieceId}, true, document.getElementById('creatok-prod-search').value.trim())">Sincronizar Vitrine</button>
      </div>
      <div class="asset-list">${listHtml}</div>
    `;
  } catch (err) {
    bodyEl.innerHTML = `
      <p class="tag tag-danger">${esc(err.message)}</p>
      <p class="muted" style="margin-top:10px">Verifique se o CreatOK está autenticado na VPS.</p>
    `;
  }
};

window.unlinkPieceCreatokProduct = async function (pieceId) {
  try {
    await api(`/api/pieces/${pieceId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ creatok_product_id: "", creatok_product_title: "" }),
    });
    toast("Vínculo removido.");
    await Promise.all([loadPieces(), loadSchedule()]);
    window.openCreatokProductModal(pieceId, false);
  } catch (err) {
    toast(err.message, true);
  }
};

window.linkPieceToCreatokProduct = async function (pieceId, productIndex) {
  const prod = (state.creatokProducts || [])[productIndex];
  if (!prod) return;
  try {
    await api(`/api/pieces/${pieceId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        creatok_product_id: prod.product_id,
        creatok_product_title: prod.product_title,
        product_hint: prod.product_title,
      }),
    });
    toast(`Carrinho vinculado: ${prod.product_title}`);
    closeModal("modal-preview");
    await Promise.all([loadPieces(), loadSchedule()]);
  } catch (err) {
    toast(err.message, true);
  }
};

window.toggleMusicPreview = function (trackIdx, btn) {
  const track = (state.officialMusicTracks || [])[trackIdx];
  const url = track && (track.play_url || track.preview_url || track.audio_url);
  if (!url) {
    toast("Esta faixa não possui áudio de preview disponível.", true);
    return;
  }
  const wasPlaying = btn.classList.contains("playing");
  stopMusicPreview();
  if (wasPlaying) return;

  const audio = new Audio(url);
  state.activeMusicAudio = audio;
  btn.classList.add("playing");
  btn.textContent = "⏹ Parar";
  audio.addEventListener("ended", () => {
    btn.classList.remove("playing");
    btn.textContent = "▶ Ouvir";
    if (state.activeMusicAudio === audio) state.activeMusicAudio = null;
  });
  audio.addEventListener("error", () => {
    btn.classList.remove("playing");
    btn.textContent = "▶ Ouvir";
    toast("Não foi possível reproduzir o preview desta faixa.", true);
  });
  audio.play().catch(() => {
    btn.classList.remove("playing");
    btn.textContent = "▶ Ouvir";
  });
};

window.selectVariationMusic = async function (variationId, trackIdx) {
  const track = trackIdx === null ? null : (state.officialMusicTracks || [])[trackIdx];
  if (trackIdx !== null && !track) return;
  try {
    await api(`/api/variations/${variationId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ selected_music: track }),
    });
    stopMusicPreview();
    toast(
      track
        ? `Música escolhida: ${track.title || track.name || "Faixa TikTok Shop"} — tocando preview!`
        : "Música removida (voltará ao automático)."
    );
    closeModal("modal-preview");
    await Promise.all([loadVariations(), loadSchedule()]);
    if (track) {
      const cardBtn = document.querySelector(
        `.var-card[data-var-card-id="${variationId}"] .video-poster-btn`
      );
      if (cardBtn) {
        cardBtn.closest(".var-card")?.scrollIntoView({ behavior: "smooth", block: "center" });
        window.playCardVideo(cardBtn);
      }
    }
  } catch (err) {
    toast(err.message, true);
  }
};

window.openMusicRadar = async function (query = "", targetVariationId = null) {
  stopMusicPreview();
  const varId = targetVariationId ? Number(targetVariationId) : null;
  const targetVar = varId ? state.variations.find((x) => x.id === varId) : null;
  const titleEl = document.getElementById("modal-preview-title");
  const bodyEl = document.getElementById("modal-preview-body");
  titleEl.textContent = varId
    ? `Escolher Música · ${targetVar ? `${targetVar.piece_name} (${targetVar.variation_code})` : `Vídeo #${varId}`}`
    : "Biblioteca de Músicas · TikTok Shop BR";
  bodyEl.innerHTML = `<p class="muted">Buscando músicas oficiais do TikTok Shop Brasil...</p>`;
  openModal("modal-preview");

  try {
    const qs = query ? `?query=${encodeURIComponent(query)}` : "";
    const res = await api(`/api/delivery/creatok/music${qs}`);
    const official = res.official_selectable_music || [];
    const radar = res.tokchart_brazil_radar || [];
    state.officialMusicTracks = official;
    state.radarTracks = radar;

    const currentChosenHtml =
      targetVar && targetVar.selected_music_title
        ? `<div class="asset-row" style="margin-bottom:12px; background:var(--sage-soft); border:1px solid var(--sage)">
             <div style="min-width:0; flex:1">
               <span class="tag tag-sage">Música escolhida</span>
               <strong style="display:block; margin-top:4px">♪ ${esc(targetVar.selected_music_title)}</strong>
             </div>
             <button class="btn btn-ghost btn-sm" onclick="selectVariationMusic(${varId}, null)">Remover</button>
           </div>`
        : "";

    const vibes = ["aesthetic", "bossa nova", "mpb", "acoustic", "chill", "fashion", "pop"];
    const varArg = varId ? `, ${varId}` : "";
    const vibePillsHtml = vibes
      .map(
        (v) =>
          `<button type="button" class="seg-pill ${query.toLowerCase() === v ? "active" : ""}" onclick="openMusicRadar('${v}'${varArg})">${esc(v)}</button>`
      )
      .join("");

    const officialHtml = official.length
      ? official
          .map((m, idx) => {
            const title = m.title || m.name || m.music_name || "Faixa TikTok Shop";
            const author = m.author || m.artist || m.singer || "";
            const dur = m.duration ? `${m.duration}s` : "";
            const cover = m.cover_url
              ? `<img src="${esc(m.cover_url)}" alt="${esc(title)}" style="width:44px; height:44px; object-fit:cover; border-radius:8px; border:1px solid var(--border); flex-shrink:0" />`
              : `<div style="width:44px; height:44px; border-radius:8px; background:var(--surface-hover); display:grid; place-items:center; flex-shrink:0">♪</div>`;
            const playBtn = m.play_url
              ? `<button type="button" class="btn btn-secondary btn-sm btn-music-play" onclick="toggleMusicPreview(${idx}, this)">▶ Ouvir</button>`
              : "";
            const pickBtn = varId
              ? `<button type="button" class="btn btn-primary btn-sm" onclick="selectVariationMusic(${varId}, ${idx})">Escolher</button>`
              : `<span class="tag tag-sage">Oficial Shop</span>`;
            const metaLine = [author, dur].filter(Boolean).join(" · ");
            return `
              <div class="asset-row" style="gap:10px; padding:9px 10px">
                ${cover}
                <div style="min-width:0; flex:1">
                  <strong style="display:block; font-size:13px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis">${esc(title)}</strong>
                  ${metaLine ? `<span class="var-code">${esc(metaLine)}</span>` : ""}
                </div>
                <div style="display:flex; gap:6px; align-items:center; flex-shrink:0">
                  ${playBtn}
                  ${pickBtn}
                </div>
              </div>`;
          })
          .join("")
      : `<p class="muted">${res.creatok_error ? esc(res.creatok_error) : "Nenhuma faixa encontrada para essa busca."}</p>`;

    const radarHtml = radar.length
      ? radar
          .map((t, idx) => {
            const meta = [t.artist, t.growth, t.source].filter(Boolean).join(" · ");
            return `
              <div class="asset-row" style="gap:10px; padding:8px 10px">
                <div style="min-width:0; flex:1">
                  <strong style="display:block; font-size:12.5px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis">#${idx + 1} ${esc(t.title)}</strong>
                  ${meta ? `<span class="var-code">${esc(meta)}</span>` : ""}
                </div>
                <button type="button" class="btn btn-secondary btn-sm" onclick="openMusicRadar(state.radarTracks[${idx}].title${varArg})">Buscar no Shop</button>
              </div>`;
          })
          .join("")
      : `<p class="muted">Ranking Brasil temporariamente indisponível.</p>`;

    bodyEl.innerHTML = `
      ${currentChosenHtml}
      <div class="toolbar" style="margin-bottom:10px">
        <div class="toolbar-group" style="flex:1">
          <input type="text" id="music-radar-search" value="${esc(query)}" placeholder="Digite um estilo, artista ou música (ex: bossa nova, mpb, chill)..." style="min-width:240px; flex:1" onkeydown="if(event.key==='Enter'){event.preventDefault();openMusicRadar(this.value.trim()${varArg});}" />
          <button class="btn btn-primary btn-sm" onclick="openMusicRadar(document.getElementById('music-radar-search').value.trim()${varArg})">Buscar</button>
        </div>
      </div>
      <div class="segmented" style="margin-bottom:12px; flex-wrap:wrap">${vibePillsHtml}</div>
      <h3 class="subsection-title" style="margin-top:4px">Biblioteca Oficial TikTok Shop (liberadas p/ carrinho)</h3>
      <div class="asset-list" style="max-height:240px; margin-bottom:14px">${officialHtml}</div>
      <h3 class="subsection-title">Em Alta no TikTok &amp; Brasil Hoje (1 clique p/ buscar no Shop)</h3>
      <div class="asset-list" style="max-height:210px">${radarHtml}</div>
    `;
  } catch (err) {
    bodyEl.innerHTML = `<p class="tag tag-danger">${esc(err.message)}</p>`;
  }
};

window.deliverSlot = async function (slotId, channel, btn) {
  const prevText = btn ? btn.textContent : "";
  if (btn) {
    btn.disabled = true;
    btn.textContent = channel === "creatok" ? "Enviando..." : "Enviando...";
  }
  try {
    const res = await api("/api/delivery/send", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ channel, slot_ids: [slotId] }),
    });
    if (res.errors && res.errors.length) {
      toast(res.errors[0].error, true);
    } else {
      toast(
        channel === "creatok"
          ? "Vídeo agendado no TikTok Shop (com carrinho) via CreatOK!"
          : "Enviado no Telegram!"
      );
      await Promise.all([loadSchedule(), loadVariations()]);
    }
  } catch (err) {
    toast(err.message, true);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = prevText;
    }
  }
};

window.unscheduleSlot = async function (slotId) {
  try {
    await api(`/api/schedule/${slotId}`, { method: "DELETE" });
    toast("Vídeo desagendado!");
    await Promise.all([loadSchedule(), loadVariations()]);
  } catch (err) {
    toast(err.message, true);
  }
};

window.deleteMetric = async function (id) {
  try {
    await api(`/api/analytics/records/${id}`, { method: "DELETE" });
    toast("Registro removido.");
    await loadAnalytics();
  } catch (err) {
    toast(err.message, true);
  }
};

/* --- Event Wiring --- */
document.addEventListener("DOMContentLoaded", async () => {
  // Top navigation tabs
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  // Close modals via X or Cancel or backdrop click
  document.querySelectorAll("[data-close-modal]").forEach((btn) => {
    btn.addEventListener("click", () => closeModal(btn.dataset.closeModal));
  });
  document.querySelectorAll(".modal-backdrop").forEach((bg) => {
    bg.addEventListener("click", (e) => {
      if (e.target === bg) closeModal(bg.id);
    });
  });

  // Settings modal
  document.getElementById("btn-open-settings").addEventListener("click", () => {
    openModal("modal-settings");
  });

  // Review status pills
  document.querySelectorAll("#review-status-pills .seg-pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      document.querySelectorAll("#review-status-pills .seg-pill").forEach((p) => {
        p.classList.toggle("active", p === pill);
      });
      state.reviewStatusFilter = pill.dataset.status || "";
      loadVariations();
    });
  });

  // Cart filter pills
  document.querySelectorAll("#cart-filter-pills .seg-pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      document.querySelectorAll("#cart-filter-pills .seg-pill").forEach((p) => {
        p.classList.toggle("active", p === pill);
      });
      state.cartFilter = pill.dataset.cart || "all";
      renderPieces();
    });
  });

  // Safe Zone toggle
  document.getElementById("btn-toggle-safezone").addEventListener("click", (e) => {
    const active = document.body.classList.toggle("show-safezone");
    e.currentTarget.textContent = `Safe Zone: ${active ? "ON" : "OFF"}`;
  });

  // Piece filter & select all
  document.getElementById("filter-var-piece").addEventListener("change", loadVariations);
  document.getElementById("chk-select-all-vars").addEventListener("change", (e) => {
    if (e.target.checked) state.variations.forEach((v) => state.selectedVariations.add(v.id));
    else state.selectedVariations.clear();
    renderVariations();
  });

  // Render pending batch
  document.getElementById("btn-render-selected").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    btn.textContent = "Renderizando...";
    try {
      const ids = state.selectedVariations.size ? Array.from(state.selectedVariations) : null;
      const res = await api("/api/variations/render-batch", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(ids),
      });
      toast(`Renderizados: ${res.rendered_ids.length}${res.errors.length ? ` · Erros: ${res.errors.length}` : ""}`);
      await loadVariations();
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = "Renderizar Pendentes";
    }
  });

  // Approve & schedule selected
  document.getElementById("btn-approve-selected").addEventListener("click", async (e) => {
    const ids = Array.from(state.selectedVariations);
    if (!ids.length) {
      toast("Selecione ao menos 1 vídeo (ou clique em Aprovar direto no card).", true);
      return;
    }
    const btn = e.currentTarget;
    btn.disabled = true;
    try {
      const res = await api("/api/variations/approve-batch", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ variation_ids: ids, auto_schedule: true }),
      });
      toast(`${res.approved_ids.length} vídeo(s) aprovados e colocados na Agenda!`);
      state.selectedVariations.clear();
      document.getElementById("chk-select-all-vars").checked = false;
      await Promise.all([loadVariations(), loadSchedule()]);
      switchTab("calendario");
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
    }
  });

  // Edit Variation Form (live render progress + instant video reload inside modal)
  document.getElementById("form-edit-var").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const shouldRerender = e.submitter && e.submitter.dataset.rerender === "true";
    const varId = Number(form.elements.id.value);
    const saveBtn = document.getElementById("btn-edit-save-text");
    const renderBtn = document.getElementById("btn-edit-rerender");
    const approveBtn = document.getElementById("btn-edit-modal-approve");
    const hashtags = form.elements.hashtags.value
      .split(/\s+/)
      .map((s) => s.trim())
      .filter(Boolean);

    const editedSegments = _collectEditSegments();
    const payload = {
      audio_mode: form.elements.audio_mode.value,
      hook_text: form.elements.hook_text.value.trim() || null,
      hook_position: form.elements.hook_position ? form.elements.hook_position.value : "top",
      overlay_phrase: form.elements.overlay_phrase.value.trim() || null,
      cta_text: form.elements.cta_text.value.trim() || null,
      caption: form.elements.caption.value.trim(),
      hashtags,
      remove_silences: form.elements.remove_silences.checked,
      subtitles_enabled: form.elements.subtitles_enabled.checked,
    };
    if (editedSegments.length) {
      payload.segments = editedSegments;
    }

    let timerId = null;
    const startedAt = Date.now();
    if (saveBtn) saveBtn.disabled = true;
    if (renderBtn) renderBtn.disabled = true;
    if (approveBtn) approveBtn.disabled = true;

    try {
      await api(`/api/variations/${varId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (shouldRerender) {
        const updateClock = () => {
          const secs = Math.max(1, Math.round((Date.now() - startedAt) / 1000));
          if (renderBtn) renderBtn.textContent = `Renderizando... ${secs}s`;
          _setEditRenderState("loading", `Renderizando no Estilo D da Fran... ${secs}s`);
        };
        updateClock();
        timerId = setInterval(updateClock, 1000);

        const updatedVar = await api(`/api/variations/${varId}/render`, { method: "POST" });
        clearInterval(timerId);
        timerId = null;
        const totalSecs = Math.max(1, Math.round((Date.now() - startedAt) / 1000));

        _setEditRenderState(
          "done",
          `✓ Pronto! Novo MP4 renderizado em ${totalSecs}s — assista no player acima.`
        );
        const updatedMusicUrl =
          updatedVar.audio_mode !== "clean_voice" && updatedVar.selected_music && updatedVar.selected_music.play_url
            ? updatedVar.selected_music.play_url
            : "";
        _setEditModalVideo(updatedVar.video_url, updatedVar.thumb_url, true, updatedMusicUrl);
        if (approveBtn) {
          approveBtn.dataset.varId = String(updatedVar.id);
          approveBtn.classList.toggle(
            "hidden",
            ["scheduled", "delivered", "posted"].includes(updatedVar.status)
          );
        }
        toast("Novo MP4 pronto! Assista no player ao lado.");
        await loadVariations();
      } else {
        _setEditRenderState(
          "done",
          "✓ Alterações salvas! (Clique em Salvar & Re-renderizar MP4 se alterou cortes ou textos na tela.)"
        );
        toast("Alterações salvas!");
        await loadVariations();
      }
    } catch (err) {
      if (timerId) clearInterval(timerId);
      _setEditRenderState("error", `Erro ao renderizar: ${esc(err.message)}`);
      toast(err.message, true);
    } finally {
      if (timerId) clearInterval(timerId);
      if (saveBtn) saveBtn.disabled = false;
      if (renderBtn) {
        renderBtn.disabled = false;
        renderBtn.textContent = "Salvar & Re-renderizar MP4";
      }
      if (approveBtn) approveBtn.disabled = false;
    }
  });

  // Add a new cut/take row inside Edit Studio Modal
  document.getElementById("btn-edit-add-seg")?.addEventListener("click", () => {
    const form = document.getElementById("form-edit-var");
    const pieceId = Number(form?.dataset.pieceId);
    const piece = pieceById(pieceId);
    const videos = piece ? (piece.assets || []).filter((a) => a.media_type === "video") : [];
    const cur = _collectEditSegments();
    const first = videos[0];
    const nextAssetId = first ? first.id : cur[0]?.asset_id;
    if (!nextAssetId) {
      toast("Nenhum vídeo bruto disponível para esta peça.", true);
      return;
    }
    const maxEnd = first && first.duration_sec ? Math.min(first.duration_sec, 4.5) : 4.0;
    cur.push({ asset_id: nextAssetId, start_sec: 0.5, end_sec: Number(maxEnd.toFixed(1)), zoom: 1.0 });
    _renderEditSegments(pieceId, cur);
  });

  // Open piece storyboards (with timestamps!) straight from Edit Studio Modal
  document.getElementById("btn-edit-view-storyboards")?.addEventListener("click", () => {
    const form = document.getElementById("form-edit-var");
    const pieceId = Number(form?.dataset.pieceId);
    if (pieceId) window.openPieceStoryboards(pieceId);
  });

  // Delete variation directly from Edit Studio Modal
  document.getElementById("btn-edit-modal-delete")?.addEventListener("click", async (e) => {
    const varId = Number(e.currentTarget.dataset.varId);
    if (!varId) return;
    if (!confirm("Excluir esta variação de vídeo permanentemente?")) return;
    try {
      await api(`/api/variations/${varId}`, { method: "DELETE" });
      toast("Vídeo excluído.");
      closeModal("modal-edit-var");
      await Promise.all([loadVariations(), loadSchedule()]);
    } catch (err) {
      toast(err.message, true);
    }
  });

  // Approve directly from inside the Edit Studio Modal
  document.getElementById("btn-edit-modal-approve")?.addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    const varId = Number(btn.dataset.varId);
    if (!varId) return;
    await window.approveOne(varId, btn);
    closeModal("modal-edit-var");
  });

  // Generate Schedule
  document.getElementById("btn-generate-schedule").addEventListener("click", async () => {
    try {
      const res = await api("/api/schedule/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          posts_per_day: Number(document.getElementById("sched-ppd").value),
          min_hours_between_same_piece: Number(document.getElementById("sched-gap").value),
          start_date: document.getElementById("sched-start-date").value || null,
          reschedule_existing: document.getElementById("sched-reschedule").checked,
        }),
      });
      toast(`Grade atualizada: ${res.scheduled_count} vídeo(s) na agenda!`);
      await Promise.all([loadSchedule(), loadVariations()]);
    } catch (err) {
      toast(err.message, true);
    }
  });

  // Clear entire schedule
  document.getElementById("btn-clear-schedule").addEventListener("click", async (e) => {
    const total = state.schedule.total_slots || 0;
    if (!total) {
      toast("A agenda já está vazia.");
      return;
    }
    if (
      !confirm(
        `Desagendar TODOS os ${total} vídeo(s) da agenda?\n\nOs MP4s renderizados NÃO serão apagados — eles voltam para "Pronto".`
      )
    ) {
      return;
    }
    const btn = e.currentTarget;
    btn.disabled = true;
    try {
      const res = await api("/api/schedule", { method: "DELETE" });
      const extra =
        res.creatok_jobs_present > 0
          ? ` (${res.creatok_jobs_present} já enviados ao CreatOK precisam ser cancelados lá se desejar.)`
          : "";
      toast(`Agenda zerada: ${res.cleared_count} vídeo(s) desagendados!${extra}`);
      await Promise.all([loadSchedule(), loadVariations()]);
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
    }
  });

  // Bulk schedule to TikTok Shop via CreatOK
  document.getElementById("btn-deliver-creatok-all").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    btn.textContent = "Agendando no TikTok Shop...";
    try {
      const res = await api("/api/delivery/send", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ channel: "creatok" }),
      });
      const okCount = (res.delivered || []).filter((d) => d.channels && d.channels.creatok).length;
      const errCount = (res.errors || []).length;
      if (errCount && !okCount) {
        toast(res.errors[0].error, true);
      } else {
        toast(`TikTok Shop: ${okCount} agendado(s)${errCount ? ` · ${errCount} erro(s)` : ""}!`);
      }
      await Promise.all([loadSchedule(), loadVariations()]);
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = "Agendar Tudo no TikTok Shop";
    }
  });

  // Music Radar
  document.getElementById("btn-open-music-radar").addEventListener("click", () => {
    window.openMusicRadar("");
  });

  // Check Drive (1-click using configured Drive folder)
  document.getElementById("btn-sync-drive").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    btn.textContent = "Checando Drive...";
    try {
      const res = await api("/api/drive/sync", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          drive_url: state.settings.default_drive_folder_url || null,
          download_files: false,
          prepare_assets: false,
        }),
      });
      toast(`Drive checado: ${res.pieces_scanned} peça(s), ${res.assets_added} novo(s) arquivo(s).`);
      await loadPieces();
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = "Checar Drive";
    }
  });

  // Sync CreatOK Showcase & Auto-match
  document.getElementById("btn-creatok-automatch").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    btn.textContent = "Sincronizando vitrine...";
    try {
      const res = await api("/api/delivery/creatok/products?refresh=true&auto_match=true");
      const matched = (res.matched_pieces || []).length;
      toast(`Vitrine sincronizada (${res.count} produtos) · ${matched} peça(s) vinculadas!`);
      await Promise.all([loadPieces(), loadSchedule(), loadDeliveryStatus()]);
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = "Sincronizar Vitrine (CreatOK)";
    }
  });

  // Metrics modal & CSV upload
  document.getElementById("btn-open-add-metric").addEventListener("click", () => {
    openModal("modal-metric");
  });

  document.getElementById("form-metric").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const body = {
      piece_name: fd.get("piece_name"),
      format_type: fd.get("format_type"),
      posted_hour: Number(fd.get("posted_hour")),
      views: Number(fd.get("views") || 0),
      retention_3s_pct: Number(fd.get("retention_3s_pct") || 0),
      product_clicks: Number(fd.get("product_clicks") || 0),
      orders: Number(fd.get("orders") || 0),
      gmv_brl: Number(fd.get("gmv_brl") || 0),
    };
    try {
      await api("/api/analytics/records", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      e.currentTarget.reset();
      closeModal("modal-metric");
      toast("Métrica salva e Feedback Loop atualizado!");
      await loadAnalytics();
    } catch (err) {
      toast(err.message, true);
    }
  });

  document.getElementById("input-csv-file").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    try {
      const res = await api("/api/analytics/import-csv", { method: "POST", body: fd });
      toast(`CSV importado: ${res.imported} linha(s) adicionadas!`);
      await loadAnalytics();
    } catch (err) {
      toast(err.message, true);
    } finally {
      e.target.value = "";
    }
  });

  // Settings form & tools
  document.getElementById("form-settings").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const values = {};
    for (const [k, v] of fd.entries()) values[k] = String(v);
    try {
      await api("/api/settings", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ values }),
      });
      toast("Configurações salvas!");
      closeModal("modal-settings");
      await Promise.all([loadSettings(), loadDeliveryStatus()]);
    } catch (err) {
      toast(err.message, true);
    }
  });

  document.getElementById("btn-detect-creatok").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    try {
      const st = await api("/api/delivery/creatok/status");
      if (!st.cli_installed) {
        toast("CreatOK CLI não instalado na VPS.", true);
      } else if (!st.authenticated) {
        toast("Rode na VPS: creatok auth login --no-browser", true);
      } else if (st.connection_uid) {
        const form = document.getElementById("form-settings");
        if (form && form.elements.creatok_connection_uid) {
          form.elements.creatok_connection_uid.value = st.connection_uid;
        }
        const acc = (st.connections || [])[0];
        toast(`Conta CreatOK conectada: ${acc ? acc.name : st.connection_uid}!`);
      } else {
        toast("Nenhuma conta TikTok Shop encontrada no CreatOK.", true);
      }
      await loadDeliveryStatus();
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
    }
  });

  document.getElementById("btn-copy-fran-guide").addEventListener("click", () => {
    window.copyText(state.docs.fran || "");
  });

  document.getElementById("btn-view-playbook").addEventListener("click", () => {
    closeModal("modal-settings");
    document.getElementById("modal-preview-title").textContent = "Playbook TikTok Shop · Estilo D da Fran";
    document.getElementById("modal-preview-body").innerHTML = `<pre class="doc-viewer">${esc(state.docs.playbook || "")}</pre>`;
    openModal("modal-preview");
  });

  // Initial load
  try {
    await Promise.all([refreshAll(), loadDocs()]);
  } catch (err) {
    toast(`Erro ao carregar painel: ${err.message}`, true);
  }
});
