// Gate de accesibilidad (F3.4 + dark mode automático + temas + nuevo
// front Tech Labs): abre Cat_flip con Playwright y ejecuta axe (WCAG 2.0
// A/AA) en 26 corridas — la página base en modo Automático con el sistema
// en oscuro (prefers-color-scheme, perfil sin localStorage); tema claro y
// oscuro explícitos sobre 10 superficies (página base, modal «Receta desde
// CSV», modal Multi-File Batch Merge, modal de conectores demo, modal de
// origen real, modal de validación de esquema, modal de biblioteca de
// recetas, la pestaña Diagnóstico con el heatmap, el panel de selector de
// tema abierto — con el catálogo de énfasis incluido — y la pestaña
// Dashboard con Perspective local y el CSV cargado); y
// las 4 paletas extra (Aurora, Solar, Aurora oscuro, Solar oscuro), libres
// para todos, comprobando en cada una su paleta real aplicada.
// Además verifica que el cambio en vivo del sistema re-aplica el tema
// (listener del matchMedia en modo 'auto') y escribe violations.json.
// Sale con código 1 si hay fallos o violaciones, así la CI falla sin
// parsear la consola.
//
// Uso: con el servidor corriendo (python app.py), `npm run test:axe`.
// Variables: AXE_BASE_URL (default http://127.0.0.1:5050), AXE_OUT.
import { chromium } from 'playwright';
import { createRequire } from 'node:module';
import { writeFileSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const require = createRequire(import.meta.url);
const AXE_PATH = require.resolve('axe-core/axe.min.js');
const BASE_URL = process.env.AXE_BASE_URL || 'http://127.0.0.1:5050';
const OUT = process.env.AXE_OUT || 'violations.json';

// CSV de prueba con los males que la heurística detecta: espacios
// sobrantes, una celda vacía y una fila duplicada
const CSV = 'Nombre,Edad,Ciudad\n Ana ,30,Madrid\nLuis,25,\nAna ,30,Madrid\nCarla,35,Sevilla\n';

const results = [];
let failures = 0;

// axe debe medir el estado en REPOSO, no a mitad de vuelo: el cambio de
// tema (transition de color/fondo), el enable de los botones al cargar el
// CSV y el fade-in de los toasts duran 150–220 ms, y muestreados en medio
// dan colores interpolados que no existen en la UI real (falsos positivos
// de contraste). Espera a que termine toda animación/transición FINITA
// (las infinitas, como el punto pulsante del badge, se ignoran) con tope
// de 2 s, y así la verificación sigue siendo sobre los valores calculados
// finales de cada superficie.
async function settleAnimations(page) {
  await page.evaluate(async () => {
    const anims = (typeof document.getAnimations === 'function' ? document.getAnimations() : [])
      .filter(a => {
        const t = a.effect && a.effect.getComputedTiming();
        return t && t.iterations !== Infinity;
      })
      .slice(0, 60);
    await Promise.race([
      Promise.all(anims.map(a => a.finished.catch(() => {}))),
      new Promise(resolve => setTimeout(resolve, 2000)),
    ]);
  }).catch(() => {});
  await page.waitForTimeout(120);
}

async function runAxe(page, label) {
  await settleAnimations(page);
  await page.addScriptTag({ path: AXE_PATH });
  const violations = await page.evaluate(async () => {
    const r = await window.axe.run(document, {
      runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa'] },
    });
    return r.violations.map(v => ({
      id: v.id,
      impact: v.impact,
      help: v.help,
      nodes: v.nodes.map(n => n.target),
    }));
  });
  results.push({ label, violations });
  if (violations.length) failures += violations.length;
  console.log(`${label}: ${violations.length === 0 ? 'OK (0 violaciones)' : violations.length + ' violación(es)'}`);
  for (const v of violations) console.log(`  ✘ ${v.id} (${v.impact}) — ${v.help}`);
}

const browser = await chromium.launch();

try {
  // Fase 1 i18n: los selectores por texto español siguen valiendo con locale es-ES.
  const page = await browser.newPage({ locale: 'es-ES' });

  const dir = mkdtempSync(join(tmpdir(), 'catflip-axe-'));
  const csvPath = join(dir, 'demo.csv');
  writeFileSync(csvPath, CSV);

  // Modo Automático con el SO en oscuro: contexto Playwright fresco (sin
  // localStorage) → themeMode='auto' debe resolver data-theme=dark al cargar
  await page.emulateMedia({ colorScheme: 'dark' });
  await page.goto(BASE_URL);
  const autoDark = await page.evaluate(() =>
    document.documentElement.getAttribute('data-theme-mode') === 'auto' &&
    document.documentElement.getAttribute('data-theme') === 'dark');
  if (!autoDark) {
    console.log('auto-oscuro: FALLO — prefers-color-scheme oscuro no aplicó data-theme=dark');
    results.push({ label: 'página (automático · sistema oscuro)', violations: [], error: 'auto-dark no aplicado' });
    failures += 1;
  }

  // Sube el CSV por el input real del app (mismo camino que un usuario)
  await page.setInputFiles('#file-input', csvPath);
  await page.waitForFunction(
    () => document.getElementById('header-metrics').style.display === 'flex',
    null,
    { timeout: 20000 },
  );

  // Un paso manual para que el panel de recetas tenga contenido real
  await page.evaluate(async () => {
    const res = await fetch('/operation', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ operation: 'change_case', params: { column: 'Nombre', case: 'upper' } }),
    });
    const data = await res.json();
    if (!data.error) handleOpResponse('change_case', { column: 'Nombre', case: 'upper' }, data, false);
  });

  // «Filtrar por este valor» del menú de columna: marca la celda «Madrid» de
  // Ciudad y filtra por ella sin escribir en el buscador. Con el CSV de arriba
  // quedan 2 filas (las dos con Madrid).
  const filtroCelda = await page.evaluate(() => {
    const td = [...document.querySelectorAll('#grid-tbody td[data-col="Ciudad"]')]
      .find(x => x.textContent.trim() === 'Madrid');
    if (!td) return { error: 'sin celda Madrid' };
    td.click();
    const btn = document.querySelector('.th-menu-btn[data-col="Ciudad"]');
    openColMenu({ stopPropagation() {}, currentTarget: btn }, 'Ciudad');
    const item = [...document.querySelectorAll('#col-menu-dropdown .col-menu-item')]
      .find(x => x.textContent.includes('Filtrar por este valor'));
    if (!item) return { error: 'sin acción en el menú' };
    const habilitada = !item.classList.contains('disabled');
    item.click();
    return { habilitada, buscador: document.getElementById('ribbon-search').value };
  });
  await page.waitForTimeout(250);  // debounce del buscador (120 ms)
  const filasFiltradas = await page.evaluate(
    () => document.querySelectorAll('#grid-tbody tr:not(.vs-spacer)').length,
  );
  if (!filtroCelda.habilitada || filtroCelda.buscador !== 'Madrid' || filasFiltradas !== 2) {
    const detalle = JSON.stringify({ ...filtroCelda, filasFiltradas });
    console.log(`filtrar por valor: FALLO — ${detalle}`);
    results.push({ label: 'filtrar-por-valor', violations: [], error: detalle });
    failures += 1;
  }
  await page.evaluate(() => clearSearch());

  // Superficie extra: la página ya con datos en Automático + sistema oscuro
  if (autoDark) await runAxe(page, 'página (automático · sistema oscuro)');

  // El cambio del sistema en vivo debe re-aplicar el tema (modo 'auto'):
  // al emular claro, el listener del matchMedia quita data-theme=dark.
  await page.emulateMedia({ colorScheme: 'light' });
  const liveFlip = await page.waitForFunction(
    () => document.documentElement.getAttribute('data-theme-mode') === 'auto' &&
          !document.documentElement.hasAttribute('data-theme'),
    null, { timeout: 3000 },
  ).then(() => true).catch(() => false);
  if (!liveFlip) {
    console.log('cambio en vivo: FALLO — prefers-color-scheme claro no re-aplicó el tema');
    results.push({ label: 'cambio-en-vivo-scheme', violations: [], error: 'listener no re-aplicó' });
    failures += 1;
  }

  for (const theme of ['light', 'dark']) {
    // Mismo mecanismo que el usuario (setThemeMode → applyTheme): un
    // setAttribute('data-theme') directo cambiaría el CSS pero dejaría los
    // tokens DERIVADOS por JS (--accent-text, calculado contra la superficie
    // del tema anterior) desincronizados → mediría un estado que la app nunca
    // produce y daría falsos positivos de contraste (toast info, badges).
    await page.evaluate(t => { themeMode = t; applyTheme(); }, theme);
    // El visor de Perspective resuelve su paleta con `light-dark()` según
    // `prefers-color-scheme`; se emula el mismo tema para que la corrida
    // de Dashboard mida la paleta que corresponde a claro/oscuro.
    await page.emulateMedia({ colorScheme: theme });
    await runAxe(page, `página (${theme})`);

    // Modal «Receta desde CSV» abierto (nueva superficie de F3.4)
    await page.evaluate(async () => {
      const f = new File(['Nombre,Edad,Ciudad\n Ana ,30,Madrid\nLuis,25,\n'], 'sucio.csv', { type: 'text/csv' });
      await openCsvRecipe({ files: [f], value: '' });
    });
    await page.waitForSelector('#csvrecipe-overlay.open');
    await runAxe(page, `modal receta-desde-CSV (${theme})`);
    await page.evaluate(() => closeCsvRecipe());

    // Modal de biblioteca local de recetas (guardadas, recientes y plantillas)
    await page.evaluate(async () => { await openRecipeLibrary(); });
    await page.waitForSelector('#recipes-overlay.open');
    await page.waitForFunction(
      () => document.querySelectorAll('#rl-templates .rl-card').length > 0,
      null, { timeout: 10000 },
    );
    await runAxe(page, `modal biblioteca-recetas (${theme})`);
    await page.evaluate(() => closeRecipeLibrary());

    // Modal Multi-File Batch Merge (nueva superficie): consolidación de 2
    // archivos con esquemas distintos → chips, matriz de encabezados y
    // bloque fijo pintados, para que axe mide el contenido real y no un
    // modal vacío.
    await page.evaluate(async () => {
      const a = new File(['Fecha,Unidades\n2026-01-01,5\n'], 'enero.csv', { type: 'text/csv' });
      const b = new File(['Fecha,Unidades,Region\n2026-02-01,7,Norte\n'], 'febrero.csv', { type: 'text/csv' });
      openBatchMerge([a, b]);
    });
    await page.waitForSelector('#batchmerge-overlay.open');
    await page.waitForSelector('#bm-preview .bm-matrix', { timeout: 10000 });
    await runAxe(page, `modal fusionar-archivos (${theme})`);

    // El resumen concuerda en número: aquí hay 2 columnas comunes (Fecha y
    // Unidades). El plural de «común» no lleva tilde y el texto se colaba
    // porque nadie lo miraba; con esto una regresión rompe la CI.
    const resumen = await page.evaluate(
      () => document.querySelector('#bm-preview .bm-stats').innerText,
    );
    if (!resumen.includes('2 columnas comunes de 3 en total')) {
      console.log(`resumen fusionar: FALLO — "${resumen}"`);
      results.push({ label: 'resumen-fusionar-plural', violations: [], error: resumen });
      failures += 1;
    }
    await page.evaluate(() => closeBatchMerge());

    // Modal de conectores demo (conectores mock: BigQuery/Snowflake/Webhook)
    await page.evaluate(() => openConnector('webhook'));
    await page.waitForSelector('#connector-overlay.open');
    await runAxe(page, `modal conector-webhook (${theme})`);
    await page.evaluate(() => closeConnector());

    // Modal de origen real (conector de entrada de solo lectura)
    await page.evaluate(() => openConnector('s3_import'));
    await page.waitForSelector('#connector-overlay.open');
    await runAxe(page, `modal origen-s3 (${theme})`);
    await page.evaluate(() => closeConnector());

    // Modal de validación de esquema (reglas no-nulo/único/regex/rango):
    // se añade y aplica una regla real para que el resumen tenga contenido.
    // En la 2ª pasada (tema oscuro) la regla ya existe → addSchemaRule la
    // descarta como duplicada y apply reenvía la misma lista: superficie idéntica.
    await page.evaluate(async () => {
      await openSchemaRules();
      document.getElementById('sv-col').value = 'Ciudad';
      document.getElementById('sv-rule').value = 'not_null';
      addSchemaRule();
      await applySchemaRules();
    });
    await page.waitForSelector('#schemaval-overlay.open');
    await runAxe(page, `modal validación-esquema (${theme})`);
    await page.evaluate(() => closeSchemaRules());

    // Pestaña Diagnóstico con el heatmap de correlaciones (5ª superficie):
    // calculated_column crea la 2ª numérica (sobrescribe → idempotente en
    // la 2ª pasada) y switchTab + loadCorrelations pinta la matriz.
    await page.evaluate(async () => {
      const params = { name: 'Edad_x2', expression: 'Edad * 2' };
      const res = await fetch('/operation', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ operation: 'calculated_column', params }),
      });
      const data = await res.json();
      if (!data.error) handleOpResponse('calculated_column', params, data, false);
      switchTab('stats');
      await loadCorrelations();
    });
    await page.waitForSelector('#corr-grid table');
    await runAxe(page, `diagnóstico-correlaciones (${theme})`);
    await page.evaluate(() => switchTab('data'));

    // Pestaña Dashboard con el CSV cargado (prototipo Perspective local):
    // carga perezosa de los assets WASM, espera a que el visor pinte las
    // filas y mide la superficie real (panel + visor).
    await page.evaluate(() => switchTab('dashboard'));
    await page.waitForFunction(
      () => (document.getElementById('dashboard-status')?.textContent || '').includes('filas ×'),
      null, { timeout: 45000 },
    );
    await runAxe(page, `dashboard (${theme})`);
    await page.evaluate(() => switchTab('data'));

    // Selector de tema abierto (6ª superficie): el panel con vista previa,
    // los grupos Claro/Oscuro/Sistema Y el catálogo de énfasis (6 presets +
    // personalizado), abierto por el mismo mecanismo que el usuario
    // (aria-expanded, foco roving y swatches en su estado real).
    await page.evaluate(() => openThemeMenu());
    await page.waitForSelector('#theme-menu:not([hidden])');
    const menuItems = await page.evaluate(() => ({
      themes: document.querySelectorAll('#theme-menu [data-theme-id]').length,
      groups: document.querySelectorAll('#theme-menu [role="group"]').length,
      checked: document.querySelectorAll('#theme-menu [data-theme-id][aria-checked="true"]').length,
      accents: document.querySelectorAll('#theme-menu .accent-swatch').length,
      accentChecked: document.querySelectorAll('#theme-menu .accent-swatch[aria-checked="true"]').length,
      items: [...document.querySelectorAll('#theme-menu .theme-menu-group')].map(g => ({
        title: (g.querySelector('.theme-menu-title') || {}).textContent || '',
        ids: [...g.querySelectorAll('[data-theme-id]')].map(b => b.dataset.themeId),
      })),
    }));
    // El panel debe listar los 3 del núcleo + las 4 paletas extra, con las
    // variantes oscuras dentro del grupo Oscuro (no en Claro).
    const grupo = title => (menuItems.items.find(g => g.title === title) || {}).ids || [];
    const menuOk = menuItems.themes === 7 && menuItems.groups === 4 &&
      menuItems.checked === 1 && menuItems.accents >= 6 && menuItems.accentChecked === 1 &&
      JSON.stringify(grupo('Claro')) === JSON.stringify(['light', 'aurora', 'solar']) &&
      JSON.stringify(grupo('Oscuro')) === JSON.stringify(['dark', 'aurora-dark', 'solar-dark']) &&
      JSON.stringify(grupo('Sistema')) === JSON.stringify(['auto']);
    if (!menuOk) {
      console.log(`selector de tema: FALLO — panel mal construido (${JSON.stringify(menuItems)})`);
      results.push({ label: `selector-tema-abierto-${theme}`, violations: [], error: `panel de tema o catálogo de énfasis inválido: ${JSON.stringify(menuItems.items)}` });
      failures += 1;
    } else {
      await runAxe(page, `selector-tema-abierto (${theme})`);
    }
    await page.evaluate(() => closeThemeMenu(false));
  }

  // Nodos del Linaje clicables: cada nodo de operación salta a su tarjeta
  // de receta (la enfoca y la resalta); el nodo fuente no es interactivo.
  await page.evaluate(async () => { switchTab('lineage'); await loadLineage(); });
  await page.waitForSelector('.lin-node-link');
  const linNodes = await page.evaluate(() => ({
    total: document.querySelectorAll('.lin-node').length,
    links: document.querySelectorAll('.lin-node-link').length,
    sourceTab: document.querySelector('.lin-node-source')?.getAttribute('tabindex'),
    roles: [...document.querySelectorAll('.lin-node-link')].map(g => g.getAttribute('role')),
    labels: [...document.querySelectorAll('.lin-node-link')].map(g => g.getAttribute('aria-label')),
  }));
  const linOkBase = linNodes.links >= 2 && linNodes.links === linNodes.total - 1 &&
    linNodes.sourceTab === null && linNodes.roles.every(r => r === 'button') &&
    linNodes.labels.every(l => l && l.startsWith('Ir al paso '));
  const linClick = await page.evaluate(() => {
    const nodes = [...document.querySelectorAll('.lin-node-link')];
    nodes[0].dispatchEvent(new MouseEvent('click', { bubbles: true }));
    const cards = [...document.querySelectorAll('#pipeline-list .pipeline-step')];
    const first = {
      target: cards[0]?.classList.contains('step-target') || false,
      focused: document.activeElement === cards[0],
      step: cards[0]?.querySelector('.step-num')?.textContent,
    };
    nodes[nodes.length - 1].dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
    const second = {
      target: cards[cards.length - 1]?.classList.contains('step-target') || false,
      focused: document.activeElement === cards[cards.length - 1],
      oldCleared: !cards[0]?.classList.contains('step-target'),
      step: cards[cards.length - 1]?.querySelector('.step-num')?.textContent,
    };
    return { first, second, cards: cards.length };
  });
  if (!linOkBase || !linClick.first.target || !linClick.first.focused ||
      !linClick.second.target || !linClick.second.focused || !linClick.second.oldCleared ||
      linClick.cards < 2) {
    console.log(`linaje clicable: FALLO — ${JSON.stringify({ linNodes, linClick })}`);
    results.push({ label: 'linaje-clicable', violations: [], error: JSON.stringify({ linNodes, linClick }) });
    failures += 1;
  } else {
    await runAxe(page, 'pestaña linaje (nodos clicables)');
  }
  await page.evaluate(() => switchTab('data'));

  // ── Superficies de tema extra: Aurora y Solar ───────────────────────
  // Usa el mismo mecanismo que el usuario (themeMode + applyTheme + link
  // /themes/<id>.css). Si /themes no lista los temas, FALLO.
  const temas = await page.evaluate(() =>
    fetch('/themes').then(r => r.json()).catch(() => null));
  if (!(temas && Array.isArray(temas.themes) && temas.themes.length)) {
    console.log('temas Aurora/Solar: FALLO — /themes no lista temas');
    results.push({ label: 'temas-extra', violations: [], error: '/themes sin temas' });
    failures += 1;
  } else {
    const EXPECTED_BASE = {
      aurora: '#f6f4fc', solar: '#fdf9f2',
      'aurora-dark': '#121019', 'solar-dark': '#16130d',
    };
    for (const t of temas.themes) {
      await page.evaluate(async (id) => {
        themeMode = id;
        applyTheme();
        await new Promise(resolve => {
          const link = document.getElementById('extra-theme-css');
          if (!link) return resolve();
          if (link.sheet) return resolve();
          link.addEventListener('load', resolve, { once: true });
          link.addEventListener('error', resolve, { once: true });
          setTimeout(resolve, 3000);
        });
      }, t.id);
      // Espera a que la paleta real esté aplicada (no basta con que exista
      // el <link>: un 403 deja sheet con 0 reglas y la paleta base intacta).
      await page.waitForFunction(
        exp => getComputedStyle(document.documentElement).getPropertyValue('--base').trim() === exp,
        EXPECTED_BASE[t.id], { timeout: 3000 },
      ).catch(() => {});
      const applied = await page.evaluate(id => {
        const link = document.getElementById('extra-theme-css');
        const rules = link && link.sheet ? link.sheet.cssRules.length : 0;
        return {
          mode: document.documentElement.getAttribute('data-theme-mode') === id,
          theme: document.documentElement.getAttribute('data-theme') === id,
          rules,
          base: getComputedStyle(document.documentElement).getPropertyValue('--base').trim(),
        };
      }, t.id);
      if (!applied.mode || !applied.theme || applied.rules === 0 ||
          applied.base !== EXPECTED_BASE[t.id]) {
        console.log(`tema ${t.name}: FALLO — no aplicó (${JSON.stringify(applied)})`);
        results.push({ label: `tema-${t.id}`, violations: [], error: `tema no aplicado: ${JSON.stringify(applied)}` });
        failures += 1;
      } else {
        await runAxe(page, `tema ${t.name}`);
      }
    }
    // Deja el DOM como lo dejó el bucle de claro/oscuro
    await page.evaluate(() => { themeMode = 'light'; applyTheme(); });
  }
} catch (err) {
  console.error('Error inesperado del gate de axe:', err);
  results.push({ label: 'error-del-gate', violations: [], error: String(err && err.message || err) });
  failures += 1;
} finally {
  await browser.close();
}

writeFileSync(OUT, JSON.stringify({ base_url: BASE_URL, results }, null, 2));
console.log(`\nResultados escritos en ${OUT}`);
process.exit(failures ? 1 : 0);
