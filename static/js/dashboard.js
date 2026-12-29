// Cat_flip — pestaña Dashboard (prototipo con Perspective local en WASM).
// Carga perezosa: los assets viven en static/vendor/@perspective-dev y solo
// se importan al abrir la pestaña. `GET /dashboard/data` entrega el dataframe
// vigente en Arrow IPC; `table.replace()` refresca la vista sin perder la
// configuración cuando el esquema no cambia. Todo corre en el navegador:
// ningún dato sale del equipo.

let dashboardLibPromise = null;
let dashboardWorker = null;
let dashboardTable = null;
let dashboardLoaded = false;
let dashboardSchemaKey = '';
let dashboardTableSeq = 0;
let dashboardLoading = false;
let dashboardPending = false;

function dashboardTabActive() {
  const tab = document.getElementById('tab-dashboard');
  return !!(tab && tab.classList.contains('active'));
}

function ensureDashboardTheme() {
  if (document.getElementById('perspective-theme-css')) return;
  const link = document.createElement('link');
  link.id = 'perspective-theme-css';
  link.rel = 'stylesheet';
  link.href = '/static/vendor/@perspective-dev/viewer/dist/css/themes.css';
  document.head.appendChild(link);
}

async function ensurePerspective() {
  if (dashboardLibPromise) return dashboardLibPromise;
  dashboardLibPromise = (async () => {
    ensureDashboardTheme();
    const base = '/static/vendor/@perspective-dev';
    const client = await import(base + '/client/dist/cdn/perspective.js');
    await import(base + '/viewer/dist/cdn/perspective-viewer.js');
    await import(base + '/viewer-datagrid/dist/cdn/perspective-viewer-datagrid.js');
    await import(base + '/viewer-charts/dist/cdn/perspective-viewer-charts.js');
    return client.default;
  })().catch(err => {
    dashboardLibPromise = null; // permite reintentar tras un fallo de red/disco
    throw err;
  });
  return dashboardLibPromise;
}

// Vista inicial según los dtypes que ya conoce el grid: barras agrupadas por
// la primera columna categórica (evitando fechas/ids) y suma de la primera
// numérica. Si no hay combinación, muestra la tabla.
function defaultDashboardConfig() {
  const data = currentRawData;
  if (!data || !Array.isArray(data.columns) || !data.columns.length) return null;
  const dtypes = data.dtypes || {};
  const numeric = data.columns.filter(c => dtypes[c] === 'INT' || dtypes[c] === 'FLOAT');
  const categorical = data.columns.filter(c => dtypes[c] === 'STR' || dtypes[c] === 'BOOL');
  if (numeric.length && categorical.length) {
    const cat = categorical.find(c => !/fecha|date|time|id$|^id/i.test(c)) || categorical[0];
    const metric = numeric.find(c => !/id$|^id/i.test(c)) || numeric[0];
    return {
      plugin: 'Y Bar',
      group_by: [cat],
      columns: [metric],
      aggregates: { [metric]: 'sum' },
    };
  }
  return { plugin: 'Datagrid', columns: data.columns.slice(0, 12) };
}

function setDashboardStatus(text) {
  const el = document.getElementById('dashboard-status');
  if (el) el.textContent = text;
}

// `table.size()` puede devolver 0 justo después de `replace()` mientras
// Perspective aplica el buffer nuevo (el tamaño real llega unos ms después).
// Espera a que coincida con el total conocido antes de fijar el estado; si
// nunca coincide devuelve el último valor leído, sin inventar filas.
async function waitDashboardSize(table, expected, tries = 40, waitMs = 50) {
  let rows = null;
  for (let i = 0; i < tries; i++) {
    try { rows = await table.size(); } catch (e) { rows = null; }
    if (expected == null || rows === expected) return rows;
    if (i < tries - 1) await new Promise(resolve => setTimeout(resolve, waitMs));
  }
  return rows;
}

// El visor de Perspective no da nombre accesible al botón de ajustes de su
// pestaña y su contador usa un gris con contraste insuficiente (WCAG AA).
// Se corrige desde fuera del vendor: nombre accesible por atributo y hoja
// adoptada en el shadow root de la pestaña con un gris legible en ambos temas.
const DASHBOARD_TAB_A11Y_CSS = '.total { color: light-dark(#5c6066, #c5c9d0) !important; }';
let dashboardA11yObserver = null;

function polishPerspectiveTab(tab) {
  const sr = tab.shadowRoot;
  if (!sr) return;
  if (!tab.dataset.a11yReady) {
    try {
      const sheet = new CSSStyleSheet();
      sheet.replaceSync(DASHBOARD_TAB_A11Y_CSS);
      sr.adoptedStyleSheets = [...sr.adoptedStyleSheets, sheet];
    } catch (e) { /* navegador sin hojas adoptadas: el gris queda como venía */ }
    tab.dataset.a11yReady = '1';
  }
  const label = () => {
    sr.querySelectorAll('.psp-tab-settings').forEach(btn => {
      if (!btn.hasAttribute('aria-label')) {
        btn.setAttribute('aria-label', t('Ajustes de la pestaña'));
        btn.setAttribute('title', t('Ajustes de la pestaña'));
      }
    });
  };
  label();
  if (!tab._a11yObserver) {
    tab._a11yObserver = new MutationObserver(label);
    tab._a11yObserver.observe(sr, { childList: true, subtree: true });
  }
}

function polishPerspectiveA11y() {
  const viewer = document.getElementById('dashboard-viewer');
  if (!viewer) return;
  viewer.querySelectorAll('perspective-viewer-tab').forEach(polishPerspectiveTab);
  if (!dashboardA11yObserver) {
    dashboardA11yObserver = new MutationObserver(() => {
      viewer.querySelectorAll('perspective-viewer-tab').forEach(polishPerspectiveTab);
    });
    dashboardA11yObserver.observe(viewer, { childList: true, subtree: true });
  }
}

async function loadDashboard() {
  const empty = document.getElementById('dashboard-empty');
  const wrap = document.getElementById('dashboard-viewer-wrap');
  const viewer = document.getElementById('dashboard-viewer');
  if (!empty || !wrap || !viewer) return;
  if (!currentColumns.length) {
    empty.hidden = false;
    wrap.hidden = true;
    setDashboardStatus(t('Prototipo local con Perspective (WASM) — sin red'));
    return;
  }
  empty.hidden = true;
  wrap.hidden = false;
  dashboardPending = true;
  if (dashboardLoading) return;
  dashboardLoading = true;
  try {
    while (dashboardPending) {
      dashboardPending = false;
      setDashboardStatus(t('Cargando dataframe en Perspective…'));
      const [perspective, res] = await Promise.all([
        ensurePerspective(),
        fetch('/dashboard/data'),
      ]);
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.error || t('No se pudo leer el dataframe actual.'));
      }
      const buffer = await res.arrayBuffer();
      const schemaKey = currentColumns.join('\u0000');
      if (!dashboardWorker) dashboardWorker = await perspective.worker();
      if (!dashboardLoaded) {
        await viewer.load(dashboardWorker);
        dashboardLoaded = true;
      }
      const newTableName = () => 'catflip_current_' + (++dashboardTableSeq);

      if (!dashboardTable) {
        const name = newTableName();
        dashboardTable = await dashboardWorker.table(buffer, { name });
        const cfg = defaultDashboardConfig();
        await viewer.restore({ table: name, ...(cfg || {}) });
        dashboardSchemaKey = schemaKey;
      } else if (schemaKey !== dashboardSchemaKey) {
        // Cambió el esquema (columnas añadidas/quitadas): tabla nueva; la
        // vista se apunta a la tabla nueva y la vieja se libera.
        const old = dashboardTable;
        const name = newTableName();
        dashboardTable = await dashboardWorker.table(buffer, { name });
        await viewer.restore({ table: name });
        dashboardSchemaKey = schemaKey;
        if (old) { try { await old.delete(); } catch (e) { /* ya liberada */ } }
      } else {
        try {
          await dashboardTable.replace(buffer);
        } catch (e) {
          // Replace rechazado por un cambio de tipos: recrear la tabla.
          const old = dashboardTable;
          const name = newTableName();
          dashboardTable = await dashboardWorker.table(buffer, { name });
          await viewer.restore({ table: name });
          if (old) { try { await old.delete(); } catch (_) { /* ya liberada */ } }
        }
      }
      const expectedRows = currentRawData && Number.isFinite(currentRawData.total_rows)
        ? currentRawData.total_rows : null;
      let rows = await waitDashboardSize(dashboardTable, expectedRows);
      if (rows == null) rows = expectedRows == null ? 0 : expectedRows;
      setDashboardStatus(
        (rows === 1 ? t('{n} fila', { n: rows }) : t('{n} filas', { n: rows })) +
        t(' × {cols} columnas · Perspective local (WASM) · sin red', { cols: currentColumns.length })
      );
      polishPerspectiveA11y();
    }
  } catch (err) {
    console.error('Dashboard Perspective:', err);
    setDashboardStatus(t('No se pudo cargar el dashboard: {msg}', { msg: err && err.message ? err.message : String(err) }));
    toast(t('No se pudo cargar el dashboard'), 'error');
  } finally {
    dashboardLoading = false;
    if (dashboardPending) loadDashboard();
  }
}

// Se llama desde loadStats() tras cargar datos, aplicar una operación,
// deshacer/rehacer o aplicar una receta.
function refreshDashboardIfActive() {
  if (dashboardTabActive()) loadDashboard();
}

async function resetDashboardView() {
  if (!dashboardLoaded || !dashboardTable) { toast(t('Carga datos y abre el dashboard primero'), 'info'); return; }
  const viewer = document.getElementById('dashboard-viewer');
  const cfg = defaultDashboardConfig();
  if (!viewer || !cfg) return;
  try {
    const tableName = await dashboardTable.get_name();
    await viewer.restore({ table: tableName, ...cfg });
    polishPerspectiveA11y();
    toast(t('Vista del dashboard restablecida'), 'info');
  } catch (e) {
    toast(t('No se pudo restablecer la vista del dashboard'), 'error');
  }
}
