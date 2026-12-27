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

async function loadDashboard() {
  const empty = document.getElementById('dashboard-empty');
  const wrap = document.getElementById('dashboard-viewer-wrap');
  const viewer = document.getElementById('dashboard-viewer');
  if (!empty || !wrap || !viewer) return;
  if (!currentColumns.length) {
    empty.hidden = false;
    wrap.hidden = true;
    setDashboardStatus('Prototipo local con Perspective (WASM) — sin red');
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
      setDashboardStatus('Cargando dataframe en Perspective…');
      const [perspective, res] = await Promise.all([
        ensurePerspective(),
        fetch('/dashboard/data'),
      ]);
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.error || 'No se pudo leer el dataframe actual.');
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
      let rows = 0;
      try { rows = await dashboardTable.size(); } catch (e) { rows = currentRawData ? currentRawData.total_rows : 0; }
      setDashboardStatus(
        rows + (rows === 1 ? ' fila' : ' filas') + ' × ' + currentColumns.length +
        ' columnas · Perspective local (WASM) · sin red'
      );
    }
  } catch (err) {
    console.error('Dashboard Perspective:', err);
    setDashboardStatus('No se pudo cargar el dashboard: ' + (err && err.message ? err.message : String(err)));
    toast('No se pudo cargar el dashboard', 'error');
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
  if (!dashboardLoaded || !dashboardTable) { toast('Carga datos y abre el dashboard primero', 'info'); return; }
  const viewer = document.getElementById('dashboard-viewer');
  const cfg = defaultDashboardConfig();
  if (!viewer || !cfg) return;
  try {
    const tableName = await dashboardTable.get_name();
    await viewer.restore({ table: tableName, ...cfg });
    toast('Vista del dashboard restablecida', 'info');
  } catch (e) {
    toast('No se pudo restablecer la vista del dashboard', 'error');
  }
}
