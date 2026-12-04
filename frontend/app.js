/* ==========================================================================
   Fran Calheira · TikTok Shop Studio — Frontend Controller
   ========================================================================== */

const state = {
  pieces: [],
  variations: [],
  schedule: { days: [], slots: [] },
  analytics: null,
  records: [],
  settings: {},
  deliveryStatus: null,
  docs: { playbook: "", fran: "" },
  selectedVariations: new Set(),
};

const FORMAT_LABELS = {
  talking_head: "Provador Falado",
  visual_tryon: "Look Visual + Frase",
  detail_closeup: "Detalhe & Caimento",
  problem_solution: "Dor → Solução",
  styling_multi: "Styling / Coleção",
};

const STATUS_META = {
  discovered: { label: "Indexado", cls: "" },
  downloaded: { label: "Baixado", cls: "tag-amber" },
  prepared: { label: "Preparado", cls: "tag-sage" },
  planned: { label: "Planejado", cls: "tag-amber" },
  rendering: { label: "Renderizando...", cls: "tag-accent" },
  ready: { label: "Pronto p/ Revisão", cls: "tag-accent" },
  approved: { label: "Aprovado", cls: "tag-sage" },
  scheduled: { label: "Agendado", cls: "tag-sage" },
  scheduled_creatok: { label: "Agendado TikTok Shop", cls: "tag-sage" },
  delivered: { label: "Entregue", cls: "tag-sage" },
  posted: { label: "Postado", cls: "tag-sage" },
  notified: { label: "Telegram Enviado", cls: "tag-sage" },
  sent_draft: { label: "Nos Rascunhos TikTok", cls: "tag-sage" },
  exported: { label: "Exportado", cls: "tag-sage" },
  error: { label: "Erro", cls: "tag-danger" },
};

async function api(path, options = {}) {
  const res = await fetch(path, options);
  const contentType = res.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await res.json() : await res.text();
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

function closeModal(id) {
  document.getElementById(id).classList.add("hidden");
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
}

async function loadSettings() {
  const data = await api("/api/settings");
  state.settings = data.values || {};
  const driveInput = document.getElementById("input-drive-url");
  if (driveInput && !driveInput.value) {
    driveInput.value = state.settings.default_drive_folder_url || "";
  }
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
  setDot("dot-export", true);
  setDot("dot-telegram", st.telegram_configured);
  setDot("dot-tiktok", st.tiktok && st.tiktok.connected);
}

async function loadPieces() {
  const data = await api("/api/pieces");
  state.pieces = data.pieces || [];
  renderPieces();
  populatePieceFilter();
}

async function loadVariations() {
  const pieceId = document.getElementById("filter-var-piece")?.value || "";
  const status = document.getElementById("filter-var-status")?.value || "";
  const params = new URLSearchParams();
  if (pieceId) params.set("piece_id", pieceId);
  if (status) params.set("status", status);
  const qs = params.toString() ? `?${params.toString()}` : "";
  const data = await api(`/api/variations${qs}`);
  state.variations = data.variations || [];
  document.getElementById("badge-revisao").textContent = String(state.variations.length);
  renderVariations();
}

async function loadSchedule() {
  const data = await api("/api/schedule");
  state.schedule = data;
  document.getElementById("badge-calendario").textContent = String(data.total_slots || 0);
  renderSchedule();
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
  const [pb, fran] = await Promise.all([
    api("/api/docs/playbook"),
    api("/api/docs/fran-guide"),
  ]);
  state.docs.playbook = pb;
  state.docs.fran = fran;
  document.getElementById("doc-viewer-content").textContent = pb;
}

/* --- Renderers --- */
function populatePieceFilter() {
  const sel = document.getElementById("filter-var-piece");
  if (!sel) return;
  const current = sel.value;
  sel.innerHTML = `<option value="">Todas as peças</option>` + state.pieces
    .map((p) => `<option value="${p.id}">${esc(p.name)}</option>`)
    .join("");
  sel.value = current;
}

function renderPieces() {
  const totalAssets = state.pieces.reduce((s, p) => s + p.asset_count, 0);
  const totalPrepared = state.pieces.reduce((s, p) => s + p.prepared_count, 0);
  const totalVars = state.pieces.reduce((s, p) => s + p.variation_count, 0);

  document.getElementById("stat-pieces").textContent = String(state.pieces.length);
  document.getElementById("stat-assets").textContent = String(totalAssets);
  document.getElementById("stat-prepared").textContent = String(totalPrepared);
  document.getElementById("stat-variations").textContent = String(totalVars);

  const container = document.getElementById("pieces-container");
  if (!state.pieces.length) {
    container.innerHTML = `
      <div class="empty-state">
        <h3>Nenhuma peça sincronizada ainda</h3>
        <p>Clique em <strong>Sincronizar Drive</strong> acima para listar as pastas da Fran.</p>
      </div>`;
    return;
  }

  container.innerHTML = state.pieces
    .map((p) => {
      const assetsHtml = p.assets
        .map((a) => {
          const dur = a.duration_sec ? `${a.duration_sec.toFixed(1)}s` : a.media_type.toUpperCase();
          const hdr = a.is_hdr ? `<span class="tag tag-amber">HDR</span>` : "";
          const speech =
            a.status === "prepared"
              ? a.has_speech
                ? `<span class="tag tag-sage">Falado</span>`
                : `<span class="tag">Visual</span>`
              : "";
          const sbBtn = a.storyboard_url
            ? `<button class="btn btn-ghost btn-sm" onclick="viewStoryboard('${esc(a.storyboard_url)}', '${esc(p.name)} · ${esc(a.filename)}')">Storyboard</button>`
            : "";
          return `
            <div class="asset-row">
              <span class="asset-name" title="${esc(a.filename)} (${esc(a.drive_file_id)})">${esc(a.filename)}</span>
              <div class="asset-badges">
                <span class="tag">${dur}</span>
                ${hdr}
                ${speech}
                ${sbBtn}
              </div>
            </div>`;
        })
        .join("");

      const creatokBadge = p.creatok_product_id
        ? `<div class="asset-badges" style="margin-top:6px"><span class="tag tag-sage" title="ID: ${esc(p.creatok_product_id)}">Carrinho CreatOK: ${esc((p.creatok_product_title || p.creatok_product_id).slice(0, 42))}</span></div>`
        : `<div class="asset-badges" style="margin-top:6px"><span class="tag tag-amber">Carrinho CreatOK: não vinculado</span></div>`;

      return `
        <article class="piece-card">
          <div class="piece-head">
            <div>
              <h3 class="piece-title">${esc(p.name)}</h3>
              <div class="piece-meta">${p.video_count} vídeo(s) · ${p.prepared_count}/${p.asset_count} preparados · ${p.variation_count} variação(ões)</div>
              ${creatokBadge}
            </div>
            ${tagHtml(p.status)}
          </div>
          <div class="asset-list">${assetsHtml || '<p class="muted">Sem arquivos de mídia.</p>'}</div>
          <div class="piece-actions">
            <button class="btn btn-secondary btn-sm" onclick="preparePiece(${p.id}, this)">Baixar &amp; Preparar</button>
            <button class="btn btn-secondary btn-sm" onclick="autoPlanPiece(${p.id}, this)">Gerar 3 Variações</button>
            <button class="btn btn-secondary btn-sm" onclick="openCreatokProductModal(${p.id})">Vincular Carrinho</button>
            <button class="btn btn-ghost btn-sm" onclick="editPieceHint(${p.id})">Notas</button>
          </div>
        </article>`;
    })
    .join("");
}

function renderVariations() {
  const container = document.getElementById("variations-container");
  if (!state.variations.length) {
    container.innerHTML = `
      <div class="empty-state">
        <h3>Nenhuma variação encontrada</h3>
        <p>Importe o <code>edit_plan.json</code> do Gemini Neon ou clique em <strong>Auto-Planejar Offline</strong>.</p>
      </div>`;
    return;
  }

  container.innerHTML = state.variations
    .map((v) => {
      const checked = state.selectedVariations.has(v.id) ? "checked" : "";
      const fmt = FORMAT_LABELS[v.format_type] || v.format_type;
      const dur = v.rendered_duration_sec ? `${v.rendered_duration_sec.toFixed(1)}s` : "—";
      const audioLabel = v.audio_mode === "clean_voice" ? "Voz limpa" : "Mudo (som viral)";
      const previewInner = v.video_url
        ? `<video src="${esc(v.video_url)}?t=${encodeURIComponent(v.updated_at || "")}" poster="${esc(v.thumb_url || "")}" controls playsinline preload="metadata"></video>`
        : `<div class="var-placeholder">
             <p>Variação planejada (${esc(v.generated_by)})</p>
             <button class="btn btn-primary btn-sm" onclick="renderOne(${v.id}, this)">Renderizar MP4 Agora</button>
           </div>`;

      return `
        <article class="var-card">
          <div class="var-card-head">
            <label class="var-check-wrap">
              <input type="checkbox" ${checked} onchange="toggleVarSelect(${v.id}, this.checked)" />
              <div>
                <strong>${esc(v.piece_name)}</strong>
                <div class="var-code">${esc(v.variation_code)} · ${dur}</div>
              </div>
            </label>
            ${tagHtml(v.status)}
          </div>

          <div class="var-preview">
            ${previewInner}
            <div class="safezone-overlay">
              <div class="sz-top">TOPO BLOQUEADO (240px)</div>
              <div class="sz-right"></div>
              <div class="sz-bottom">CARRINHO LARANJA + LEGENDA TIKTOK SHOP (660px)</div>
            </div>
          </div>

          <div class="var-body">
            <div class="asset-badges">
              <span class="tag tag-accent">${esc(fmt)}</span>
              <span class="tag">${audioLabel}</span>
            </div>
            <h3 class="var-title">${esc(v.title)}</h3>
            ${v.hook_text ? `<p class="var-hook"><strong>Hook:</strong> ${esc(v.hook_text)}</p>` : ""}
            <p class="var-caption">${esc(v.caption)}</p>
            ${v.error_message ? `<p class="tag tag-danger">${esc(v.error_message.slice(0, 120))}</p>` : ""}
          </div>

          <div class="var-footer">
            <button class="btn btn-secondary btn-sm" onclick="openEditVar(${v.id})">Editar / Re-render</button>
            <button class="btn btn-secondary btn-sm" onclick="copyVarCaption(${v.id})">Copiar Copy</button>
            <button class="btn btn-ghost btn-sm" onclick="viewPostingSheet(${v.id})">Ficha 20s</button>
            ${v.video_url ? `<a class="btn btn-ghost btn-sm" href="${esc(v.video_url)}" download>Baixar MP4</a>` : ""}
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
        <h3>Calendário ainda vazio</h3>
        <p>Renderize suas variações e clique em <strong>Gerar / Atualizar Grade</strong> para agendar 4–6 posts/dia nos picos do Brasil.</p>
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
          const cartLabel = s.creatok_product_title || s.product_search_hint;
          const soundHint = s.creatok_music_title
            ? `Música Shop: ${s.creatok_music_title}`
            : (s.suggested_sounds || [])[0] || "Áudio em alta no TikTok Brasil";
          const jobTag = s.creatok_job_id
            ? `<span class="tag tag-sage" title="CreatOK Job ${esc(s.creatok_job_id)}">CreatOK OK</span>`
            : "";
          return `
            <div class="slot-row">
              <div>
                <span class="slot-time">${esc(s.local_time)}</span>
                <span class="slot-sub">${esc(s.slot_label)}</span>
              </div>
              <div>
                <div class="slot-info-title">
                  ${esc(s.piece_name)} · <span class="var-code">${esc(s.variation_code)}</span>
                  ${tagHtml(s.status)}
                  ${jobTag}
                </div>
                <div class="slot-info-meta">
                  ${esc(fmt)} · Carrinho: <strong>${esc(cartLabel)}</strong> · ${esc(soundHint)}
                </div>
              </div>
              <div class="slot-actions">
                <button class="btn btn-primary btn-sm" onclick="deliverSlot(${s.id}, 'creatok', this)">TikTok Shop (CreatOK)</button>
                <button class="btn btn-secondary btn-sm" onclick="copyText(${JSON.stringify(s.full_caption)})">Copiar Legenda</button>
                <button class="btn btn-secondary btn-sm" onclick="viewPostingSheet(${s.variation_id})">Ficha 20s</button>
                <button class="btn btn-secondary btn-sm" onclick="deliverSlot(${s.id}, 'telegram', this)">Telegram</button>
                <button class="btn btn-ghost btn-sm" onclick="markSlotPosted(${s.id})">Marcar Postado</button>
                <button class="btn btn-ghost btn-sm" onclick="unscheduleSlot(${s.id})">Desagendar</button>
              </div>
            </div>`;
        })
        .join("");

      return `
        <section class="day-block">
          <div class="day-header">
            <h2 class="day-title">${formattedDate}</h2>
            <span class="tag">${day.slots.length} vídeo(s) programados</span>
          </div>
          <div class="slot-list">${rowsHtml}</div>
        </section>`;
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
          <td>${f.avg_retention_3s_pct}%</td>
          <td>${f.orders}</td>
          <td>R$ ${f.gmv_brl.toFixed(2)}</td>
        </tr>`
      )
      .join("") || `<tr><td colspan="6" class="muted">Sem registros ainda.</td></tr>`;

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
      .join("") || `<tr><td colspan="5" class="muted">Sem registros ainda.</td></tr>`;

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
      .join("") || `<tr><td colspan="9" class="muted">Registre suas primeiras postagens ou importe o CSV do TikTok Studio.</td></tr>`;
}

/* --- Actions --- */
window.viewStoryboard = function (url, title) {
  document.getElementById("modal-preview-title").textContent = title;
  document.getElementById("modal-preview-body").innerHTML = `<img class="storyboard-img" src="${esc(url)}" alt="Storyboard" />`;
  openModal("modal-preview");
};

window.viewPostingSheet = async function (varId) {
  try {
    const text = await api(`/api/delivery/sheet/${varId}`);
    document.getElementById("modal-preview-title").textContent = "Ficha de Postagem (20s no Celular)";
    document.getElementById("modal-preview-body").innerHTML = `
      <pre class="doc-viewer">${esc(text)}</pre>
      <div class="modal-footer">
        <button class="btn btn-primary" onclick="copyText(${JSON.stringify(text)})">Copiar Ficha Completa</button>
      </div>`;
    openModal("modal-preview");
  } catch (err) {
    toast(err.message, true);
  }
};

window.copyText = async function (txt) {
  try {
    await navigator.clipboard.writeText(txt);
    toast("Copiado para a área de transferência!");
  } catch {
    toast("Não foi possível copiar automaticamente.", true);
  }
};

window.copyVarCaption = function (varId) {
  const v = state.variations.find((x) => x.id === varId);
  if (!v) return;
  const full = [v.caption, (v.hashtags || []).join(" ")].filter(Boolean).join("\n\n");
  window.copyText(full);
};

window.preparePiece = async function (pieceId, btn) {
  btn.disabled = true;
  btn.textContent = "Baixando e preparando...";
  try {
    const res = await api(`/api/pieces/${pieceId}/prepare`, { method: "POST" });
    toast(`Peça preparada: ${res.prepared_count} arquivo(s) + storyboards prontos!`);
    await loadPieces();
  } catch (err) {
    toast(err.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = "Baixar & Preparar";
  }
};

window.autoPlanPiece = async function (pieceId, btn) {
  btn.disabled = true;
  try {
    const res = await api(`/api/pieces/${pieceId}/auto-plan`, { method: "POST" });
    toast(`Geradas ${res.created + res.updated} variações anti-repetição!`);
    await Promise.all([loadPieces(), loadVariations()]);
  } catch (err) {
    toast(err.message, true);
  } finally {
    btn.disabled = false;
  }
};

window.editPieceHint = async function (pieceId) {
  const piece = state.pieces.find((p) => p.id === pieceId);
  if (!piece) return;
  const url = prompt("Link do produto no TikTok Shop (opcional):", piece.product_url || "");
  if (url === null) return;
  const hint = prompt("Nome para buscar na vitrine do carrinho:", piece.product_hint || piece.name);
  if (hint === null) return;
  try {
    await api(`/api/pieces/${pieceId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ product_url: url, product_hint: hint }),
    });
    toast("Dados do produto atualizados!");
    await loadPieces();
  } catch (err) {
    toast(err.message, true);
  }
};

window.openCreatokProductModal = async function (pieceId, refresh = false, query = "") {
  const piece = state.pieces.find((p) => p.id === pieceId);
  const titleEl = document.getElementById("modal-preview-title");
  const bodyEl = document.getElementById("modal-preview-body");
  titleEl.textContent = `Vincular Carrinho CreatOK · ${piece ? piece.name : "Peça"}`;
  bodyEl.innerHTML = `<p class="muted">Carregando vitrine do TikTok Shop via CreatOK...</p>`;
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
             <span class="field-label">Peça gravada pela Fran (${esc(piece.name)}) — compare com a foto do produto abaixo</span>
             <a class="btn btn-ghost btn-sm" href="${esc(firstSb.storyboard_url)}" target="_blank" rel="noopener">Abrir Storyboard</a>
           </div>
           <img src="${esc(firstSb.storyboard_url)}" alt="Storyboard ${esc(piece.name)}" style="width:100%; max-height:170px; object-fit:cover; border-radius:var(--radius-sm); border:1px solid var(--border)" />
         </div>`
      : "";

    const listHtml = products.length
      ? products
          .map((prod, idx) => {
            const isCurrent = piece && piece.creatok_product_id === prod.product_id;
            const thumbHtml = prod.image_url
              ? `<a href="${esc(prod.image_url)}" target="_blank" rel="noopener" title="Abrir foto do produto em tamanho real" style="flex-shrink:0">
                   <img src="${esc(prod.image_url)}" alt="${esc(prod.product_title)}" style="width:64px; height:64px; object-fit:cover; border-radius:8px; border:1px solid var(--border); display:block" />
                 </a>`
              : `<div style="width:64px; height:64px; border-radius:8px; border:1px dashed var(--border-strong); display:grid; place-items:center; font-size:10px; color:var(--ink-muted); flex-shrink:0">Sem foto</div>`;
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
      : `<p class="muted">Nenhum produto encontrado na vitrine. Clique em "Sincronizar Vitrine" ou adicione produtos à vitrine da Fran no TikTok Shop.</p>`;

    bodyEl.innerHTML = `
      ${currentLinkedHtml}
      ${refVisualHtml}
      <div class="toolbar" style="margin-bottom:12px">
        <div class="toolbar-filters" style="flex:1">
          <input type="text" id="creatok-prod-search" value="${esc(query)}" placeholder="Buscar produto na vitrine..." style="min-width:220px" />
          <button class="btn btn-secondary btn-sm" onclick="openCreatokProductModal(${pieceId}, false, document.getElementById('creatok-prod-search').value.trim())">Buscar</button>
        </div>
        <button class="btn btn-secondary btn-sm" onclick="openCreatokProductModal(${pieceId}, true, document.getElementById('creatok-prod-search').value.trim())">Sincronizar Vitrine</button>
      </div>
      <div class="asset-list" style="max-height:380px">${listHtml}</div>
    `;
  } catch (err) {
    bodyEl.innerHTML = `
      <p class="tag tag-danger">${esc(err.message)}</p>
      <p class="muted" style="margin-top:10px">Verifique se o <code>@creatok/cli</code> está autenticado na VPS (<code>creatok auth login --no-browser</code>).</p>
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
    toast("Vínculo removido. Escolha o produto correto abaixo.");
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

window.openMusicRadar = async function (query = "") {
  const titleEl = document.getElementById("modal-preview-title");
  const bodyEl = document.getElementById("modal-preview-body");
  titleEl.textContent = "Radar de Músicas Virais BR · TikTok Shop";
  bodyEl.innerHTML = `<p class="muted">Consultando biblioteca oficial do TikTok Shop (CreatOK) e ranking TokChart Brasil...</p>`;
  openModal("modal-preview");

  try {
    const qs = query ? `?query=${encodeURIComponent(query)}` : "";
    const res = await api(`/api/delivery/creatok/music${qs}`);
    const official = res.official_selectable_music || [];
    const radar = res.tokchart_brazil_radar || [];
    state.radarTracks = radar;

    const officialHtml = official.length
      ? official
          .map((m) => {
            const title = m.title || m.name || m.music_name || "Faixa TikTok Shop";
            const author = m.author || m.artist || m.singer || "";
            const mid = m.music_id || m.id || "";
            return `
              <div class="asset-row">
                <div style="min-width:0; flex:1">
                  <strong>${esc(title)}</strong>
                  ${author ? `<span class="muted" style="margin:0 0 0 6px">· ${esc(author)}</span>` : ""}
                  ${mid ? `<div class="var-code">ID: ${esc(mid)}</div>` : ""}
                </div>
                <span class="tag tag-sage">Oficial Shop</span>
              </div>`;
          })
          .join("")
      : `<p class="muted">${res.creatok_error ? esc(res.creatok_error) : "Nenhuma música oficial retornada para esta busca."}</p>`;

    const radarHtml = radar.length
      ? radar
          .map(
            (t, idx) => `
          <div class="asset-row">
            <span><strong>#${idx + 1}</strong> ${esc(t.title)}</span>
            <button class="btn btn-secondary btn-sm" onclick="openMusicRadar(state.radarTracks[${idx}].title)">Buscar na Biblioteca Shop</button>
          </div>`
          )
          .join("")
      : `<p class="muted">Radar TokChart Brasil temporariamente indisponível.</p>`;

    bodyEl.innerHTML = `
      <p class="muted">
        Vídeos <strong>visuais (mudos)</strong> recebem música oficial automaticamente pelo CreatOK. Vídeos <strong>falados</strong> mantêm a voz da Fran protegida (sem música por cima).
      </p>
      <div class="toolbar" style="margin-bottom:14px">
        <div class="toolbar-filters" style="flex:1">
          <input type="text" id="music-radar-search" value="${esc(query)}" placeholder="Buscar música comercial na biblioteca oficial BR..." style="min-width:260px" />
          <button class="btn btn-primary btn-sm" onclick="openMusicRadar(document.getElementById('music-radar-search').value.trim())">Buscar no TikTok Shop</button>
          ${query ? `<button class="btn btn-ghost btn-sm" onclick="openMusicRadar('')">Ver em Alta</button>` : ""}
        </div>
      </div>
      <h3 class="subsection-title" style="margin-top:6px">Biblioteca Oficial Selecionável (CreatOK TikTok Shop BR)</h3>
      <div class="asset-list" style="max-height:220px; margin-bottom:16px">${officialHtml}</div>
      <h3 class="subsection-title">Radar Viral TokChart Brasil (Hoje)</h3>
      <div class="asset-list" style="max-height:220px">${radarHtml}</div>
    `;
  } catch (err) {
    bodyEl.innerHTML = `<p class="tag tag-danger">${esc(err.message)}</p>`;
  }
};

window.toggleVarSelect = function (varId, checked) {
  if (checked) state.selectedVariations.add(varId);
  else state.selectedVariations.delete(varId);
};

window.renderOne = async function (varId, btn) {
  if (btn) {
    btn.disabled = true;
    btn.textContent = "Renderizando FFmpeg...";
  }
  try {
    await api(`/api/variations/${varId}/render`, { method: "POST" });
    toast(`Variação #${varId} renderizada com sucesso!`);
    await loadVariations();
  } catch (err) {
    toast(err.message, true);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = "Renderizar MP4 Agora";
    }
  }
};

window.openEditVar = function (varId) {
  const v = state.variations.find((x) => x.id === varId);
  if (!v) return;
  const form = document.getElementById("form-edit-var");
  document.getElementById("edit-var-heading").textContent = `${v.piece_name} · ${v.variation_code}`;
  form.elements.id.value = v.id;
  form.elements.title.value = v.title || "";
  form.elements.format_type.value = v.format_type || "visual_tryon";
  form.elements.audio_mode.value = v.audio_mode || "mute_for_trending";
  form.elements.hook_text.value = v.hook_text || "";
  form.elements.overlay_phrase.value = v.overlay_phrase || "";
  form.elements.cta_text.value = v.cta_text || "";
  form.elements.product_search_hint.value = v.product_search_hint || "";
  form.elements.caption.value = v.caption || "";
  form.elements.hashtags.value = (v.hashtags || []).join(" ");
  form.elements.suggested_sounds.value = (v.suggested_sounds || []).join("\n");
  form.elements.remove_silences.checked = Boolean(v.remove_silences);
  form.elements.subtitles_enabled.checked = Boolean(v.subtitles_enabled);
  openModal("modal-edit-var");
};

window.deliverSlot = async function (slotId, channel, btn) {
  const prevText = btn ? btn.textContent : "";
  if (btn) {
    btn.disabled = true;
    if (channel === "creatok") btn.textContent = "Agendando...";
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
      const msg =
        channel === "creatok"
          ? "Vídeo agendado no TikTok Shop (com carrinho) via CreatOK!"
          : `Entrega concluída via ${channel}!`;
      toast(msg);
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

window.markSlotPosted = async function (slotId) {
  const slot = (state.schedule.slots || []).find((s) => s.id === slotId);
  if (!slot) return;
  try {
    await api(`/api/schedule/${slotId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scheduled_at: slot.scheduled_at, status: "posted" }),
    });
    toast("Slot marcado como postado!");
    await Promise.all([loadSchedule(), loadVariations()]);
  } catch (err) {
    toast(err.message, true);
  }
};

window.unscheduleSlot = async function (slotId) {
  try {
    await api(`/api/schedule/${slotId}`, { method: "DELETE" });
    toast("Vídeo desagendado do calendário!");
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
  // Navigation
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  // Modals close
  document.querySelectorAll("[data-close-modal]").forEach((btn) => {
    btn.addEventListener("click", () => closeModal(btn.dataset.closeModal));
  });

  // Sync Drive
  document.getElementById("btn-sync-drive").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    btn.textContent = "Sincronizando...";
    try {
      const res = await api("/api/drive/sync", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          drive_url: document.getElementById("input-drive-url").value.trim() || null,
          piece_filter: document.getElementById("input-piece-filter").value.trim() || null,
          download_files: document.getElementById("chk-download-files").checked,
          prepare_assets: document.getElementById("chk-prepare-assets").checked,
        }),
      });
      toast(`Drive sincronizado: ${res.pieces_scanned} peça(s), ${res.assets_added} novo(s) arquivo(s).`);
      await loadPieces();
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = "Sincronizar Drive";
    }
  });

  // Import Gemini Neon Plan Modal
  document.getElementById("btn-open-import-plan").addEventListener("click", () => {
    openModal("modal-import-plan");
  });

  document.getElementById("btn-submit-import-plan").addEventListener("click", async () => {
    const raw = document.getElementById("textarea-plan-json").value.trim();
    try {
      const parsed = JSON.parse(raw);
      const res = await api("/api/variations/import-plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(parsed),
      });
      toast(`Plano Neon importado: ${res.created} criadas, ${res.updated} atualizadas!`);
      closeModal("modal-import-plan");
      await Promise.all([loadPieces(), loadVariations()]);
      switchTab("revisao");
    } catch (err) {
      toast(`Erro no JSON: ${err.message}`, true);
    }
  });

  // Auto-plan offline
  document.getElementById("btn-auto-plan-all").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    try {
      const res = await api("/api/variations/auto-plan", { method: "POST" });
      toast(`Auto-planejamento concluído: ${res.created + res.updated} variações.`);
      await Promise.all([loadPieces(), loadVariations()]);
      switchTab("revisao");
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
    }
  });

  // Safe Zone Overlay Toggle
  document.getElementById("btn-toggle-safezone").addEventListener("click", (e) => {
    const active = document.body.classList.toggle("show-safezone");
    e.currentTarget.textContent = `Overlay Safe Zone: ${active ? "ON" : "OFF"}`;
  });

  // Filters & Select all
  document.getElementById("filter-var-piece").addEventListener("change", loadVariations);
  document.getElementById("filter-var-status").addEventListener("change", loadVariations);
  document.getElementById("chk-select-all-vars").addEventListener("change", (e) => {
    if (e.target.checked) state.variations.forEach((v) => state.selectedVariations.add(v.id));
    else state.selectedVariations.clear();
    renderVariations();
  });

  // Render batch
  document.getElementById("btn-render-selected").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    btn.textContent = "Renderizando lote...";
    try {
      const ids = state.selectedVariations.size ? Array.from(state.selectedVariations) : null;
      const res = await api("/api/variations/render-batch", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(ids),
      });
      toast(`Renderizadas: ${res.rendered_ids.length} · Erros: ${res.errors.length}`);
      await loadVariations();
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = "Renderizar Pendentes";
    }
  });

  // Approve & Schedule selected
  document.getElementById("btn-approve-selected").addEventListener("click", async (e) => {
    const ids = Array.from(state.selectedVariations);
    if (!ids.length) {
      toast("Selecione ao menos 1 variação renderizada para aprovar.", true);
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
      toast(`Aprovadas: ${res.approved_ids.length} · Agendadas no calendário!`);
      state.selectedVariations.clear();
      await Promise.all([loadVariations(), loadSchedule()]);
      switchTab("calendario");
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
    }
  });

  // Edit Variation Form
  document.getElementById("form-edit-var").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const submitter = e.submitter;
    const shouldRerender = submitter && submitter.dataset.rerender === "true";
    const varId = Number(form.elements.id.value);
    const hashtags = form.elements.hashtags.value
      .split(/\s+/)
      .map((s) => s.trim())
      .filter(Boolean);
    const sounds = form.elements.suggested_sounds.value
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean);

    const payload = {
      title: form.elements.title.value.trim(),
      format_type: form.elements.format_type.value,
      audio_mode: form.elements.audio_mode.value,
      hook_text: form.elements.hook_text.value.trim() || null,
      overlay_phrase: form.elements.overlay_phrase.value.trim() || null,
      cta_text: form.elements.cta_text.value.trim() || null,
      product_search_hint: form.elements.product_search_hint.value.trim() || null,
      caption: form.elements.caption.value.trim(),
      hashtags,
      suggested_sounds: sounds,
      remove_silences: form.elements.remove_silences.checked,
      subtitles_enabled: form.elements.subtitles_enabled.checked,
    };

    try {
      await api(`/api/variations/${varId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (shouldRerender) {
        toast("Salvo! Re-renderizando MP4...");
        await api(`/api/variations/${varId}/render`, { method: "POST" });
        toast("MP4 re-renderizado com sucesso!");
      } else {
        toast("Alterações salvas!");
      }
      closeModal("modal-edit-var");
      await loadVariations();
    } catch (err) {
      toast(err.message, true);
    }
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
      toast(`Grade atualizada: ${res.scheduled_count} vídeo(s) agendados!`);
      await Promise.all([loadSchedule(), loadVariations()]);
    } catch (err) {
      toast(err.message, true);
    }
  });

  // Clear entire calendar schedule
  document.getElementById("btn-clear-schedule").addEventListener("click", async (e) => {
    const total = state.schedule.total_slots || 0;
    if (!total) {
      toast("O calendário já está vazio.");
      return;
    }
    if (
      !confirm(
        `Desagendar TODOS os ${total} vídeo(s) do calendário?\n\nOs MP4s renderizados NÃO serão apagados — eles voltam para "Pronto p/ Revisão".`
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
          ? ` (Atenção: ${res.creatok_jobs_present} já tinham sido enviados ao CreatOK — cancele lá se necessário.)`
          : "";
      toast(`Calendário limpo: ${res.cleared_count} vídeo(s) desagendados!${extra}`);
      await Promise.all([loadSchedule(), loadVariations()]);
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
    }
  });

  // Sync CreatOK Showcase & Auto-match Pieces
  document.getElementById("btn-creatok-automatch").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    btn.textContent = "Sincronizando vitrine...";
    try {
      const res = await api("/api/delivery/creatok/products?refresh=true&auto_match=true");
      const matched = (res.matched_pieces || []).length;
      toast(`Vitrine sincronizada (${res.count} produtos) · ${matched} peça(s) vinculadas automaticamente!`);
      await Promise.all([loadPieces(), loadSchedule(), loadDeliveryStatus()]);
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = "Sincronizar Vitrine (CreatOK)";
    }
  });

  // Viral Music Radar BR
  document.getElementById("btn-open-music-radar").addEventListener("click", () => {
    window.openMusicRadar("");
  });

  // Bulk schedule all pending slots to TikTok Shop via CreatOK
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
        toast(`CreatOK TikTok Shop: ${okCount} vídeo(s) agendado(s)${errCount ? ` · ${errCount} erro(s)` : ""}!`, errCount > 0 && okCount === 0);
      }
      await Promise.all([loadSchedule(), loadVariations()]);
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = "Agendar Tudo no TikTok Shop";
    }
  });

  // Export all EDITADOS
  document.getElementById("btn-deliver-export-all").addEventListener("click", async () => {
    try {
      const res = await api("/api/delivery/send", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ channel: "export" }),
      });
      toast(`Exportados ${res.delivered.length} vídeo(s) + fichas para data/EDITADOS!`);
      await loadSchedule();
    } catch (err) {
      toast(err.message, true);
    }
  });

  // Metrics form & CSV upload
  document.getElementById("form-metric").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const body = {
      piece_name: fd.get("piece_name"),
      format_type: fd.get("format_type"),
      posted_hour: Number(fd.get("posted_hour")),
      hook_text: fd.get("hook_text") || null,
      views: Number(fd.get("views") || 0),
      retention_3s_pct: Number(fd.get("retention_3s_pct") || 0),
      product_clicks: Number(fd.get("product_clicks") || 0),
      orders: Number(fd.get("orders") || 0),
      gmv_brl: Number(fd.get("gmv_brl") || 0),
      commission_brl: Number(fd.get("commission_brl") || 0),
      sound_used: fd.get("sound_used") || null,
    };
    try {
      await api("/api/analytics/records", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      e.currentTarget.reset();
      toast("Métrica salva e Feedback Loop atualizado para o Gemini Neon!");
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
      toast(`CSV importado: ${res.imported} linha(s) adicionadas ao Feedback Loop!`);
      await loadAnalytics();
    } catch (err) {
      toast(err.message, true);
    } finally {
      e.target.value = "";
    }
  });

  // Settings & Docs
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
      await Promise.all([loadSettings(), loadDeliveryStatus()]);
    } catch (err) {
      toast(err.message, true);
    }
  });

  document.querySelectorAll(".doc-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".doc-tab").forEach((b) => b.classList.toggle("active", b === btn));
      const key = btn.dataset.doc;
      document.getElementById("doc-viewer-content").textContent = state.docs[key] || "";
    });
  });

  document.getElementById("btn-detect-creatok").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    try {
      const st = await api("/api/delivery/creatok/status");
      if (!st.cli_installed) {
        toast("CreatOK CLI ainda não instalado na VPS.", true);
      } else if (!st.authenticated) {
        toast("CreatOK instalado, mas falta rodar: creatok auth login --no-browser na VPS.", true);
      } else if (st.connection_uid) {
        const form = document.getElementById("form-settings");
        if (form && form.elements.creatok_connection_uid) {
          form.elements.creatok_connection_uid.value = st.connection_uid;
        }
        const acc = (st.connections || [])[0];
        toast(`Conta CreatOK detectada: ${acc ? acc.name : st.connection_uid} (${st.connections.length} conta(s))!`);
      } else {
        toast("CreatOK autenticado, mas nenhuma conta TikTok Shop conectada no painel web.", true);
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

  document.getElementById("btn-connect-tiktok").addEventListener("click", async () => {
    try {
      const res = await api("/api/delivery/tiktok/connect");
      window.open(res.authorize_url, "_blank", "noopener");
    } catch (err) {
      toast(err.message, true);
    }
  });

  // Initial load
  try {
    await Promise.all([refreshAll(), loadDocs()]);
  } catch (err) {
    toast(`Erro ao carregar dados iniciais: ${err.message}`, true);
  }
});
