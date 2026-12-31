// Cat_flip — carga de archivos y llamadas fetch al backend
// ── FILE UPLOAD ─────────────────────────────────────────────────────────
const uploadArea = document.getElementById('upload-area');
uploadArea.addEventListener('dragover', e => { e.preventDefault(); uploadArea.classList.add('drag-over'); });
uploadArea.addEventListener('dragleave', () => uploadArea.classList.remove('drag-over'));
uploadArea.addEventListener('drop', e => {
  e.preventDefault(); uploadArea.classList.remove('drag-over');
  // Varios archivos a la vez → consolidación batch (Multi-File Batch Merge)
  if (e.dataTransfer.files.length > 1) openBatchMerge(e.dataTransfer.files);
  else if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
});
document.getElementById('file-input').addEventListener('change', e => {
  if (e.target.files[0]) handleFile(e.target.files[0]);
});

async function handleFile(file) {
  closeDatasetPicker();
  const name = file.name.toLowerCase();
  // F3.4: un .catrecipe/.catflip.json suelto NO es un dataset — se abre
  // directamente en el ExecutePipelineModal (mismo flujo que «Cargar receta»)
  if (name.endsWith('.catrecipe') || name.endsWith('.catflip.json')) {
    loadRecipeFromFile(file);
    return;
  }
  // Solo los formatos con hojas tienen selector (CSV/TSV/Parquet no).
  // La lista la inyecta el backend desde formats.py (window.CATFLIP_FORMATS).
  if (window.CATFLIP_FORMATS.sheets.some(ext => name.endsWith(ext))) {
    showLoading();
    const fd = new FormData(); fd.append('file', file);
    currentSheetFile = file;
    const res = await fetch('/get_sheets', {method:'POST', body:fd});
    hideLoading();
    const data = await res.json();
    if (data.sheets && data.sheets.length > 1) {
      const sel = document.getElementById('sheet-select');
      sel.innerHTML = data.sheets.map((s,i) => '<option value="'+i+'">'+s+'</option>').join('');
      document.getElementById('sheet-selector').style.display = 'block';
      return;
    }
  }
  document.getElementById('sheet-selector').style.display = 'none';
  uploadFile(file, 0);
}

async function loadSheet() {
  uploadFile(currentSheetFile, document.getElementById('sheet-select').value);
}

// ── Éxito compartido de una carga de dataset ───────────────────────────
// Lo usan /upload (archivo único) y /batch_merge (consolidación
// multi-archivo): mismos refrescos de UI, suggestions y reset de pipeline.
// Los toasts son responsabilidad de cada caller.
function handleUploadSuccess(data, name) {
    // Dataset nuevo → las reglas de validación del anterior no aplican
    // (el backend ya las limpió).
    currentViolations = new Map();
    const svBadge0 = document.getElementById('valid-badge');
    if (svBadge0) { svBadge0.hidden = true; svBadge0.textContent = ''; }

    currentSearchQuery = '';
    const searchInput = document.getElementById('ribbon-search');
    if (searchInput) searchInput.value = '';
    const clearBtn = document.getElementById('search-clear');
    if (clearBtn) clearBtn.classList.remove('visible');

    renderTable(data.data);
    updateCode(data.code);
    showTypeSuggestions(data.type_suggestions || []);
    showPiiSuggestions(data.pii_suggestions || []);
    pipelineSteps = [];
    redoSteps = [];
    const btnRedo0 = document.getElementById('btn-redo');
    if (btnRedo0) btnRedo0.disabled = true;
    renderPipeline();

    // Top ribbon breadcrumb & Active Buffer badge (F2.1)
    const breadcrumb = document.getElementById('ribbon-breadcrumb');
    if (breadcrumb) {
      document.getElementById('ribbon-filename').textContent = name;
      breadcrumb.classList.add('visible');
    }
    const badgeActive = document.getElementById('badge-active');
    if (badgeActive) badgeActive.classList.add('visible');

    const badge = document.getElementById('filename-badge');
    if (badge) {
      document.getElementById('filename-text').textContent = name;
      badge.style.display = 'none';
    }
    document.getElementById('header-metrics').style.display = 'flex';
    document.getElementById('empty-state').style.display = 'none';
    enableOps();
    loadStats(); // refrescar diagnóstico en segundo plano
    loadCorrelations(); // heatmap de correlaciones al día
    loadBenchmark(); // barra de benchmark al día
    if (typeof updateGuideForDataset === 'function') updateGuideForDataset(name);
}

async function uploadFile(file, sheet) {
  showLoading();
  const fd = new FormData(); fd.append('file', file); fd.append('sheet', sheet);
  try {
    const res = await fetch('/upload', {method:'POST', body:fd});
    const data = await res.json();
    hideLoading();
    if (data.error) { toast(data.error, 'error'); return false; }
    handleUploadSuccess(data, file.name);
    toast(t('Archivo cargado: {rows} filas × {cols} columnas', { rows: data.data.shape[0], cols: data.data.shape[1] }));
    // Codificación no-utf8 detectada (latin-1/cp1252): solo entonces hay campo
    if (data.detected_encoding) {
      toast(t('Codificación detectada: {encoding}', { encoding: data.detected_encoding }), 'info');
    }
    return true;
  } catch(e) { hideLoading(); toast(t('Error al cargar el archivo'), 'error'); return false; }
}

// ── MULTI-FILE BATCH MERGE — consolidación de N archivos ────────────────
// El FormData ya viene montado por openBatchMerge/confirmBatchMerge con
// los N archivos, el modo (dynamic/template), el orden del resto, el
// bloque fijo y la plantilla opcional. Devuelve true si consolidó.
async function uploadBatchMerge(fd, displayName) {
  showLoading();
  try {
    const res = await fetch('/batch_merge', {method:'POST', body:fd});
    const data = await res.json();
    hideLoading();
    if (data.error) { toast(data.error, 'error'); return false; }
    handleUploadSuccess(data, displayName);
    if (data.merged) {
      const origen = data.merged.source_column
        ? t(' · columna «{col}»', { col: data.merged.source_column })
        : '';
      toast(t('Consolidados {files} archivos → {rows} filas × {cols} columnas{origen}', {
        files: data.merged.files.length, rows: data.merged.rows, cols: data.merged.columns, origen,
      }));
      if (data.merged.dropped && data.merged.dropped.length) {
        toast(t('Columnas fuera de la plantilla descartadas: {cols}', { cols: data.merged.dropped.join(', ') }), 'info');
      }
    }
    if (data.encodings && data.encodings.length) {
      toast(t('Codificación detectada: {encoding}', { encoding: data.encodings.join(', ') }), 'info');
    }
    return true;
  } catch(e) { hideLoading(); toast(t('Error al consolidar los archivos'), 'error'); return false; }
}

// ── AUTO-MAPEO DE TIPOS AL CARGAR (heurística de esquema completo) ─────
// El backend solo sugiere (campo `type_suggestions` de /upload); aquí se
// muestran en una barra con chips y la conversión se aplica como pasos
// `change_type` (uno por columna → receta visible y deshacible con undo).
let pendingTypeSuggestions = [];

// Mismos nombres que los badges de tipo del Data Grid (STR/INT/FLOAT/DATE/BOOL)
const TYPE_LABELS = { datetime: 'DATE', int: 'INT', float: 'FLOAT' };

function showTypeSuggestions(list) {
  pendingTypeSuggestions = Array.isArray(list) ? list : [];
  const bar = document.getElementById('type-suggest-bar');
  if (!bar) return;
  if (pendingTypeSuggestions.length === 0) { bar.hidden = true; return; }
  const chips = document.getElementById('type-suggest-chips');
  chips.innerHTML = pendingTypeSuggestions.map(s => {
    const target = TYPE_LABELS[s.suggested_dtype] || escapeHtml(s.suggested_dtype);
    return `<span class="type-chip" title="${escapeHtml(t('Ej.: {sample} — {pct}% de los valores se convierten a {target}', { sample: s.sample, pct: s.pct, target }))}">` +
      `${escapeHtml(s.column)} → ${target} <span class="type-chip-pct">${s.pct}%</span></span>`;
  }).join('');
  const applyBtn = document.getElementById('type-suggest-apply');
  if (applyBtn) {
    const n = pendingTypeSuggestions.length;
    applyBtn.textContent = n === 1 ? t('Aplicar') : t('Aplicar ({n})', { n });
  }
  bar.hidden = false;
}

async function applyTypeSuggestions() {
  const suggs = pendingTypeSuggestions.slice();
  if (suggs.length === 0) return;
  showLoading();
  let applied = 0;
  for (const s of suggs) {
    const params = { column: s.column, dtype: s.suggested_dtype };
    try {
      const res = await fetch('/operation', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ operation: 'change_type', params })
      });
      const data = await res.json();
      if (data.error) { toast(data.error, 'error'); break; }
      handleOpResponse('change_type', params, data, false);
      applied++;
    } catch(e) {
      toast(t('Error al aplicar el tipado sugerido'), 'error');
      break;
    }
  }
  hideLoading();
  if (applied > 0 && applied === suggs.length) {
    dismissTypeSuggestions();
    toast(applied === 1 ? t('1 columna ajustada a su tipo sugerido') : t('{n} columnas ajustadas a su tipo sugerido', { n: applied }));
  }
}

function dismissTypeSuggestions() {
  pendingTypeSuggestions = [];
  const bar = document.getElementById('type-suggest-bar');
  if (bar) bar.hidden = true;
}

// ── ESCANEO DE PII AL CARGAR (heurística sobre los presets de regex_mask) ──
// El backend solo sugiere (campo `pii_suggestions` de /upload). Enmascarar
// dispara `regex_mask` en modo mask — un paso de receta por columna, visible
// en el pipeline y deshacible con Deshacer, igual que Aplicar de tipos.
let pendingPiiSuggestions = [];

// Mismos `kind` que las claves de _MASK_PATTERNS del backend
const PII_LABELS = { email: 'EMAIL', phone: t('TELÉFONO'), id: t('ID/TARJETA') };

function showPiiSuggestions(list) {
  pendingPiiSuggestions = Array.isArray(list) ? list : [];
  const bar = document.getElementById('pii-suggest-bar');
  if (!bar) return;
  if (pendingPiiSuggestions.length === 0) { bar.hidden = true; return; }
  document.getElementById('pii-suggest-chips').innerHTML = pendingPiiSuggestions.map(s => {
    const kind = PII_LABELS[s.kind] || escapeHtml(s.kind);
    return `<span class="type-chip" title="${escapeHtml(t('Ej.: {sample} — {pct}% de los valores casan el patrón de {kind}', { sample: s.sample, pct: s.pct, kind }))}">` +
      `${escapeHtml(s.column)} → ${kind} <span class="type-chip-pct">${s.pct}%</span></span>`;
  }).join('');
  const applyBtn = document.getElementById('pii-suggest-apply');
  if (applyBtn) {
    const n = pendingPiiSuggestions.length;
    applyBtn.textContent = n === 1 ? t('Enmascarar') : t('Enmascarar ({n})', { n });
  }
  bar.hidden = false;
}

function dismissPiiSuggestions() {
  pendingPiiSuggestions = [];
  const bar = document.getElementById('pii-suggest-bar');
  if (bar) bar.hidden = true;
}

async function applyPiiSuggestions() {
  const suggs = pendingPiiSuggestions.slice();
  if (suggs.length === 0) return;
  showLoading();
  let applied = 0;
  for (const s of suggs) {
    const params = { column: s.column, pattern: s.kind, mode: 'mask' };
    try {
      const res = await fetch('/operation', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ operation: 'regex_mask', params })
      });
      const data = await res.json();
      if (data.error) { toast(data.error, 'error'); break; }
      handleOpResponse('regex_mask', params, data, false);
      applied++;
    } catch(e) {
      toast(t('Error al enmascarar el PII detectado'), 'error');
      break;
    }
  }
  hideLoading();
  if (applied > 0 && applied === suggs.length) {
    dismissPiiSuggestions();
    toast(applied === 1 ? t('1 columna enmascarada (deshazible con Deshacer)')
      : t('{n} columnas enmascaradas (deshacibles con Deshacer)', { n: applied }));
  } else if (applied > 0) {
    toast(t('Se enmascararon {applied} de {total} columnas', { applied, total: suggs.length }), 'info');
  }
}

// ── EXPORTAR RECETA COMO SCRIPT PYTHON (F3.4) ─────────────────────────
// Pide al backend el .py reproducible (POST /recipe_export) y lo descarga
// con el nombre del header Content-Disposition del servidor.
async function downloadRecipe() {
  showLoading();
  try {
    const res = await fetch('/recipe_export', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({})
    });
    if (!res.ok) {
      let msg = t('Error al exportar la receta');
      try { msg = (await res.json()).error || msg; } catch (e) { /* body no-JSON */ }
      hideLoading();
      toast(msg, 'error');
      return;
    }
    const blob = await res.blob();
    hideLoading();
    // Nombre sugerido por el backend (ascii y UTF-8-encodeURIComponent)
    let name = 'pipeline_catflip.py';
    const cd = res.headers.get('Content-Disposition') || '';
    const m = /filename\*=UTF-8''([^;]+)/i.exec(cd) || /filename="?([^";]+)"?/i.exec(cd);
    if (m) name = decodeURIComponent(m[1].trim());
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = name; a.click();
    URL.revokeObjectURL(url);
    toast(t('Receta exportada: {name}', { name }));
  } catch (e) {
    hideLoading();
    toast(t('Error al exportar la receta'), 'error');
  }
}
