// Smoke de navegador del Dashboard (Perspective local en WASM).
// Hace el camino real de un usuario con Playwright:
//   1. carga un CSV (4 filas, una duplicada) por el input de archivo;
//   2. abre la pestaña Dashboard desde la barra de pestañas;
//   3. espera a que Perspective pinte la vista (plugin activo + canvas WebGL
//      con tamaño) y el estado anuncie las 4 filas;
//   4. aplica «Elim. dupl.» desde su botón y el modal, y exige que el
//      dashboard se refresque a 3 filas sin perder la vista pintada;
//   5. falla si hubo errores de consola, errores de página, respuestas HTTP
//      >= 400 (404 incluidos) o peticiones fallidas.
//
// Uso: con la app corriendo (python app.py), `npm run test:dashboard`.
// Variables: DASHBOARD_BASE_URL (default http://127.0.0.1:5050).
import { chromium } from 'playwright';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const BASE_URL = process.env.DASHBOARD_BASE_URL || 'http://127.0.0.1:5050';
const CSV =
  'Fecha,Region,Unidades,Precio\n' +
  '2026-01-01,Norte,3,10.5\n' +
  '2026-01-02,Sur,2,9.0\n' +
  '2026-01-03,Norte,5,11.0\n' +
  '2026-01-01,Norte,3,10.5\n';

const problemas = [];
const fallo = (texto) => {
  problemas.push(texto);
  console.log(`✘ ${texto}`);
};

// Espera a que dentro del visor haya un plugin activo con un canvas WebGL
// pintado (ancho/alto reales) y la pestaña de Perspective conectada.
async function esperarPintado(page, timeout = 45000) {
  await page.waitForFunction(() => {
    const viewer = document.getElementById('dashboard-viewer');
    if (!viewer) return false;
    const plugin = viewer.querySelector('perspective-viewer-charts-y-bar.active');
    if (!plugin || !plugin.shadowRoot) return false;
    const canvas = plugin.shadowRoot.querySelector('canvas.webgl-canvas');
    if (!canvas || canvas.width <= 0 || canvas.height <= 0) return false;
    const r = canvas.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) return false;
    const tab = viewer.querySelector('perspective-viewer-tab');
    return !!(tab && tab.shadowRoot &&
      tab.shadowRoot.querySelector('.psp-tab-status.connected'));
  }, null, { timeout });
}

async function infoPintado(page) {
  return page.evaluate(async () => {
    const viewer = document.getElementById('dashboard-viewer');
    if (viewer?.flush) await viewer.flush().catch(() => {});
    const plugin = viewer?.querySelector('perspective-viewer-charts-y-bar.active');
    const canvas = plugin?.shadowRoot?.querySelector('canvas.webgl-canvas');
    const tab = viewer?.querySelector('perspective-viewer-tab');
    const r = canvas?.getBoundingClientRect();
    return {
      plugin: !!plugin,
      canvas: canvas ? [Math.round(r.width), Math.round(r.height)] : null,
      tabConnected: !!(tab?.shadowRoot?.querySelector('.psp-tab-status.connected')),
    };
  });
}

const filasDeEstado = (texto) => {
  const m = /^(\d+) filas? × (\d+) columnas/.exec((texto || '').trim());
  return m ? { filas: Number(m[1]), columnas: Number(m[2]) } : null;
};

const browser = await chromium.launch();
const dir = mkdtempSync(join(tmpdir(), 'catflip-dashboard-'));
let page;

try {
  page = await browser.newPage({ viewport: { width: 1440, height: 900 }, locale: 'es-ES' });
  const csvPath = join(dir, 'ventas.csv');
  writeFileSync(csvPath, CSV);

  // Errores de consola/página, HTTP >= 400 y peticiones fallidas: cualquiera
  // de ellos hace fallar el smoke.
  page.on('console', (m) => {
    if (m.type() === 'error') fallo(`consola: ${m.text()}`);
  });
  page.on('pageerror', (e) => fallo(`pageerror: ${e.message}`));
  page.on('response', (r) => {
    if (r.status() >= 400) fallo(`HTTP ${r.status()}: ${r.url()}`);
  });
  page.on('requestfailed', (r) => {
    fallo(`petición fallida: ${r.url()} (${r.failure()?.errorText || 'sin detalle'})`);
  });

  await page.goto(BASE_URL, { waitUntil: 'domcontentloaded' });

  // 1) Carga el CSV por el input real (mismo camino que un usuario).
  await page.setInputFiles('#file-input', csvPath);
  await page.waitForFunction(
    () => document.getElementById('header-metrics').style.display === 'flex',
    null,
    { timeout: 20000 },
  );
  console.log('→ CSV cargado');

  // 2) Abre la pestaña Dashboard con clic real.
  let peticionesDashboard = 0;
  page.on('request', (r) => {
    if (new URL(r.url()).pathname === '/dashboard/data') peticionesDashboard += 1;
  });
  await page.locator('.tab', { hasText: 'Dashboard' }).first().click();
  await page.waitForSelector('#tab-dashboard.active');

  // 3) Perspective pinta la vista y el estado anuncia 4 filas × 4 columnas.
  await page.waitForFunction(
    () => /^\d+ filas? × \d+ columnas/.test(
      (document.getElementById('dashboard-status')?.textContent || '').trim(),
    ),
    null,
    { timeout: 45000 },
  );
  await esperarPintado(page);
  const antes = filasDeEstado(await page.textContent('#dashboard-status'));
  const pintadoAntes = await infoPintado(page);
  if (!antes || antes.filas !== 4 || antes.columnas !== 4) {
    fallo(`estado inicial inesperado: ${JSON.stringify(antes)}`);
  }
  if (!pintadoAntes.plugin || !pintadoAntes.tabConnected ||
      !pintadoAntes.canvas || pintadoAntes.canvas[0] <= 0 || pintadoAntes.canvas[1] <= 0) {
    fallo(`la vista no quedó pintada: ${JSON.stringify(pintadoAntes)}`);
  }
  if (peticionesDashboard < 1) fallo('no se pidió /dashboard/data al abrir el Dashboard');
  console.log(`→ Dashboard pintado: ${JSON.stringify(antes)} ${JSON.stringify(pintadoAntes)}`);

  // 4) Aplica una operación real desde su botón y el modal: «Elim. dupl.».
  await page.locator('.op-btn', { hasText: 'Elim. dupl.' }).click();
  await page.waitForSelector('#modal-overlay.open');
  const checks = await page.locator('#dup-check input:checked').count();
  const columnas = await page.locator('#dup-check input').count();
  if (checks !== columnas || columnas !== 4) {
    fallo(`el modal de duplicados no marca las 4 columnas (${checks}/${columnas})`);
  }
  await page.locator('#modal-overlay.open .btn-primary', { hasText: 'Aplicar' }).click();
  try {
    await page.waitForFunction(
      () => /^3 filas × 4 columnas/.test(
        (document.getElementById('dashboard-status')?.textContent || '').trim(),
      ),
      null,
      { timeout: 30000 },
    );
  } catch (err) {
    const estado = await page.evaluate(async () => {
      let flags = {};
      try { flags = { loading: dashboardLoading, pending: dashboardPending, seq: dashboardTableSeq }; } catch (e) { flags = String(e); }
      let sizeNow = null, sizeAfter = null;
      try { sizeNow = await dashboardTable.size(); } catch (e) { sizeNow = String(e); }
      await new Promise(r => setTimeout(r, 2000));
      try { sizeAfter = await dashboardTable.size(); } catch (e) { sizeAfter = String(e); }
      return {
        status: document.getElementById('dashboard-status')?.textContent,
        loadingOverlay: document.getElementById('loading')?.className,
        modal: document.getElementById('modal-overlay')?.className,
        toasts: [...document.querySelectorAll('#toast-container .toast')].map(t => t.textContent),
        flags, sizeNow, sizeAfter,
      };
    });
    console.log('DIAGNOSTICO:', JSON.stringify(estado), 'peticionesDashboard=', peticionesDashboard);
    throw err;
  }
  await esperarPintado(page);
  const despues = filasDeEstado(await page.textContent('#dashboard-status'));
  const pintadoDespues = await infoPintado(page);
  if (!despues || despues.filas !== 3 || despues.columnas !== 4) {
    fallo(`estado tras la operación inesperado: ${JSON.stringify(despues)}`);
  }
  if (!pintadoDespues.plugin || !pintadoDespues.tabConnected ||
      !pintadoDespues.canvas || pintadoDespues.canvas[0] <= 0 || pintadoDespues.canvas[1] <= 0) {
    fallo(`la vista no siguió pintada tras la operación: ${JSON.stringify(pintadoDespues)}`);
  }
  if (peticionesDashboard < 2) {
    fallo(`el Dashboard no volvió a pedir /dashboard/data tras la operación (${peticionesDashboard})`);
  }
  console.log(`→ Operación aplicada y refrescada: ${JSON.stringify(despues)} ${JSON.stringify(pintadoDespues)}`);

  // Deja pasar un momento por si algún error llega tarde (p. ej. red).
  await page.waitForTimeout(500);
} catch (err) {
  fallo(`error inesperado: ${err && err.message ? err.message : err}`);
} finally {
  await browser.close();
  try { rmSync(dir, { recursive: true, force: true }); } catch (e) { /* temporal */ }
}

if (problemas.length) {
  console.log(`\nDashboard smoke: FALLO (${problemas.length} problema(s))`);
  process.exit(1);
}
console.log('\nDashboard smoke: OK (vista pintada, refresco tras operación, sin errores ni 404)');
