// Cat_flip — modalDefs, apertura/preselección, aplicación de operaciones
// ── MODAL ───────────────────────────────────────────────────────────────
function colOptions(multi) {
  if (multi) return currentColumns.map(c => '<label><input type="checkbox" value="'+c+'" checked> '+c+'</label>').join('');
  return currentColumns.map(c => '<option value="'+c+'">'+c+'</option>').join('');
}

function toggleAllChecks(containerId, checked) {
  document.querySelectorAll('#' + containerId + ' input[type=checkbox]').forEach(cb => cb.checked = checked);
}

function selectAllHtml(containerId) {
  return '<label style="display:flex;align-items:center;gap:0.4rem;margin-bottom:0.35rem;font-size:0.78rem;font-weight:600;cursor:pointer">'
       + '<input type="checkbox" checked onchange="toggleAllChecks(\''+containerId+'\',this.checked)"> ' + t('Seleccionar todo') + '</label>';
}

// ── Regex Mask (op #21) — visibilidad condicional del modal ───────────
// Los selectores cambian qué campos aplican: 'custom' muestra la regex
// libre; 'extract' cambia el relleno por el nombre de la columna nueva.
function toggleRegexMaskPattern() {
  const wrap = document.getElementById('rm-custom-wrap');
  if (wrap) wrap.style.display = document.getElementById('rm-pattern').value === 'custom' ? 'block' : 'none';
}

function toggleRegexMaskMode() {
  const isExtract = document.getElementById('rm-mode').value === 'extract';
  const fillWrap = document.getElementById('rm-fill-wrap');
  const newWrap = document.getElementById('rm-newcol-wrap');
  if (fillWrap) fillWrap.style.display = isExtract ? 'none' : 'block';
  if (newWrap) newWrap.style.display = isExtract ? 'block' : 'none';
}

// ── Reorder columns (op #25) — visibilidad condicional del modal ──────
// 'move' oculta el bloque de checkboxes y viceversa; el destino relativo
// (before/after) muestra la columna de referencia.
function toggleReorderMode() {
  const isMove = document.getElementById('rc-mode').value === 'move';
  document.getElementById('rc-block-wrap').style.display = isMove ? 'none' : 'block';
  document.getElementById('rc-move-wrap').style.display = isMove ? 'block' : 'none';
}

function toggleReorderDest() {
  const dest = document.getElementById('rc-dest').value;
  const wrap = document.getElementById('rc-ref-wrap');
  if (wrap) wrap.style.display = (dest === 'before' || dest === 'after') ? 'block' : 'none';
}

const modalDefs = {
  unpivot: {
    title: icon('move-vertical') + t(' Unpivot (Anular dinamización)'),
    body: () => '<label>' + t('Columnas ID (se mantienen fijas):') + '</label>'+selectAllHtml('id-cols-check')+'<div class="col-check" id="id-cols-check">'+colOptions(true)+'</div><label>' + t('Nombre columna variable:') + '</label><input type="text" id="var-name" aria-label="' + t('Nombre de la columna variable') + '" value="' + t('Variable') + '"><label>' + t('Nombre columna valor:') + '</label><input type="text" id="val-name" aria-label="' + t('Nombre de la columna valor') + '" value="' + t('Valor') + '">',
    params: () => ({ id_cols: [...document.querySelectorAll('#id-cols-check input:checked')].map(i=>i.value), var_name: document.getElementById('var-name').value, value_name: document.getElementById('val-name').value })
  },
  pivot: {
    title: icon('move-horizontal') + ' ' + t('Pivot (Dinamizar)'),
    body: () => '<label>' + t('Columna índice (filas):') + '</label><select id="pivot-index" aria-label="' + t('Columna índice (filas) para pivotar') + '">'+colOptions()+'</select><label>' + t('Columna a pivotar (encabezados):') + '</label><select id="pivot-cols" aria-label="' + t('Columna a pivotar (nuevos encabezados)') + '">'+colOptions()+'</select><label>' + t('Columna de valores:') + '</label><select id="pivot-vals" aria-label="' + t('Columna de valores para pivotar') + '">'+colOptions()+'</select>',
    params: () => ({ index: document.getElementById('pivot-index').value, columns: document.getElementById('pivot-cols').value, values: document.getElementById('pivot-vals').value })
  },
  split_column: {
    title: icon('scissors') + t(' Separar columna'),
    body: () => '<label>' + t('Columna a separar:') + '</label><select id="split-col" aria-label="' + t('Columna a separar en partes') + '">'+colOptions()+'</select><label>' + t('Delimitador:') + '</label><input type="text" id="split-delim" aria-label="' + t('Delimitador para separar la columna') + '" value=","><label>' + t('Prefijo para nuevas columnas:') + '</label><input type="text" id="split-prefix" aria-label="' + t('Prefijo para las nuevas columnas') + '" value="' + t('Parte') + '"><p style="font-size:0.75rem;color:var(--text2);margin-top:-0.3rem;margin-bottom:0.5rem">' + t('Se crearán columnas') + ' <em>' + t('Prefijo_1') + '</em>, <em>' + t('Prefijo_2') + '</em>' + t(', etc., según los fragmentos resultantes.') + '</p><label>' + t('¿Cuántas veces separar?') + '</label><select id="split-mode" aria-label="' + t('Frecuencia de separación') + '" onchange="document.getElementById(\'split-n-wrap\').style.display=this.value===\'n\'?\'block\':\'none\'"><option value="all">' + t('Siempre (todas las ocurrencias)') + '</option><option value="n">' + t('N veces') + '</option></select><div id="split-n-wrap" style="display:none;margin-top:0.4rem"><input type="number" id="split-n" aria-label="' + t('Número de veces a separar') + '" value="1" min="1"></div>',
    params: () => { const mode = document.getElementById('split-mode').value; return { column: document.getElementById('split-col').value, delimiter: document.getElementById('split-delim').value, col_prefix: document.getElementById('split-prefix').value || document.getElementById('split-col').value, max_split: mode === 'n' ? parseInt(document.getElementById('split-n').value) || 1 : 0 }; }
  },
  filter: {
    title: icon('filter') + t(' Filtrar filas'),
    body: () => '<label>' + t('Columna:') + '</label><select id="filter-col" aria-label="' + t('Columna a filtrar') + '">'+colOptions()+'</select><label>' + t('Condición:') + '</label><select id="filter-op" aria-label="' + t('Condición del filtro') + '"><option value="==">' + t('== igual a') + '</option><option value="!=">' + t('!= distinto de') + '</option><option value="contiene">' + t('contiene') + '</option><option value="no contiene">' + t('no contiene') + '</option><option value=">">' + t('&gt; mayor que') + '</option><option value="<">' + t('&lt; menor que') + '</option></select><label>' + t('Valor:') + '</label><input type="text" id="filter-val" aria-label="' + t('Valor del filtro') + '" placeholder="' + t('Escribe el valor...') + '">',
    params: () => ({ column: document.getElementById('filter-col').value, operator: document.getElementById('filter-op').value, value: document.getElementById('filter-val').value })
  },
  drop_nulls: {
    title: icon('sparkles') + t(' Eliminar filas con nulos'),
    body: () => '<label>' + t('Columnas (vacío = todas):') + '</label>'+selectAllHtml('nulls-check')+'<div class="col-check" id="nulls-check">'+colOptions(true)+'</div><label>' + t('Eliminar fila si:') + '</label><select id="nulls-how" aria-label="' + t('Condición de eliminación de nulos') + '"><option value="any">' + t('ANY — alguna columna es nula') + '</option><option value="all">' + t('ALL — todas las columnas son nulas') + '</option></select>',
    params: () => { const c=[...document.querySelectorAll('#nulls-check input:checked')].map(i=>i.value); return { columns: c.length===currentColumns.length?null:c, how: document.getElementById('nulls-how').value }; }
  },
  drop_duplicates: {
    title: icon('trash-2') + t(' Eliminar duplicados'),
    body: () => '<label>' + t('Basado en columnas:') + '</label>'+selectAllHtml('dup-check')+'<div class="col-check" id="dup-check">'+colOptions(true)+'</div>',
    params: () => { const c=[...document.querySelectorAll('#dup-check input:checked')].map(i=>i.value); return { columns: c.length===currentColumns.length?null:c }; }
  },
  rename_column: {
    title: icon('pencil') + t(' Renombrar columna'),
    body: () => '<label>' + t('Columna a renombrar:') + '</label><select id="rename-old" aria-label="' + t('Columna a renombrar') + '">'+colOptions()+'</select><label>' + t('Nuevo nombre:') + '</label><input type="text" id="rename-new" aria-label="' + t('Nuevo nombre de la columna') + '" placeholder="' + t('Nuevo nombre...') + '">',
    params: () => ({ old_name: document.getElementById('rename-old').value, new_name: document.getElementById('rename-new').value })
  },
  drop_column: {
    title: icon('x') + t(' Eliminar columna'),
    body: () => '<label>' + t('Columna a eliminar:') + '</label><select id="drop-col" aria-label="' + t('Columna a eliminar') + '">'+colOptions()+'</select><p class="modal-warn">'+icon('triangle-alert')+'<span>' + t('Puedes deshacer con ')+icon('undo-2')+t(' Deshacer paso') + '</span></p>',
    params: () => ({ column: document.getElementById('drop-col').value })
  },
  trim: {
    title: icon('eraser') + t(' Eliminar espacios extra'),
    body: () => '<label>' + t('Columnas:') + '</label>'+selectAllHtml('trim-check')+'<div class="col-check" id="trim-check">'+colOptions(true)+'</div>',
    validate: (p) => (!p.columns || p.columns.length === 0) ? t('Marca al menos una columna.') : null,
    params: () => ({ columns: [...document.querySelectorAll('#trim-check input:checked')].map(i=>i.value) })
  },
  change_case: {
    title: icon('case-sensitive') + t(' Formateo de texto'),
    body: () => '<label>' + t('Columna:') + '</label><select id="case-col" aria-label="' + t('Columna para transformar texto') + '">'+colOptions()+'</select><label>' + t('Transformar a:') + '</label><select id="case-type" aria-label="' + t('Tipo de transformación de texto') + '"><option value="lower">' + t('minúsculas (lower)') + '</option><option value="upper">' + t('MAYÚSCULAS (upper)') + '</option><option value="title">' + t('Título Caso (title)') + '</option><option value="capitalize">' + t('Primera letra (capitalize)') + '</option></select>',
    params: () => ({ column: document.getElementById('case-col').value, case: document.getElementById('case-type').value })
  },
  clean_newlines: {
    title: t('↵ Limpiar saltos de línea'),
    body: () => '<label>' + t('Columnas:') + '</label>'+selectAllHtml('nl-check')+'<div class="col-check" id="nl-check">'+colOptions(true)+'</div><p style="font-size:0.75rem;color:var(--text2);margin-top:0.5rem">' + t('Reemplaza \\n, \\r\\n y \\r por un espacio y aplica trim.') + '</p>',
    params: () => { const c=[...document.querySelectorAll('#nl-check input:checked')].map(i=>i.value); return { columns: c.length===currentColumns.length ? null : c }; }
  },
  replace: {
    title: icon('refresh-cw') + t(' Reemplazar valores'),
    body: () => '<label>' + t('Columna:') + '</label><select id="rep-col" aria-label="' + t('Columna para reemplazar valores') + '">'+colOptions()+'</select><label>' + t('Valor a reemplazar:') + '</label><input type="text" id="rep-old" aria-label="' + t('Valor a reemplazar') + '" placeholder="' + t('Texto original...') + '"><label>' + t('Reemplazar por:') + '</label><input type="text" id="rep-new" aria-label="' + t('Valor de reemplazo') + '" placeholder="' + t('Texto nuevo...') + '">',
    params: () => ({ column: document.getElementById('rep-col').value, old_value: document.getElementById('rep-old').value, new_value: document.getElementById('rep-new').value })
  },
  change_type: {
    title: icon('tag') + t(' Cambiar tipo de dato'),
    body: () => '<label>' + t('Columnas:') + '</label>'+selectAllHtml('tc-check')+'<div class="col-check" id="tc-check">'+colOptions(true)+'</div><label>' + t('Nuevo tipo:') + '</label><select id="type-dtype" aria-label="' + t('Nuevo tipo de dato') + '"><option value="str">' + t('Texto (str / string)') + '</option><option value="int">' + t('Número entero (Int64 — admite nulos)') + '</option><option value="float">' + t('Número decimal (float)') + '</option><option value="datetime">' + t('Fecha y hora (datetime64)') + '</option><option value="bool">' + t('Booleano (bool / boolean)') + '</option><option value="category">' + t('Categoría (category — optimiza memoria)') + '</option></select><p class="modal-warn">'+icon('triangle-alert')+'<span>' + t('Se aplica el mismo tipo a todas las columnas marcadas, en un solo paso; en números, fechas y booleanos lo no convertible queda nulo. Puedes deshacer con ')+icon('undo-2')+t(' Deshacer paso') + '</span></p>',
    validate: (p) => (!p.columns || p.columns.length === 0) ? t('Marca al menos una columna.') : null,
    params: () => ({ columns: [...document.querySelectorAll('#tc-check input:checked')].map(i => i.value), dtype: document.getElementById('type-dtype').value })
  },
  sort: {
    title: icon('arrow-down-wide-narrow') + ' ' + t('Ordenar'),
    body: () => '<label>' + t('Columna:') + '</label><select id="sort-col" aria-label="' + t('Columna para ordenar') + '">'+colOptions()+'</select><label>' + t('Orden:') + '</label><select id="sort-asc" aria-label="' + t('Dirección del orden') + '"><option value="true">' + t('Ascendente (A→Z)') + '</option><option value="false">' + t('Descendente (Z→A)') + '</option></select>',
    params: () => ({ column: document.getElementById('sort-col').value, ascending: document.getElementById('sort-asc').value==='true' })
  },
  split_to_rows: {
    title: icon('arrow-down-to-line') + t(' Separar por filas'),
    body: () => '<label>' + t('Columna a separar:') + '</label><select id="str-col" aria-label="' + t('Columna a separar por filas') + '">'+colOptions()+'</select><label>' + t('Delimitador:') + '</label><input type="text" id="str-delim" aria-label="' + t('Delimitador para separar por filas') + '" value=","><p style="font-size:0.75rem;color:var(--text2);margin-top:0.5rem">' + t('Cada valor separado por el delimitador se convertirá en una fila nueva.') + '</p>',
    params: () => ({ column: document.getElementById('str-col').value, delimiter: document.getElementById('str-delim').value, strip: true })
  },
  drop_rows: {
    title: icon('scissors') + t(' Eliminar filas por posición'),
    body: () => '<label>' + t('¿Desde dónde?') + '</label><select id="dr-pos" aria-label="' + t('Posición de las filas a eliminar') + '"><option value="top">' + t('Desde el inicio (primeras filas)') + '</option><option value="bottom">' + t('Desde el final (últimas filas)') + '</option></select><label>' + t('¿Cuántas filas eliminar?') + '</label><input type="number" id="dr-n" aria-label="' + t('Cantidad de filas a eliminar') + '" value="1" min="1">',
    params: () => ({ position: document.getElementById('dr-pos').value, n: parseInt(document.getElementById('dr-n').value) || 1 })
  },
  set_header: {
    title: icon('pin') + t(' Definir fila como encabezado'),
    body: () => '<label>' + t('Índice de la fila (0 = primera fila):') + '</label><input type="number" id="sh-idx" aria-label="' + t('Índice de la fila a usar como encabezado') + '" value="0" min="0"><p style="font-size:0.75rem;color:var(--text2);margin-top:0.5rem">' + t('Los valores de esa fila se usarán como nombres de columna y la fila será eliminada.') + '</p>',
    params: () => ({ row_index: parseInt(document.getElementById('sh-idx').value) || 0 })
  },
  group_by: {
    title: icon('layers') + t(' Group By (Agregación)'),
    body: () => '<label>' + t('Agrupar por (columna):') + '</label><select id=\"gb-by\" aria-label=\"' + t('Columna para agrupar') + '\">'+colOptions()+'</select><label>' + t('Columna numérica a agregar:') + '</label><select id=\"gb-col\" aria-label=\"' + t('Columna numérica a agregar') + '\">'+colOptions()+'</select><label>' + t('Función de agregación:') + '</label><select id=\"gb-func\" aria-label=\"' + t('Función de agregación') + '\"><option value=\"sum\">' + t('sum — suma') + '</option><option value=\"mean\">' + t('mean — media') + '</option><option value=\"count\">' + t('count — conteo') + '</option><option value=\"min\">' + t('min — mínimo') + '</option><option value=\"max\">' + t('max — máximo') + '</option><option value=\"median\">' + t('median — mediana') + '</option><option value=\"nunique\">' + t('nunique — valores únicos') + '</option></select>',
    params: () => ({ by: document.getElementById('gb-by').value, column: document.getElementById('gb-col').value, func: document.getElementById('gb-func').value })
  },
  merge: {
    title: icon('git-merge') + t(' Join / Merge (Cruzar datasets)'),
    body: () => '<div class="merge-src"><div class="merge-src-head"><span>' + t('Frame derecho:') + '</span><span id="merge-right-info">' + t('Sin cargar') + '</span></div><div class="merge-src-actions"><select id="merge-right-demo" aria-label="' + t('Dataset demo para el frame derecho') + '"><option value="">' + t('Elegir demo…') + '</option>'+DEMO_DATASETS.map((d, i) => '<option value="'+i+'">'+d.name+'</option>').join('')+'</select><button type="button" class="btn btn-secondary" id="merge-right-browse">' + t('Examinar…') + '</button><input type="file" id="merge-right-file" accept="'+window.CATFLIP_FORMATS.accept+'" hidden></div></div>'
      + '<label>' + t('Columna de cruce (dataset activo):') + '</label><select id="merge-left-col" aria-label="' + t('Columna de cruce del dataset activo') + '">'+colOptions()+'</select>'
      + '<label>' + t('Columna de cruce (frame derecho):') + '</label><select id="merge-right-col" aria-label="' + t('Columna de cruce del frame derecho') + '"><option value="">' + t('— carga primero el frame derecho —') + '</option></select>'
      + '<label>' + t('Tipo de cruce:') + '</label><select id="merge-how" aria-label="' + t('Tipo de cruce') + '"><option value="inner">' + t('inner — solo coincidencias') + '</option><option value="left" selected>' + t('left — todas las filas izquierdas') + '</option><option value="right">' + t('right — todas las filas derechas') + '</option><option value="outer">' + t('outer — unión de ambos') + '</option></select>'
      + '<label>' + t('Sufijo columnas izquierda:') + '</label><input type="text" id="merge-suffix-left" aria-label="' + t('Sufijo para columnas solo izquierda') + '" value="_x">'
      + '<label>' + t('Sufijo columnas derecha:') + '</label><input type="text" id="merge-suffix-right" aria-label="' + t('Sufijo para columnas solo derecha') + '" value="_y">'
      + '<p class="modal-warn">'+icon('triangle-alert')+'<span>' + t('Las claves sin coincidir quedan con valores vacíos. Puedes deshacer con ')+icon('undo-2')+t(' Deshacer paso') + '</span></p>',
    validate: (p) => !p.left_on ? t('Elige la columna de cruce del dataset activo')
      : (!p.right_on ? t('Carga un frame derecho y elige su columna de cruce') : null),
    params: () => ({
      left_on: document.getElementById('merge-left-col').value,
      right_on: document.getElementById('merge-right-col').value,
      how: document.getElementById('merge-how').value,
      suffixes: [document.getElementById('merge-suffix-left').value || '_x',
                 document.getElementById('merge-suffix-right').value || '_y']
    }),
    init: () => {
      const browse = document.getElementById('merge-right-browse');
      const file = document.getElementById('merge-right-file');
      const demo = document.getElementById('merge-right-demo');
      browse.addEventListener('click', () => file.click());
      file.addEventListener('change', e => {
        if (e.target.files[0]) sendRightFile(e.target.files[0]);
        e.target.value = '';
      });
      demo.addEventListener('change', e => {
        const d = DEMO_DATASETS[Number(e.target.value)];
        e.target.value = '';
        if (d) sendRightFile(new File([d.csv], d.file, { type: 'text/csv' }));
      });
      refreshRightInfo();
    }
  },
  regex_mask: {
    title: icon('eye-off') + t(' Enmascarar / extraer PII (Regex Mask)'),
    body: () => '<label>' + t('Columna:') + '</label><select id="rm-col" aria-label="' + t('Columna para enmascarar o extraer PII') + '">'+colOptions()+'</select>'
      + '<label>' + t('Patrón PII:') + '</label><select id="rm-pattern" aria-label="' + t('Patrón de PII a detectar') + '"><option value="email">' + t('Email') + '</option><option value="phone">' + t('Teléfono') + '</option><option value="id">' + t('Identificador (SN-001, X204, tarjeta)') + '</option><option value="custom">' + t('Regex personalizada') + '</option></select>'
      + '<div id="rm-custom-wrap" style="display:none"><label>' + t('Regex personalizada:') + '</label><input type="text" id="rm-custom" aria-label="' + t('Regex personalizada') + '" placeholder="' + t('ej:') + ' [A-Z]{2}-\\d{4}"></div>'
      + '<label>' + t('Modo:') + '</label><select id="rm-mode" aria-label="' + t('Modo de la operación') + '"><option value="mask">' + t('Enmascarar (sustituir en la misma columna)') + '</option><option value="extract">' + t('Extraer a columna nueva (1ª coincidencia)') + '</option></select>'
      + '<div id="rm-fill-wrap"><label>' + t('Relleno del enmascaramiento:') + '</label><input type="text" id="rm-fill" aria-label="' + t('Texto de relleno para enmascarar') + '" value="****"><p style="font-size:0.75rem;color:var(--text2);margin-top:-0.3rem;margin-bottom:0.5rem">' + t('Vacío = borrar la coincidencia.') + '</p></div>'
      + '<div id="rm-newcol-wrap" style="display:none"><label>' + t('Nombre columna nueva:') + '</label><input type="text" id="rm-newcol" aria-label="' + t('Nombre de la columna de destino') + '" placeholder="' + t('vacío = columna_mask') + '"></div>'
      + '<p class="modal-warn">'+icon('triangle-alert')+'<span>' + t('El patrón se aplica solo sobre la columna elegida. Los nulos reales se conservan; puedes deshacer con ')+icon('undo-2')+t(' Deshacer paso') + '</span></p>',
    params: () => ({
      column: document.getElementById('rm-col').value,
      pattern: document.getElementById('rm-pattern').value,
      custom_pattern: document.getElementById('rm-custom').value.trim(),
      mode: document.getElementById('rm-mode').value,
      mask: document.getElementById('rm-fill').value,
      new_column: document.getElementById('rm-newcol').value.trim()
    }),
    validate: (p) => (p.pattern === 'custom' && !p.custom_pattern) ? t('Escribe la regex personalizada.') : null,
    init: () => {
      document.getElementById('rm-pattern').addEventListener('change', toggleRegexMaskPattern);
      document.getElementById('rm-mode').addEventListener('change', toggleRegexMaskMode);
    }
  },
  concatenar_columnas: {
    title: icon('text') + t(' Concatenar columnas'),
    body: () => '<label>' + t('Columnas (se unen en el orden marcado):') + '</label>'+selectAllHtml('cc-check')+'<div class="col-check" id="cc-check">'+colOptions(true)+'</div><label>' + t('Delimitador:') + '</label><input type="text" id="cc-delim" aria-label="' + t('Delimitador entre columnas') + '" value=" "><p style="font-size:0.75rem;color:var(--text2);margin-top:-0.3rem;margin-bottom:0.5rem">' + t('Vacío = unir sin separador. Los nulos se omiten: sin delimitadores sueltos.') + '</p><label>' + t('Nombre columna nueva:') + '</label><input type="text" id="cc-name" aria-label="' + t('Nombre de la columna nueva') + '" placeholder="' + t('ej: Nombre Completo') + '"><label style="display:flex;align-items:center;gap:0.4rem;margin-bottom:0.35rem;font-size:0.78rem;font-weight:600;cursor:pointer"><input type="checkbox" id="cc-drop"> ' + t('Eliminar columnas originales') + '</label><p class="modal-warn">'+icon('triangle-alert')+'<span>' + t('Puedes deshacer con ')+icon('undo-2')+t(' Deshacer paso') + '</span></p>',
    params: () => ({
      columns: [...document.querySelectorAll('#cc-check input:checked')].map(i=>i.value),
      delimiter: document.getElementById('cc-delim').value,
      new_name: document.getElementById('cc-name').value.trim(),
      drop_sources: document.getElementById('cc-drop').checked
    }),
    validate: (p) => {
      if (p.columns.length < 2) return t('Elige al menos 2 columnas para concatenar.');
      if (!p.new_name) return t('La columna nueva necesita un nombre.');
      return null;
    }
  },
  reorder_columns: {
    title: icon('list-ordered') + t(' Reordenar columnas'),
    body: () => '<label>' + t('Modo:') + '</label><select id="rc-mode" aria-label="' + t('Modo de reordenación') + '" onchange="toggleReorderMode()"><option value="block">' + t('Bloque inicial + resto alfabético') + '</option><option value="move">' + t('Mover una columna a un sitio exacto') + '</option></select>'
      + '<div id="rc-block-wrap"><label>' + t('Columnas del bloque inicial (se fijan al principio, en su orden actual):') + '</label>'+selectAllHtml('rc-check')+'<div class="col-check" id="rc-check">'+colOptions(true)+'</div><p style="font-size:0.75rem;color:var(--text2);margin-top:0.5rem">' + t('El resto se ordena alfabéticamente A→Z (los empates conservan su orden actual). Sin ninguna marcada: todo el dataset alfabético.') + '</p></div>'
      + '<div id="rc-move-wrap" style="display:none"><label>' + t('Columna a mover:') + '</label><select id="rc-col" aria-label="' + t('Columna a mover') + '">'+colOptions()+'</select><label>' + t('Destino:') + '</label><select id="rc-dest" aria-label="' + t('Destino de la columna') + '" onchange="toggleReorderDest()"><option value="start">' + t('Al inicio del dataset') + '</option><option value="end">' + t('Al final del dataset') + '</option><option value="before">' + t('Antes de otra columna…') + '</option><option value="after">' + t('Después de otra columna…') + '</option></select><div id="rc-ref-wrap" style="display:none"><label>' + t('Columna de referencia:') + '</label><select id="rc-ref" aria-label="' + t('Columna de referencia') + '">'+colOptions()+'</select></div></div>'
      + '<p class="modal-warn">'+icon('triangle-alert')+'<span>' + t('Puedes deshacer con ')+icon('undo-2')+t(' Deshacer paso') + '</span></p>',
    params: () => {
      if (document.getElementById('rc-mode').value === 'move') {
        const dest = document.getElementById('rc-dest').value;
        const params = { mode: 'move', column: document.getElementById('rc-col').value };
        if (dest === 'before' || dest === 'after') params[dest] = document.getElementById('rc-ref').value;
        else params.position = dest;
        return params;
      }
      return { mode: 'block', first: [...document.querySelectorAll('#rc-check input:checked')].map(i=>i.value) };
    },
    validate: (p) => (p.mode === 'move' && p.column && (p.before || p.after) === p.column)
      ? t('Elige una columna de referencia distinta a la que mueves.') : null,
    init: () => {
      // Arranca con el bloque vacío: marcar columnas es una decisión explícita
      document.querySelectorAll('#rc-check input[type=checkbox]').forEach(cb => { cb.checked = false; });
      const selAll = document.querySelector('#rc-block-wrap input[type=checkbox][onchange*="toggleAllChecks"]');
      if (selAll) selAll.checked = false;
    }
  },
  detectar_outliers: {
    title: icon('activity') + t(' Detectar Outliers'),
    body: () => {
      const numeric = currentColumns.filter(c => currentDtypes[c] === 'INT' || currentDtypes[c] === 'FLOAT');
      if (!numeric.length) {
        return '<p class="modal-warn">'+icon('triangle-alert')+'<span>' + t('No hay columnas numéricas (INT/FLOAT) en el dataset. Cambia el tipo con Tipo dato para analizar una.') + '</span></p>';
      }
      const list = numeric.map(c => '<label><input type="checkbox" value="'+c+'" checked> '+c+'</label>').join('');
      return '<label>' + t('Columnas numéricas a analizar:') + '</label>'+selectAllHtml('do-check')+'<div class="col-check" id="do-check">'+list+'</div>'
        + '<label>' + t('Método:') + '</label><select id="do-method" aria-label="' + t('Método de detección de outliers') + '"><option value="zscore">' + t('Z-Score — |x − media| / desv. &gt; umbral') + '</option><option value="iqr">' + t('IQR — fuera de Q1 − k·IQR … Q3 + k·IQR') + '</option></select>'
        + '<label>' + t('Umbral:') + '</label><input type="number" id="do-threshold" aria-label="' + t('Umbral de detección') + '" value="2.5" step="0.1" min="0.1">'
        + '<p style="font-size:0.75rem;color:var(--text2);margin-top:-0.3rem;margin-bottom:0.5rem">' + t('Z-Score por defecto 2.5 (desviación de población); IQR usa k = 1.5. El cambio de método restablece el umbral.') + '</p>'
        + '<p class="modal-warn">'+icon('triangle-alert')+'<span>' + t('La operación') + ' <strong>' + t('marca') + '</strong>' + t(' ({col}_outlier: TRUE/FALSE), no elimina filas: filtra después con Filtrar filas o Eliminar filas. Columnas constantes → todo FALSE. Puedes deshacer con ') + icon('undo-2') + t(' Deshacer paso') + '</span></p>';
    },
    params: () => ({
      columns: [...document.querySelectorAll('#do-check input:checked')].map(i=>i.value),
      method: document.getElementById('do-method').value,
      threshold: document.getElementById('do-threshold').value
    }),
    validate: (p) => (!p.columns.length ? t('Elige al menos una columna numérica.') : null),
    init: () => {
      document.getElementById('do-method').addEventListener('change', () => {
        const m = document.getElementById('do-method').value;
        document.getElementById('do-threshold').value = m === 'iqr' ? '1.5' : '2.5';
      });
    }
  },
  sampling: {
    title: icon('shuffle') + t(' Muestreo (Sampling)'),
    body: () => '<label>' + t('Modo de muestreo:') + '</label><select id="samp-mode" aria-label="' + t('Modo de muestreo') + '"><option value="head">' + t('head — primeras N filas') + '</option><option value="tail">' + t('tail — últimas N filas') + '</option><option value="random">' + t('random — N filas aleatorias') + '</option><option value="stratified">' + t('stratified — N filas por estrato de una columna') + '</option></select>'
      + '<div id="samp-n-wrap"><label>' + t('Cantidad de filas:') + '</label><input type="number" id="samp-n" aria-label="' + t('Cantidad de filas a muestrear') + '" value="10" min="1"></div>'
      + '<div id="samp-by-wrap" style="display:none"><label>' + t('Columna para estratificar:') + '</label><select id="samp-by" aria-label="' + t('Columna para estratificar el muestreo') + '">'+colOptions()+'</select><p style="font-size:0.75rem;color:var(--text2);margin-top:-0.3rem;margin-bottom:0.5rem">' + t('Se toman N filas por cada valor distinto de la columna (los nulos cuentan como un estrato más). Un estrato con menos de N filas se toma completo.') + '</p></div>'
      + '<p style="font-size:0.75rem;color:var(--text2);margin-top:-0.3rem;margin-bottom:0.5rem">' + t('El muestreo aleatorio usa una semilla fija (42): la receta y el script exportado reproducen exactamente las mismas filas.') + '</p>'
      + '<p class="modal-warn">'+icon('triangle-alert')+'<span>' + t('Puedes deshacer con ')+icon('undo-2')+t(' Deshacer paso') + '</span></p>',
    params: () => ({
      mode: document.getElementById('samp-mode').value,
      n: parseInt(document.getElementById('samp-n').value) || 1,
      by: document.getElementById('samp-mode').value === 'stratified' ? document.getElementById('samp-by').value : undefined
    }),
    validate: (p) => (p.mode === 'stratified' && !p.by) ? t('Elige la columna para estratificar.') : null,
    init: () => {
      document.getElementById('samp-mode').addEventListener('change', e => {
        document.getElementById('samp-by-wrap').style.display = e.target.value === 'stratified' ? 'block' : 'none';
      });
    }
  },
  calculated_column: {
    title: icon('calculator') + t(' Columna Calculada'),
    body: () => '<label>' + t('Nombre de la nueva columna:') + '</label><input type="text" id="calc-name" aria-label="' + t('Nombre de la nueva columna') + '" placeholder="' + t('ej: Ventas_con_iva') + '"><label>' + t('Expresión pandas:') + '</label><textarea id="calc-expr" aria-label="' + t('Expresión de la columna calculada') + '" rows="3" placeholder="' + t('ej: Ventas * 1.21') + '"></textarea><p style="font-size:0.75rem;color:var(--text2);margin-top:0.5rem">' + t('Usa nombres de columna, operadores (+, -, *, /, **, %), comparaciones y funciones: abs, round, log, sqrt, min, max, where(cond, a, b) y col(&#39;Nombre con espacios&#39;). El sandbox bloquea atributos, imports y lambdas.') + '</p>',
    params: () => ({ name: document.getElementById('calc-name').value.trim(), expression: document.getElementById('calc-expr').value.trim() }),
    validate: (p) => {
      if (!p.name) return t('La columna calculada necesita un nombre.');
      if (!p.expression) return t('Escribe una expresión para la columna.');
      return null;
    }
  },
};

// ── FRAME DERECHO DEL JOIN/MERGE (op #19) ─────────────────────────────
async function sendRightFile(file) {
  const fd = new FormData();
  fd.append('file', file);
  try {
    const res = await fetch('/upload_right', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.error) { toast(data.error, 'error'); return; }
    applyRightInfo(data.name, data.data.columns, data.data.shape);
    toast(t('Frame derecho cargado: ') + data.name);
  } catch (e) { toast(t('Error al cargar el frame derecho'), 'error'); }
}

async function refreshRightInfo() {
  try {
    const res = await fetch('/right_info');
    const data = await res.json();
    if (data.loaded) applyRightInfo(data.name, data.columns, data.shape);
  } catch (e) { /* sin red: el modal queda en "Sin cargar" */ }
}

function applyRightInfo(name, columns, shape) {
  const info = document.getElementById('merge-right-info');
  const sel = document.getElementById('merge-right-col');
  if (!info || !sel) return; // modal cerrado
  info.textContent = name + ' — ' + shape[0] + '×' + shape[1];
  sel.innerHTML = columns.map(c => '<option value="' + escapeHtml(c) + '">' + escapeHtml(c) + '</option>').join('');
  const left = document.getElementById('merge-left-col');
  if (left && columns.includes(left.value)) sel.value = left.value;
}

function openModal(op) {
  if (!currentColumns.length) return;
  currentOp = op;
  const def = modalDefs[op];
  document.getElementById('modal-title').innerHTML = def.title;
  document.getElementById('modal-body').innerHTML = def.body();
  if (def.init) def.init();
  document.getElementById('modal-overlay').classList.add('open');
}

// Abre un modal pre-seleccionando una columna específica (badges de tipo y menú contextual)
function openModalForCol(op, col) {
  openModal(op);
  setTimeout(() => {
    // 1. Mapeo de selects de columna individual
    const selectMap = {
      sort: 'sort-col',
      filter: 'filter-col',
      rename_column: 'rename-old',
      drop_column: 'drop-col',
      change_case: 'case-col',
      replace: 'rep-col',
      split_column: 'split-col',
      split_to_rows: 'str-col',
      regex_mask: 'rm-col',
      reorder_columns: 'rc-col'
    };

    const selId = selectMap[op];
    if (selId) {
      const sel = document.getElementById(selId);
      if (sel) sel.value = col;
    }

    // Caso especial para change_type: pre-seleccionar el tipo actual
    // (BOOL → bool: desde este PR existe el target booleano en el catálogo)
    if (op === 'change_type') {
      const dtypeMap = { INT: 'int', FLOAT: 'float', STR: 'str', DATE: 'datetime', BOOL: 'bool' };
      const dtypeSel = document.getElementById('type-dtype');
      if (dtypeSel && currentDtypes[col]) {
        dtypeSel.value = dtypeMap[currentDtypes[col]] || 'str';
      }
    }

    // Caso especial para reorder_columns: abrir directamente en modo "mover"
    if (op === 'reorder_columns') {
      const modeSel = document.getElementById('rc-mode');
      if (modeSel) { modeSel.value = 'move'; toggleReorderMode(); }
    }

    // 2. Mapeo de contenedores con checkboxes múltiples
    const checkMap = {
      trim: 'trim-check',
      clean_newlines: 'nl-check',
      drop_nulls: 'nulls-check',
      drop_duplicates: 'dup-check',
      concatenar_columnas: 'cc-check',
      detectar_outliers: 'do-check',
      change_type: 'tc-check'
    };

    const containerId = checkMap[op];
    if (containerId) {
      const container = document.getElementById(containerId);
      if (container) {
        // Desmarcar "Seleccionar todo" si existe
        const parent = container.parentElement;
        if (parent) {
          const selectAllCb = parent.querySelector('input[type="checkbox"][onchange*="toggleAllChecks"]');
          if (selectAllCb) selectAllCb.checked = false;
        }

        // Desmarcar todas las opciones y marcar exclusivamente la columna elegida
        container.querySelectorAll('input[type="checkbox"]').forEach(cb => {
          cb.checked = (cb.value === col);
        });
      }
    }
  }, 0);
}
function closeModal() { document.getElementById('modal-overlay').classList.remove('open'); currentOp=null; }

// Éxito compartido de una operación aplicada (confirmModal y el auto-mapeo
// de tipos de api.js). `notify=false` calla el toast (para ráfagas de N ops).
function handleOpResponse(op, params, data, notify = true) {
  renderTable(data.data);
  updateCode(data.code);
  addPipelineStep(op, params);
  // Avance del pipeline → la rama de rehacer se invalida (el backend
  // hace lo mismo con su `redo_history`).
  redoSteps = [];
  updateUndoRedoButtons(true, false);
  loadStats();   // refrescar diagnóstico en segundo plano
  loadCorrelations(); // heatmap de correlaciones al día
  loadBenchmark(); // barra de benchmark al día
  loadLineage(); // refrescar linaje en segundo plano (F3.3)
  refreshValidation(); // revalidar reglas de esquema contra el nuevo df
  if (notify) toast(t('{op} aplicado', { op: op.replace(/_/g, ' ') }));
}

async function confirmModal() {
  if (!currentOp) return;
  const op = currentOp;
  const params = modalDefs[op].params();
  if (modalDefs[op].validate) {
    const err = modalDefs[op].validate(params);
    if (err) { toast(err, 'error'); return; }
  }
  closeModal();
  showLoading();
  try {
    const res = await fetch('/operation', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({operation: op, params}) });
    const data = await res.json();
    hideLoading();
    if (data.error) { toast(data.error, 'error'); return; }
    handleOpResponse(op, params, data);
  } catch(e) { hideLoading(); toast(t('Error al aplicar operación'), 'error'); }
}

async function undo() {
  showLoading();
  const res = await fetch('/undo', {method:'POST'});
  const data = await res.json();
  hideLoading();
  if (data.error) { toast(data.error, 'info'); return; }
  renderTable(data.data); updateCode(data.code);
  if (pipelineSteps.length > 0) { redoSteps.push(pipelineSteps.pop()); renderPipeline(); }
  updateUndoRedoButtons(data.can_undo, data.can_redo);
  loadStats(); // refrescar diagnóstico en segundo plano
  loadCorrelations(); // heatmap de correlaciones al día
  loadBenchmark(); // barra de benchmark al día
  loadLineage(); // refrescar linaje en segundo plano (F3.3)
  refreshValidation(); // revalidar reglas de esquema contra el nuevo df
  toast(t('Paso deshecho'), 'info');
}

async function redo() {
  showLoading();
  const res = await fetch('/redo', {method:'POST'});
  const data = await res.json();
  hideLoading();
  if (data.error) { toast(data.error, 'info'); return; }
  renderTable(data.data); updateCode(data.code);
  if (redoSteps.length > 0) { pipelineSteps.push(redoSteps.pop()); renderPipeline(); }
  updateUndoRedoButtons(data.can_undo, data.can_redo);
  loadStats(); // refrescar diagnóstico en segundo plano
  loadCorrelations(); // heatmap de correlaciones al día
  loadBenchmark(); // barra de benchmark al día
  loadLineage(); // refrescar linaje en segundo plano (F3.3)
  refreshValidation(); // revalidar reglas de esquema contra el nuevo df
  toast(t('Paso rehecho'), 'info');
}

// prompt() no existe en algunos webviews/kioscos (y en el navegador de
// preview): si no está disponible, se exporta con el nombre por defecto.
function askFilename(message, fallback) {
  try {
    return prompt(message, fallback) || fallback;
  } catch (e) {
    return fallback;
  }
}

async function exportData(fmt, force) {
  const filename = askFilename(t('Nombre del archivo (sin extensión):'), 'resultado');
  await doExport(fmt, filename, force === true);
}

async function doExport(fmt, filename, force) {
  showLoading();
  try {
    const res = await fetch('/export', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({format:fmt, filename, force:force}) });
    hideLoading();
    if (res.status === 409) {
      const data = await res.json().catch(() => ({}));
      if (data.code === 'quality_gate') {
        showQualityGate(data, t('Exportar de todos modos'), () => doExport(fmt, filename, true));
        return;
      }
      toast(data.error || t('Error al exportar'), 'error');
      return;
    }
    if (!res.ok) { toast(t('Error al exportar'), 'error'); return; }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a'); a.href=url; a.download=filename+'.'+fmt; a.click();
    URL.revokeObjectURL(url);
    toast(force ? t('Exportado con avisos de calidad: ') + filename + '.' + fmt
                : t('Exportado como ') + filename + '.' + fmt);
  } catch(e) { hideLoading(); toast(t('Error al exportar'), 'error'); }
}

// ── COMPUERTA DE CALIDAD — reporte de violaciones antes de exportar/enviar ─
// El backend responde 409 `quality_gate` con total/counts/violations cuando
// las reglas de esquema bloquean la salida. El modal muestra el reporte y
// ofrece continuar bajo responsabilidad (fuerza la petición con force:true).
let qgAction = null;

function showQualityGate(data, continueLabel, onContinue) {
  qgAction = typeof onContinue === 'function' ? onContinue : null;
  const total = data.total || 0;
  const counts = (data.counts || []).map(c =>
    '<li><strong>' + escapeHtml(c.column) + '</strong> · ' +
    (SV_RULE_LABELS[c.rule] || escapeHtml(c.rule)) + ': ' +
    '<span class="sv-count">' + c.count + '</span></li>').join('');
  const sampleList = (data.violations || []).slice(0, 20).map(v =>
    '<li>' + t('fila {n}', { n: v.row + 1 }) + ' · <strong>' + escapeHtml(v.column) + '</strong> · ' +
    (SV_RULE_LABELS[v.rule] || escapeHtml(v.rule)) + '</li>').join('');
  const shown = Math.min(20, (data.violations || []).length);
  document.getElementById('qg-body').innerHTML =
    '<p class="sv-bad">' + total +
    (total === 1 ? t('1 celda incumple') : t('{n} celdas incumplen', { n: total })) +
    t(' las reglas de esquema.') + '</p>' +
    '<ul class="sv-counts">' + counts + '</ul>' +
    (sampleList
      ? '<p class="qg-sample-title">' + escapeHtml(t('Muestra de celdas incumplidas (primeras {n}):', { n: shown })) + '</p>' +
        '<ul class="sv-counts qg-sample">' + sampleList + '</ul>'
      : '') +
    '<p class="qg-note">' + escapeHtml(t('La salida está bloqueada mientras haya violaciones.')) + ' ' +
    t('Puedes cancelar y corregir los datos, o continuar bajo tu responsabilidad: ') +
    t('la exportación o el envío se hará con aviso.') + '</p>';
  document.getElementById('qg-continue').querySelector('span').textContent =
    continueLabel || t('Continuar de todos modos');
  document.getElementById('qg-status').textContent = t('Salida bloqueada por calidad');
  document.getElementById('quality-overlay').classList.add('open');
}

function closeQualityGate() {
  qgAction = null;
  const overlay = document.getElementById('quality-overlay');
  if (overlay) overlay.classList.remove('open');
}

function qualityGateContinue() {
  const action = qgAction;
  closeQualityGate();
  if (action) action();
}

function logQualityGate(data) {
  (data.counts || []).forEach(c => {
    cnLog(`  ${c.column} · ${SV_RULE_LABELS[c.rule] || c.rule}: ${c.count}`, 'cn-err');
  });
}

async function exportScript() {
  const filename = askFilename(t('Nombre del script (sin extensión):'), 'pipeline_catflip');
  showLoading();
  try {
    const res = await fetch('/export_script', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({filename}) });
    hideLoading();
    if (!res.ok) { const err = await res.json(); toast(err.error || t('Error al exportar script'), 'error'); return; }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a'); a.href=url; a.download=filename+'.py'; a.click();
    URL.revokeObjectURL(url);
    toast(t('Script exportado: ') + filename + '.py', 'info');
  } catch(e) { hideLoading(); toast(t('Error al exportar script'), 'error'); }
}

function copyCode() {
  navigator.clipboard.writeText(document.getElementById('code-pre').textContent)
    .then(() => toast(t('Código copiado al portapapeles'), 'info'));
}

// ── DATASET PICKER (F2.7) ─────────────────────────────────────────────
// 3 datasets demo embebidos como CSV. Elegir uno crea un File y reutiliza
// uploadFile() de api.js — sin cambios de backend.
const DEMO_DATASETS = [
  {
    name: t('Ventas Q4'),
    file: 'ventas_q4.csv',
    desc: t('Ventas por región. Tipos limpios: INT, FLOAT y texto.'),
    icon: 'arrow-down-wide-narrow',
    csv: `Fecha,Region,Producto,Unidades,Precio,Total
2026-10-01,Norte,Teclado,12,45.90,550.80
2026-10-02,Sur,Ratón,30,25.50,765.00
2026-10-03,Este,Monitor,5,189.00,945.00
2026-10-04,Oeste,Audífonos,8,79.90,639.20
2026-10-05,Norte,Ratón,22,25.50,561.00
2026-10-06,Sur,Teclado,15,45.90,688.50
2026-10-07,Este,Audífonos,11,79.90,878.90
2026-10-08,Oeste,Monitor,3,189.00,567.00
2026-10-09,Norte,Monitor,7,189.00,1323.00
2026-10-10,Sur,Audífonos,9,79.90,719.10
2026-10-11,Este,Teclado,18,45.90,826.20
2026-10-12,Oeste,Ratón,27,25.50,688.50
2026-10-13,Norte,Audífonos,6,79.90,479.40
2026-10-14,Sur,Monitor,4,189.00,756.00
2026-10-15,Este,Ratón,35,25.50,892.50
2026-10-16,Oeste,Teclado,10,45.90,459.00
2026-10-17,Norte,Teclado,25,45.90,1147.50
2026-10-18,Sur,Ratón,14,25.50,357.00
2026-10-19,Este,Monitor,2,189.00,378.00
2026-10-20,Oeste,Audífonos,13,79.90,1038.70
2026-10-21,Norte,Ratón,19,25.50,484.50
2026-10-22,Sur,Teclado,8,45.90,367.20
2026-10-23,Este,Audífonos,16,79.90,1278.40
2026-10-24,Oeste,Monitor,6,189.00,1134.00
2026-10-25,Norte,Monitor,4,189.00,756.00
2026-10-26,Sur,Audífonos,7,79.90,559.30
2026-10-27,Este,Teclado,21,45.90,963.90
2026-10-28,Oeste,Ratón,31,25.50,790.50
2026-10-29,Norte,Audífonos,10,79.90,799.00
2026-10-30,Sur,Monitor,5,189.00,945.00
2026-10-31,Este,Ratón,28,25.50,714.00
2026-11-01,Oeste,Teclado,13,45.90,596.70
2026-11-02,Norte,Teclado,17,45.90,780.30
2026-11-03,Sur,Ratón,24,25.50,612.00
2026-11-04,Este,Monitor,9,189.00,1701.00
2026-11-05,Oeste,Audífonos,5,79.90,399.50
2026-11-06,Norte,Ratón,33,25.50,841.50
2026-11-07,Sur,Teclado,11,45.90,504.90
2026-11-08,Este,Audífonos,14,79.90,1118.60
2026-11-09,Oeste,Monitor,8,189.00,1512.00`
  },
  {
    name: t('Empleados'),
    file: window.CATFLIP_LANG === 'en' ? 'employees.csv' : 'empleados.csv',
    desc: t('Celdas vacías reales (NaN). Ideal para nulos y trim.'),
    icon: 'sparkles',
    csv: window.CATFLIP_LANG === 'en'
      ? `ID,Name,Department,Salary,Email
1,Ana Torres,Management,9500.00,ana.torres@catflip.dev
2,Luis Pardo,Engineering,7200.00,luis.pardo@catflip.dev
3,María Ruiz,Marketing,5400.00,maria.ruiz@catflip.dev
4,Carlos Vega,Engineering,7800.00,
5,Lucía Herrera,,,
6,Jorge Molina,Support,4100.00,jorge.molina@catflip.dev
7,Carmen Lozano,Marketing,,carmen.lozano@catflip.dev
8,Diego Navarro,Engineering,6900.00,
9,Sofía Ramos,Sales,4800.00,sofia.ramos@catflip.dev
10,Pablo Serrano,Sales,5100.00,pablo.serrano@catflip.dev
11,Elena Bravo,,,
12,Óscar Vidal,Support,3900.00,oscar.vidal@catflip.dev
13,Paula Ortega,Marketing,5200.00,
14,Iván Castillo,Engineering,,ivan.castillo@catflip.dev
15,Beatriz Gil,Sales,4600.00,beatriz.gil@catflip.dev
16,Raúl Reyes,Management,8700.00,raul.reyes@catflip.dev
17,Nuria Peña,Support,,nuria.pena@catflip.dev
18,Andrés Cruz,Engineering,7100.00,
19,Irene Santos,Marketing,4900.00,irene.santos@catflip.dev
20,Mario Ríos,Sales,,mario.rios@catflip.dev
21,Julia Pastor,Engineering,6500.00,julia.pastor@catflip.dev
22,Hugo Sáez,Support,4200.00,
23,Teresa León,Management,,
24,Adrián Mora,Sales,5000.00,adrian.mora@catflip.dev
25,Rosa Iglesias,Marketing,5300.00,rosa.iglesias@catflip.dev`
      : `ID,Nombre,Departamento,Salario,Email
1,Ana Torres,Dirección,9500.00,ana.torres@catflip.dev
2,Luis Pardo,Ingeniería,7200.00,luis.pardo@catflip.dev
3,María Ruiz,Marketing,5400.00,maria.ruiz@catflip.dev
4,Carlos Vega,Ingeniería,7800.00,
5,Lucía Herrera,,,
6,Jorge Molina,Soporte,4100.00,jorge.molina@catflip.dev
7,Carmen Lozano,Marketing,,carmen.lozano@catflip.dev
8,Diego Navarro,Ingeniería,6900.00,
9,Sofía Ramos,Ventas,4800.00,sofia.ramos@catflip.dev
10,Pablo Serrano,Ventas,5100.00,pablo.serrano@catflip.dev
11,Elena Bravo,,,
12,Óscar Vidal,Soporte,3900.00,oscar.vidal@catflip.dev
13,Paula Ortega,Marketing,5200.00,
14,Iván Castillo,Ingeniería,,ivan.castillo@catflip.dev
15,Beatriz Gil,Ventas,4600.00,beatriz.gil@catflip.dev
16,Raúl Reyes,Dirección,8700.00,raul.reyes@catflip.dev
17,Nuria Peña,Soporte,,nuria.pena@catflip.dev
18,Andrés Cruz,Ingeniería,7100.00,
19,Irene Santos,Marketing,4900.00,irene.santos@catflip.dev
20,Mario Ríos,Ventas,,mario.rios@catflip.dev
21,Julia Pastor,Ingeniería,6500.00,julia.pastor@catflip.dev
22,Hugo Sáez,Soporte,4200.00,
23,Teresa León,Dirección,,
24,Adrián Mora,Ventas,5000.00,adrian.mora@catflip.dev
25,Rosa Iglesias,Marketing,5300.00,rosa.iglesias@catflip.dev`
  },
  {
    name: t('Sensores IoT'),
    file: 'sensores_iot.csv',
    desc: t('Fechas ISO, booleanos y FLOAT negativos. Para change_type.'),
    icon: 'tag',
    csv: `timestamp,sensor_id,temp_c,humedad,activo
2026-11-01T08:00:00,SN-01,18.4,61.2,TRUE
2026-11-01T09:00:00,SN-02,19.1,58.7,TRUE
2026-11-01T10:00:00,SN-03,21.6,55.3,TRUE
2026-11-01T11:00:00,SN-04,23.2,52.1,FALSE
2026-11-01T12:00:00,SN-05,24.8,49.6,TRUE
2026-11-01T13:00:00,SN-01,25.5,47.2,TRUE
2026-11-01T14:00:00,SN-02,26.1,45.8,TRUE
2026-11-01T15:00:00,SN-03,27.4,43.5,FALSE
2026-11-01T16:00:00,SN-04,26.8,44.9,TRUE
2026-11-01T17:00:00,SN-05,25.2,48.3,TRUE
2026-11-01T18:00:00,SN-01,23.7,51.6,TRUE
2026-11-01T19:00:00,SN-02,22.1,54.4,FALSE
2026-11-01T20:00:00,SN-03,20.5,57.8,TRUE
2026-11-01T21:00:00,SN-04,19.2,60.1,TRUE
2026-11-01T22:00:00,SN-05,17.8,62.9,TRUE
2026-11-01T23:00:00,SN-01,16.4,64.5,FALSE
2026-11-02T00:00:00,SN-02,15.1,66.2,TRUE
2026-11-02T01:00:00,SN-03,13.7,68.4,TRUE
2026-11-02T02:00:00,SN-04,12.3,70.1,TRUE
2026-11-02T03:00:00,SN-05,10.9,71.8,FALSE
2026-11-02T04:00:00,SN-01,9.5,73.2,TRUE
2026-11-02T05:00:00,SN-02,8.2,74.6,TRUE
2026-11-02T06:00:00,SN-03,6.8,75.9,TRUE
2026-11-02T07:00:00,SN-04,5.4,77.3,FALSE
2026-11-02T08:00:00,SN-05,4.1,78.5,TRUE
2026-11-02T08:00:00,SN-01,2.7,79.4,TRUE
2026-11-02T09:00:00,SN-02,1.3,80.6,TRUE
2026-11-02T10:00:00,SN-03,-0.1,81.9,TRUE
2026-11-02T11:00:00,SN-04,-1.5,83.2,FALSE
2026-11-02T12:00:00,SN-05,-2.8,84.1,TRUE
2026-11-02T13:00:00,SN-01,-4.2,85.6,TRUE
2026-11-02T14:00:00,SN-02,-5.2,86.3,TRUE
2026-11-02T15:00:00,SN-03,-3.7,84.8,FALSE
2026-11-02T16:00:00,SN-04,-1.9,82.5,TRUE
2026-11-02T17:00:00,SN-05,0.4,80.1,TRUE
2026-11-02T18:00:00,SN-01,2.6,77.6,TRUE
2026-11-02T19:00:00,SN-02,4.9,75.2,FALSE
2026-11-02T20:00:00,SN-03,7.3,72.8,TRUE
2026-11-02T21:00:00,SN-04,9.6,70.4,TRUE
2026-11-02T22:00:00,SN-05,11.8,68.0,TRUE
2026-11-02T23:00:00,SN-01,13.5,66.1,FALSE
2026-11-03T00:00:00,SN-02,14.9,64.3,TRUE
2026-11-03T01:00:00,SN-03,16.2,62.5,TRUE
2026-11-03T02:00:00,SN-04,15.7,63.8,TRUE
2026-11-03T03:00:00,SN-05,14.3,65.6,FALSE
2026-11-03T04:00:00,SN-01,12.8,67.4,TRUE
2026-11-03T05:00:00,SN-02,11.2,69.1,TRUE
2026-11-03T06:00:00,SN-03,9.7,71.0,TRUE
2026-11-03T07:00:00,SN-04,8.1,72.7,FALSE
2026-11-03T08:00:00,SN-05,7.6,73.4,TRUE`
  }
];

function openDatasetPicker() {
  const grid = document.getElementById('ds-grid');
  grid.innerHTML = DEMO_DATASETS.map((d, i) => {
    const lines = d.csv.trim().split('\n');
    const cols = lines[0].split(',').length;
    return '<button type="button" class="ds-card" onclick="loadDemoDataset(' + i + ')">'
         + '<span class="ds-card-icon">' + icon(d.icon) + '</span>'
         + '<span class="ds-card-name">' + d.name + '</span>'
         + '<span class="ds-card-meta">' + t('{rows} filas × {cols} columnas', { rows: lines.length - 1, cols }) + '</span>'
         + '<span class="ds-card-desc">' + d.desc + '</span>'
         + '</button>';
  }).join('');
  document.getElementById('datasetpicker-overlay').classList.add('open');
}

function closeDatasetPicker() {
  const overlay = document.getElementById('datasetpicker-overlay');
  if (overlay) overlay.classList.remove('open');
}

// ── GUÍA DE INICIO — datos de ejemplo + 3 recetas guiadas ─────────────
// La guía solo se muestra con los datasets demo embebidos; al cargar un
// archivo del usuario se oculta. Cada receta parte del mismo ejemplo para
// que se pueda probar en cualquier orden sin depender del estado anterior.
let guidedDismissed = false;

const GUIDED_RECIPES = (() => {
  const en = window.CATFLIP_LANG === 'en';
  const dept = en ? 'Department' : 'Departamento';
  const salary = en ? 'Salary' : 'Salario';
  const annual = en ? 'Annual_Salary' : 'Salario_anual';
  return [
    {
      id: 'limpieza',
      file: 'guia_limpieza.catrecipe',
      name: t('Limpieza exprés'),
      recipe: {
        version: 1,
        steps: [
          { op: 'trim', params: {} },
          { op: 'drop_duplicates', params: {} },
          { op: 'drop_nulls', params: {} },
        ],
      },
    },
    {
      id: 'columna',
      file: 'guia_columna_calculada.catrecipe',
      name: t('Columna calculada'),
      recipe: {
        version: 1,
        steps: [
          {
            op: 'calculated_column',
            params: { name: annual, expression: salary + ' * 12' },
          },
        ],
      },
    },
    {
      id: 'grupo',
      file: 'guia_resumen_departamento.catrecipe',
      name: t('Resumen por departamento'),
      recipe: {
        version: 1,
        steps: [
          { op: 'drop_nulls', params: { columns: [dept], how: 'any' } },
          { op: 'group_by', params: { by: [dept], column: salary, func: 'sum' } },
        ],
      },
    },
  ];
})();

function setGuidedPanelVisible(visible) {
  const panel = document.getElementById('guide-panel');
  if (!panel) return;
  panel.hidden = !visible || guidedDismissed;
}

function updateGuideForDataset(name) {
  const isDemo = typeof DEMO_DATASETS !== 'undefined'
    && DEMO_DATASETS.some(d => d.file === name);
  if (!isDemo) guidedDismissed = false;
  setGuidedPanelVisible(isDemo);
}

function dismissGuide() {
  guidedDismissed = true;
  setGuidedPanelVisible(false);
}

async function loadDemoDataset(i) {
  const d = DEMO_DATASETS[i];
  if (!d) return false;
  closeDatasetPicker();
  return uploadFile(new File([d.csv], d.file, { type: 'text/csv' }), 0);
}

async function startGuidedDemo() {
  guidedDismissed = false;
  const ok = await loadDemoDataset(1);
  if (!ok) return;
  const panel = document.getElementById('guide-panel');
  if (panel && typeof panel.scrollIntoView === 'function') {
    panel.scrollIntoView({ block: 'nearest' });
  }
}

async function runGuidedRecipe(index) {
  const g = GUIDED_RECIPES[index];
  if (!g) return;
  guidedDismissed = false;
  const ok = await loadDemoDataset(1);
  if (!ok) return;
  openExecPipeline(g.recipe, g.file, { showCode: true });
}

// Dropzone del picker: 1 archivo → flujo normal; VARIOS → consolidación batch
const dsDropzone = document.getElementById('ds-dropzone');
if (dsDropzone) {
  dsDropzone.addEventListener('dragover', e => { e.preventDefault(); dsDropzone.classList.add('drag-over'); });
  dsDropzone.addEventListener('dragleave', () => dsDropzone.classList.remove('drag-over'));
  dsDropzone.addEventListener('drop', e => {
    e.preventDefault();
    dsDropzone.classList.remove('drag-over');
    if (e.dataTransfer.files.length > 1) openBatchMerge(e.dataTransfer.files);
    else if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
  });
}

// ── MULTI-FILE BATCH MERGE (consolidación de N archivos) ────────────────
// Es una CARGA, no una op: el resultado reemplaza el dataset activo vía
// POST /batch_merge (mismo reset de estado que /upload, refresco de UI
// compartido en handleUploadSuccess). /batch_preview no toca estado y
// devuelve las diferencias de encabezados que pinta la matriz.
let batchFiles = [];           // File[] seleccionados (en orden)
let batchPreview = null;       // última respuesta de /batch_preview
let batchTemplateFile = null;  // plantilla (File) o null

function openBatchMerge(files) {
  batchFiles = Array.from(files || []);
  batchTemplateFile = null;
  if (batchFiles.length < 2) {
    // Botón "Fusionar varios…": el picker se queda abierto para elegir
    if (files && files.length) toast(t('Selecciona al menos 2 archivos para consolidar'), 'error');
    if (!files || !files.length) document.getElementById('batch-file-input').click();
    return;
  }
  closeDatasetPicker();
  const tmpl = document.getElementById('bm-template-file');
  if (tmpl) tmpl.value = '';
  document.getElementById('bm-template-info').textContent = t('Sin plantilla');
  document.getElementById('bm-template-summary').innerHTML = '';
  document.getElementById('bm-mode').value = 'dynamic';
  document.getElementById('bm-rest').value = 'append';
  document.getElementById('bm-add-source').checked = true;  // procedencia por defecto
  toggleBatchMode();
  document.getElementById('bm-confirm').disabled = true;
  document.getElementById('batchmerge-overlay').classList.add('open');
  refreshBatchPreview();
}

function closeBatchMerge() {
  const overlay = document.getElementById('batchmerge-overlay');
  if (overlay) overlay.classList.remove('open');
}

function addBatchFiles(fileList) {
  for (const f of fileList || []) {
    const low = f.name.toLowerCase();
    if (!window.CATFLIP_FORMATS.exts.some(ext => low.endsWith(ext))) {
      toast(t('Formato no soportado: ') + f.name + '. Usa ' + window.CATFLIP_FORMATS.plain + '.', 'error');
      continue;
    }
    if (!batchFiles.some(x => x.name === f.name && x.size === f.size)) batchFiles.push(f);
  }
  if (batchFiles.length < 2) { toast(t('Añade al menos 2 archivos para consolidar'), 'error'); return; }
  if (!document.getElementById('batchmerge-overlay').classList.contains('open')) {
    closeDatasetPicker();
    document.getElementById('batchmerge-overlay').classList.add('open');
  }
  refreshBatchPreview();
}

function removeBatchFile(idx) {
  batchFiles.splice(idx, 1);
  if (batchFiles.length < 2) {
    closeBatchMerge();
    toast(t('Consolidación cancelada: quedaban menos de 2 archivos'), 'info');
    return;
  }
  refreshBatchPreview();
}

function batchFormData(withTemplate) {
  const fd = new FormData();
  batchFiles.forEach(f => fd.append('files', f));
  if (withTemplate && batchTemplateFile) fd.append('template', batchTemplateFile);
  return fd;
}

async function refreshBatchPreview() {
  showLoading();
  try {
    const res = await fetch('/batch_preview', { method: 'POST', body: batchFormData(true) });
    const data = await res.json();
    hideLoading();
    if (data.error) { toast(data.error, 'error'); return; }
    batchPreview = data;
    renderBatchChips();
    renderBatchMatrix();
    renderBatchBlockChecks();
    renderBatchTemplateSummary();
    document.getElementById('bm-confirm').disabled = false;
  } catch(e) { hideLoading(); toast(t('Error al previsualizar la consolidación'), 'error'); }
}

function renderBatchChips() {
  const wrap = document.getElementById('bm-files');
  wrap.innerHTML = batchFiles.map((f, i) => {
    const info = batchPreview.files[i];
    const meta = info ? t('{rows} filas × {cols} cols', { rows: info.rows, cols: info.columns.length }) : '';
    return '<span class="bm-chip">' + escapeHtml(f.name)
      + (meta ? ' <span class="bm-chip-meta">' + meta + '</span>' : '')
      + '<button type="button" class="bm-chip-x" onclick="removeBatchFile(' + i + ')" aria-label="' + escapeHtml(t('Quitar {name}', { name: f.name })) + '" title="' + escapeHtml(t('Quitar')) + '">×</button></span>';
  }).join('');
}

function renderBatchMatrix() {
  const el = document.getElementById('bm-preview');
  if (!batchPreview) { el.innerHTML = ''; return; }
  const p = batchPreview;
  const shortName = n => n.length > 14 ? n.slice(0, 12) + '…' : n;
  let html = '<p class="bm-stats"><strong>' + t('{n} archivos', { n: p.files.length }) + '</strong> · '
    + t('{rows} filas · {cols} columnas comunes de {total} en total', {
      rows: p.total_rows, cols: p.common.length, total: p.union.length,
    }) + '</p>';
  html += '<div class="bm-matrix-wrap"><table class="bm-matrix"><caption class="lin-sr-only">' + t('Matriz de encabezados por archivo') + '</caption><thead><tr><th scope="col">' + t('Columna') + '</th>'
    + p.files.map(f => '<th scope="col" title="' + escapeHtml(f.name) + '">' + escapeHtml(shortName(f.name)) + '</th>').join('')
    + '</tr></thead><tbody>'
    + p.columns.map(c => '<tr><th scope="row">' + escapeHtml(c.column) + '</th>'
        + p.files.map(f => '<td>' + (c.present.includes(f.name) ? '<span class="bm-yes" aria-label="' + t('presente') + '">✓</span>' : '<span class="bm-no" aria-label="' + t('falta') + '">—</span>') + '</td>').join('')
        + '</tr>').join('')
    + '</tbody></table></div>';
  if (p.encodings.length) {
    html += '<p class="bm-enc">' + escapeHtml(t('Codificación no-utf8 detectada en: {files}', { files: p.encodings.join(', ') })) + '</p>';
  }
  el.innerHTML = html;
}

function renderBatchBlockChecks() {
  const box = document.getElementById('bm-check');
  if (!batchPreview) { box.innerHTML = ''; return; }
  box.innerHTML = batchPreview.union.map(c =>
    '<label><input type="checkbox" value="' + escapeHtml(c) + '"> ' + escapeHtml(c) + '</label>'
  ).join('');
}

function renderBatchTemplateSummary() {
  const el = document.getElementById('bm-template-summary');
  const tpl = batchPreview && batchPreview.template;
  if (!tpl) { el.innerHTML = ''; return; }
  let html = '<p class="bm-stats"><strong>' + escapeHtml(tpl.name) + '</strong> · ' + escapeHtml(t('{n} columnas en el maestro', { n: tpl.columns.length })) + '</p>';
  if (tpl.dropped.length) {
    html += '<p class="bm-warn">' + escapeHtml(t('Se descartan (fuera de la plantilla): {cols}', { cols: tpl.dropped.join(', ') })) + '</p>';
  }
  if (tpl.missing.length) {
    html += '<p class="bm-warn">' + escapeHtml(t('Se rellenan vacías (no están en los archivos): {cols}', { cols: tpl.missing.join(', ') })) + '</p>';
  }
  if (!tpl.dropped.length && !tpl.missing.length) {
    html += '<p class="bm-ok">' + t('Los encabezados coinciden exacto con la plantilla.') + '</p>';
  }
  el.innerHTML = html;
}

function toggleBatchMode() {
  const isTemplate = document.getElementById('bm-mode').value === 'template';
  document.getElementById('bm-dynamic-fields').style.display = isTemplate ? 'none' : 'block';
  document.getElementById('bm-template-fields').style.display = isTemplate ? 'block' : 'none';
}

async function confirmBatchMerge() {
  if (batchFiles.length < 2) { toast(t('Selecciona al menos 2 archivos para consolidar'), 'error'); return; }
  const mode = document.getElementById('bm-mode').value;
  if (mode === 'template' && !batchTemplateFile) {
    toast(t('Sube el archivo de esquema maestro (plantilla)'), 'error');
    return;
  }
  const fd = batchFormData(mode === 'template');
  fd.append('mode', mode);
  fd.append('rest', document.getElementById('bm-rest').value);
  const first = [...document.querySelectorAll('#bm-check input:checked')].map(i => i.value);
  fd.append('first', JSON.stringify(first));
  fd.append('add_source', document.getElementById('bm-add-source').checked ? '1' : '0');
  const name = batchFiles[0].name + (batchFiles.length > 2 ? ' + ' + t('{n} archivos', { n: batchFiles.length - 1 }) : ' + ' + batchFiles[1].name);
  const done = await uploadBatchMerge(fd, name);
  if (done) closeBatchMerge();
}

// Listeners del modal (se registran una vez al cargar el script)
const bmModeSel = document.getElementById('bm-mode');
if (bmModeSel) bmModeSel.addEventListener('change', toggleBatchMode);
const bmAddInput = document.getElementById('batch-file-input');
if (bmAddInput) bmAddInput.addEventListener('change', e => {
  addBatchFiles(e.target.files);
  e.target.value = '';
});
const bmTemplateInput = document.getElementById('bm-template-file');
if (bmTemplateInput) bmTemplateInput.addEventListener('change', async e => {
  const f = e.target.files[0];
  if (!f) return;
  batchTemplateFile = f;
  document.getElementById('bm-template-info').textContent = f.name;
  await refreshBatchPreview();  // la plantilla viaja en el preview → resumen de diferencias
});

// ── ExecutePipelineModal (F3.5) ─────────────────────────────────────────
// "Cargar receta" ya no aplica en silencio: el modal primero hace un
// dry-run en el servidor (POST /recipe_preview — corre la receta sobre
// una copia, sin tocar ningún global) y luego reproduce los logs paso a
// paso con la barra de progreso. /apply_recipe SOLO se emite cuando la
// barra llega al 100%: Cancelar o Escape a mitad de animación cierran el
// modal sin aplicar nada, así que jamás queda estado parcial.
let epRecipe = null;      // receta pendiente (null al cerrar)
let epFilename = '';      // nombre del archivo, para la consola
let epRunning = false;    // animación en curso
let epCancelled = false;  // abort de la animación en vuelo
let epTimer = null;       // setTimeout de la animación
let epShowCode = false;   // guía de inicio: abrir la pestaña Python al aplicar

function openExecPipeline(recipe, filename, opts) {
  if (!currentColumns.length) {
    toast(t('Carga un archivo antes de aplicar una receta'), 'info');
    return;
  }
  epRecipe = recipe;
  epFilename = filename || t('receta') + '.catflip.json';
  epRunning = false;
  epCancelled = false;
  epShowCode = !!(opts && opts.showCode);
  clearTimeout(epTimer);

  const fileEl = document.getElementById('ep-file');
  fileEl.textContent = epFilename;
  fileEl.title = epFilename;
  const n = Array.isArray(recipe.steps) ? recipe.steps.length : 0;
  document.getElementById('ep-steps').textContent = n === 1 ? t('1 paso') : t('{n} pasos', { n });
  document.getElementById('ep-shape').textContent = '…';
  document.getElementById('ep-console').innerHTML = '';
  setEpStatus('');
  setEpAction(t('Cancelar'), false);
  setEpProgress(0);
  document.getElementById('execpipe-overlay').classList.add('open');
  runRecipePreview(n);
}

function closeExecPipe() {
  epCancelled = true;
  epRunning = false;
  epRecipe = null;
  epShowCode = false;
  clearTimeout(epTimer);
  const overlay = document.getElementById('execpipe-overlay');
  if (overlay) overlay.classList.remove('open');
}

function setEpProgress(pct) {
  const bar = document.getElementById('ep-progress');
  if (!bar) return;
  const v = Math.max(0, Math.min(100, Math.round(pct)));
  document.getElementById('ep-progress-fill').style.width = v + '%';
  document.getElementById('ep-pct').textContent = v + '%';
  bar.setAttribute('aria-valuenow', String(v));
}

function setEpStatus(text, kind) {
  const el = document.getElementById('ep-status');
  el.textContent = text || '';
  el.className = 'ep-status' + (kind ? ' ' + kind : '');
}

function setEpAction(label, disabled) {
  const btn = document.getElementById('ep-action');
  btn.textContent = label;
  btn.disabled = !!disabled;
}

function epLog(html, cls) {
  const box = document.getElementById('ep-console');
  const line = document.createElement('div');
  line.className = 'ep-line' + (cls ? ' ' + cls : '');
  line.innerHTML = html;
  box.appendChild(line);
  box.scrollTop = box.scrollHeight;
}

// Params de la receta → `column=Nombre case=title`. El archivo .catflip.json
// es contenido no confiable: todo lo que se imprime va por escapeHtml.
function formatEpParams(params) {
  return Object.entries(params || {}).map(([k, v]) => {
    const val = Array.isArray(v) ? '[' + v.join(', ') + ']' : v;
    return escapeHtml(k) + '=' + escapeHtml(String(val));
  }).join(' ');
}

async function runRecipePreview(nSteps) {
  epLog('$ catflip run <span class="ep-dim">' + escapeHtml(epFilename) + '</span>', 'ep-cmd');
  if (!nSteps) { epFail(t('La receta no contiene pasos válidos.')); return; }
  try {
    const res = await fetch('/recipe_preview', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(epRecipe)
    });
    const data = await res.json();
    if (epCancelled) return;
    if (!res.ok || data.error) { epFail(data.error || t('Error al ejecutar la receta')); return; }
    epAnimate(data);
  } catch (e) {
    if (!epCancelled) epFail(t('Error al ejecutar la receta'));
  }
}

// Reproduce los logs reales del backend uno a uno. El delay se adapta al
// número de pasos: 260 ms con 3 pasos, 60 ms con 30 → nunca pasa de ~1,4 s.
function epAnimate(preview) {
  epRunning = true;
  document.getElementById('ep-shape').textContent =
    preview.input_shape[0] + '×' + preview.input_shape[1] + ' → ' +
    preview.output_shape[0] + '×' + preview.output_shape[1];

  const logs = preview.logs;
  const delay = Math.max(60, Math.min(260, Math.round(900 / logs.length)));
  let i = 0;

  const step = () => {
    if (epCancelled) return;
    const log = logs[i];
    const params = formatEpParams(log.params);
    epLog(
      '<span class="ep-idx">[' + log.i + '/' + log.n + ']</span> ' +
      '<span class="ep-op">' + escapeHtml(log.op.replace(/_/g, ' ')) + '</span>' +
      (params ? '  <span class="ep-dim">' + params + '</span>' : '') +
      '  <span class="ep-shape">' + log.rows_in + '×' + log.cols_in +
      ' → ' + log.rows_out + '×' + log.cols_out + '</span>' +
      '  <span class="ep-dim">' + log.ms + ' ms</span>'
    );
    setEpProgress((log.i / log.n) * 100);
    i++;
    if (i < logs.length) {
      epTimer = setTimeout(step, delay);
    } else {
      epFinish(preview);
    }
  };
  epTimer = setTimeout(step, delay);
}

// Barra al 100% → AHORA sí se aplica la receta (única llamada mutante)
function epFinish(preview) {
  epRunning = false;
  setEpAction(t('Cerrar'), false);
  setEpStatus(t('Aplicando…'));
  epApply(preview);
}

async function epApply(preview) {
  try {
    const res = await fetch('/apply_recipe', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(epRecipe)
    });
    const data = await res.json();
    if (epCancelled) return;
    if (!res.ok || data.error) { epFail(data.error || t('Error al aplicar la receta')); return; }
    epLog(
      '<span class="ep-ok">✔</span> ' + escapeHtml(t('Receta aplicada: {steps} paso(s)', { steps: data.applied })) +
      ' · ' + preview.output_shape[0] + '×' + preview.output_shape[1] +
      ' · ' + preview.total_ms + ' ms',
      'ep-summary'
    );
    setEpStatus(t('Completado'), 'ep-ok');
    applyRecipeResult(data);
    if (epShowCode) {
      epShowCode = false;
      if (typeof switchTab === 'function') switchTab('code');
    }
  } catch (e) {
    if (!epCancelled) epFail(t('Error al aplicar la receta'));
  }
}

function epFail(msg) {
  epRunning = false;
  epCancelled = true;
  clearTimeout(epTimer);
  epLog('<span class="ep-err">✘ ' + escapeHtml(msg) + '</span>', 'ep-err');
  setEpStatus(t('Sin cambios'), 'ep-err');
  setEpAction(t('Cerrar'), false);
}

// Éxito de /apply_recipe, compartido por el modal (F3.5) y reutilizable
function applyRecipeResult(data) {
  renderTable(data.data);
  updateCode(data.code);
  // El servidor hace op_history.extend(applied): la receta AÑADE pasos al
  // pipeline existente, no lo reemplaza (antes las tarjetas y los índices
  // del diff se desalineaban del linaje al aplicar una receta con ops
  // previas — el benchmark lo hizo visible con 5 pasos vs 2 tarjetas).
  pipelineSteps = pipelineSteps.concat(data.steps.map(s => ({ op: s.op, params: s.params })));
  redoSteps = []; // receta aplicada → avance del pipeline
  updateUndoRedoButtons(true, false);
  renderPipeline();
  loadStats();   // refrescar diagnóstico en segundo plano
  loadCorrelations(); // heatmap de correlaciones al día
  loadBenchmark(); // barra de benchmark al día
  loadLineage(); // refrescar linaje en segundo plano (F3.3)
  refreshValidation(); // revalidar reglas de esquema contra el nuevo df
  toast(t('Receta aplicada: {steps} paso(s)', { steps: data.applied }));
}

// ── Diff de paso — «¿Qué cambió este paso?» (roadmap) ─────────────────────
// Botón en cada tarjeta del pipeline → POST /step_diff {index} (solo
// lectura: compara history[index] contra history[index+1]) → resumen
// (formas, filas/columnas, celdas cambiadas) + muestra de hasta 20 celdas
// reales antes/después. Indexados por etiqueta de fila: un sort puro no
// cuenta como cambio de valores.

function closeStepDiff() {
  const overlay = document.getElementById('stepdiff-overlay');
  if (overlay) overlay.classList.remove('open');
}

async function openStepDiff(index) {
  const overlay = document.getElementById('stepdiff-overlay');
  document.getElementById('sd-step-badge').textContent = t('Paso {n}', { n: index + 1 });
  document.getElementById('sd-op').textContent = '…';
  document.getElementById('sd-params').textContent = '';
  ['sd-shape', 'sd-rows', 'sd-cols-sum', 'sd-changed'].forEach(id => {
    document.getElementById(id).textContent = '…';
  });
  document.getElementById('sd-cols-wrap').innerHTML = '';
  document.getElementById('sd-sample-body').innerHTML = '';
  document.getElementById('sd-sample-title').textContent = t('Celdas cambiadas');
  setSdStatus('');
  overlay.classList.add('open');

  try {
    const res = await fetch('/step_diff', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ index })
    });
    const d = await res.json();
    if (!res.ok || d.error) {
      closeStepDiff();
      toast(d.error || t('Error al calcular el diff'), 'error');
      return;
    }
    renderStepDiff(d);
  } catch (e) {
    closeStepDiff();
    toast(t('Error al calcular el diff'), 'error');
  }
}

function setSdStatus(text, kind) {
  const el = document.getElementById('sd-status');
  el.textContent = text || '';
  el.className = 'sd-status' + (kind ? ' ' + kind : '');
}

function renderStepDiff(d) {
  document.getElementById('sd-op').textContent = d.op.replace(/_/g, ' ');
  const params = Object.entries(d.params || {})
    .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`)
    .join(' · ');
  document.getElementById('sd-params').textContent = params;

  // ── Chips de resumen
  const [br, bc] = d.before_shape, [ar, ac] = d.after_shape;
  document.getElementById('sd-shape').textContent = `${br}×${bc} → ${ar}×${ac}`;

  const rowsEl = document.getElementById('sd-rows');
  if (!d.aligned) {
    rowsEl.textContent = '—';
  } else if (d.rows_removed || d.rows_added) {
    rowsEl.innerHTML = '';
    if (d.rows_removed) rowsEl.appendChild(sdDelta(`−${d.rows_removed}`, 'sd-neg'));
    if (d.rows_added) rowsEl.appendChild(sdDelta(`+${d.rows_added}`, 'sd-pos'));
  } else if (d.reordered) {
    rowsEl.textContent = t('reordenadas');
    rowsEl.classList.add('sd-warn');
  } else {
    rowsEl.textContent = t('iguales');
  }

  const colsEl = document.getElementById('sd-cols-sum');
  colsEl.innerHTML = '';
  if (d.columns_removed.length) colsEl.appendChild(sdDelta(`−${d.columns_removed.join(', ')}`, 'sd-neg'));
  if (d.columns_added.length) colsEl.appendChild(sdDelta(`+${d.columns_added.join(', ')}`, 'sd-pos'));
  if (!colsEl.children.length) colsEl.textContent = t('iguales');

  document.getElementById('sd-changed').textContent =
    d.changed_cells === null ? t('no comparable') : String(d.changed_cells);

  // ── Deltas por columna (solo las que cambiaron)
  const wrap = document.getElementById('sd-cols-wrap');
  wrap.innerHTML = '';
  if (d.columns.length) {
    const list = document.createElement('div');
    list.className = 'sd-cols-list';
    list.setAttribute('role', 'list');
    d.columns.forEach(c => {
      const item = document.createElement('div');
      item.className = 'sd-col-item';
      item.setAttribute('role', 'listitem');
      const bits = [];
      bits.push(`<span class="sd-col-name">${escapeHtml(c.column)}</span>`);
      if (c.dtype_before !== c.dtype_after) {
        bits.push(`<span class="sd-tag sd-tag-type">${escapeHtml(c.dtype_before)} → ${escapeHtml(c.dtype_after)}</span>`);
      }
      if (c.nulls_before !== c.nulls_after) {
        bits.push(`<span class="sd-tag ${c.nulls_after < c.nulls_before ? 'sd-pos' : 'sd-neg'}">${escapeHtml(t('nulos {a} → {b}', { a: c.nulls_before, b: c.nulls_after }))}</span>`);
      }
      if (c.unique_before !== c.unique_after) {
        bits.push(`<span class="sd-tag">${escapeHtml(t('únicos {a} → {b}', { a: c.unique_before, b: c.unique_after }))}</span>`);
      }
      if (c.changed) bits.push(`<span class="sd-tag sd-tag-cells">${c.changed} celda(s)</span>`);
      item.innerHTML = bits.join('');
      list.appendChild(item);
    });
    wrap.appendChild(list);
  }
  if (d.columns_unchanged) {
    const more = document.createElement('div');
    more.className = 'sd-unchanged';
    more.textContent = t('{n} columna(s) sin cambios', { n: d.columns_unchanged });
    wrap.appendChild(more);
  }

  // ── Muestra de celdas
  const body = document.getElementById('sd-sample-body');
  body.innerHTML = '';
  const title = document.getElementById('sd-sample-title');
  if (!d.sample.length) {
    title.textContent = d.changed_cells === null
      ? t('Celdas cambiadas — no comparable (índice duplicado)')
      : t('Sin cambios de valores en las filas comunes');
    document.getElementById('sd-sample').style.display = 'none';
  } else {
    title.textContent = d.sample_truncated
      ? t('Celdas cambiadas (primeras {n} de {total})', { n: d.sample.length, total: d.changed_cells })
      : t('Celdas cambiadas ({n})', { n: d.sample.length });
    document.getElementById('sd-sample').style.display = '';
    d.sample.forEach(s => {
      const row = document.createElement('div');
      row.className = 'sd-sample-row';
      row.setAttribute('role', 'row');
      row.innerHTML =
        `<span class="sd-mono sd-dim" role="cell">${escapeHtml(String(s.row))}</span>`
        + `<span class="sd-mono" role="cell">${escapeHtml(s.column)}</span>`
        + `<span class="sd-mono sd-before" role="cell">${sdCellValue(s.before)}</span>`
        + `<span class="sd-mono sd-after" role="cell">${sdCellValue(s.after)}</span>`;
      body.appendChild(row);
    });
  }

  setSdStatus(t('Solo lectura — no modifica tus datos'));
}

function sdDelta(text, cls) {
  const s = document.createElement('span');
  s.className = 'sd-delta ' + cls;
  s.textContent = text;
  return s;
}

// Celda para la tabla antes/después: null → etiqueta tenue, resto escapado
function sdCellValue(v) {
  if (v === null) return '<span class="sd-nullcell">' + t('null') + '</span>';
  return escapeHtml(String(v));
}

// ── Receta desde CSV (F3.4) ────────────────────────────────────────────
// La heurística csvToRecipe() (grid.js) PROPONE pasos a partir del CSV
// elegido; aquí se listan en un modal de preview y SOLO «Aplicar» los
// ejecuta — vía el ExecutePipelineModal (F3.5), así que también pasan por
// el dry-run del servidor antes de tocarse un dato.
let crRecipe = null; // receta propuesta (null al cerrar)

// Mismas ops que la heurística puede proponer (todas del registro OPS)
const CR_STEP_LABELS = {
  trim: t('Quitar espacios'),
  drop_nulls: t('Eliminar filas con nulos'),
  change_type: t('Cambio de tipo'),
  drop_duplicates: t('Quitar duplicados'),
};

async function openCsvRecipe(input) {
  const file = input.files && input.files[0];
  input.value = ''; // permitir volver a elegir el mismo archivo
  if (!file) return;
  const name = file.name.toLowerCase();
  // A propósito NO usa CATFLIP_FORMATS: esta receta se deduce de texto
  // delimitado y solo tiene sentido para .csv/.tsv (aquí el separador se
  // adivina; un Excel/Parquet no aporta esa información).
  if (!name.endsWith('.csv') && !name.endsWith('.tsv')) {
    toast(t('La receta desde CSV solo acepta archivos .csv o .tsv'), 'error');
    return;
  }
  if (!currentColumns.length) {
    toast(t('Carga un archivo antes de generar una receta desde CSV'), 'info');
    return;
  }

  let text;
  try {
    text = await file.text();
  } catch (e) {
    toast(t('No se pudo leer el archivo'), 'error');
    return;
  }
  const result = csvToRecipe(text);
  if (result.error) { toast(result.error, 'error'); return; }

  crRecipe = { version: 1, steps: result.steps };
  document.getElementById('cr-file').textContent = file.name;
  document.getElementById('cr-file').title = file.name;
  renderCsvRecipeSteps(result);
  document.getElementById('csvrecipe-overlay').classList.add('open');
}

function renderCsvRecipeSteps(result) {
  const list = document.getElementById('cr-steps');
  const warningsEl = document.getElementById('cr-warnings');
  const applyBtn = document.getElementById('cr-apply');
  const n = result.steps.length;

  document.getElementById('cr-steps-count').textContent =
    n === 0 ? t('Sin pasos') : (n === 1 ? t('1 paso propuesto') : t('{n} pasos propuestos', { n }));

  if (n === 0) {
    list.innerHTML = '<div class="cr-empty">' + t('Sin cambios sugeridos: el CSV parece limpio.') + '</div>';
  } else {
    list.innerHTML = result.steps.map((s, i) => {
      const label = CR_STEP_LABELS[s.op] || s.op;
      const params = Object.entries(s.params || {}).map(([k, v]) => {
        const val = Array.isArray(v) ? v.join(', ') : v;
        return escapeHtml(k) + '=' + escapeHtml(String(val));
      }).join(' ');
      return '<div class="cr-step" role="listitem">'
        + '<span class="cr-step-num">' + (i + 1) + '</span>'
        + '<span class="cr-step-op">' + escapeHtml(label)
        + ' <span class="cr-step-registry">(' + escapeHtml(s.op) + ')</span></span>'
        + '<span class="cr-step-params">' + params + '</span>'
        + '</div>';
    }).join('');
  }

  warningsEl.innerHTML = (result.warnings || [])
    .map(w => '<div class="cr-warn">' + escapeHtml(w) + '</div>').join('');
  applyBtn.disabled = n === 0;
  document.getElementById('cr-status').textContent =
    t('Solo una propuesta — nada se aplica hasta que confirmes');
}

function applyCsvRecipe() {
  const recipe = crRecipe;
  closeCsvRecipe();
  if (!recipe || !recipe.steps.length) return;
  // Reutiliza el ExecutePipelineModal: dry-run en servidor + barra de
  // progreso; /apply_recipe SOLO al 100% (cancelar = cero cambios)
  openExecPipeline(recipe, 'receta_desde_csv.catrecipe');
}

function closeCsvRecipe() {
  crRecipe = null;
  const overlay = document.getElementById('csvrecipe-overlay');
  if (overlay) overlay.classList.remove('open');
}

// ── Conectores (Destinos demo y reales) ──────────────────────────────────
// Snowflake y Webhook REST son SIMULACIONES de UI (F3.4 spec: "solo UI,
// sin integración real"): esas entradas NO hacen fetch ni tocan la red en
// ningún punto — sirven para ensayar la configuración y ver el paquete
// que se «enviaría», con aviso de modo demo permanente. Las entradas con
// `real: true` (Postgres, S3, BigQuery) SÍ hablan con el servidor.
const CONNECTORS = {
  snowflake: {
    name: 'Snowflake',
    fields: [
      { id: 'sf-account', label: t('Cuenta'), placeholder: 'xy12345.es-east-1', required: true },
      { id: 'sf-db', label: t('Base de datos'), placeholder: 'ANALYTICS_DB', required: true },
      { id: 'sf-schema', label: t('Esquema'), placeholder: 'PUBLIC', required: true },
      { id: 'sf-table', label: t('Tabla destino'), placeholder: t('EMPLEADOS_LIMPIOS'), required: true },
      { id: 'sf-format', label: t('Formato del paquete'), type: 'select', options: ['CSV', 'JSON Records'] },
    ],
  },
  webhook: {
    name: t('Webhook REST'),
    fields: [
      { id: 'wh-url', label: t('URL del endpoint'), placeholder: t('https://api.tuservicio.com/datos'), required: true, type: 'url' },
      { id: 'wh-method', label: t('Método'), type: 'select', options: ['POST', 'PUT'] },
      { id: 'wh-secret', label: t('Cabecera de autenticación (opcional)'), placeholder: t('Bearer …'), type: 'password' },
      { id: 'wh-format', label: t('Formato del cuerpo'), type: 'select', options: ['JSON Records', 'CSV'] },
    ],
  },
  // Conector REAL: `real` cambia el modal a modo conexión — badge,
  // aviso, botón «Probar conexión» y envío a /connectors/postgres/* en vez
  // de la simulación animada; libre para todos, sin licencia.
  postgres: {
    name: 'PostgreSQL',
    real: true,
    badge: 'REAL',
    warn: t('Conexión real: al exportar, el dataset completo viajará al servidor que indiques. comprueba host, esquema y tabla — con «Reemplazar» la tabla destino se reescribe.'),
    fields: [
      { id: 'pg-host', label: t('Host'), placeholder: '127.0.0.1', required: true },
      { id: 'pg-port', label: t('Puerto'), placeholder: '5432' },
      { id: 'pg-dbname', label: t('Base de datos'), placeholder: 'analytics', required: true },
      { id: 'pg-user', label: t('Usuario'), placeholder: 'postgres', required: true },
      { id: 'pg-password', label: t('Contraseña'), type: 'password', placeholder: t('opcional si tu entorno la maneja') },
      { id: 'pg-schema', label: t('Esquema'), placeholder: 'public' },
      { id: 'pg-table', label: t('Tabla destino'), placeholder: t('empleados_limpios'), required: true },
      { id: 'pg-mode', label: t('Si la tabla existe'), type: 'select', options: [
        { value: 'replace', label: t('Reemplazar tabla') },
        { value: 'append', label: t('Añadir filas') },
      ] },
    ],
  },
  // Conector REAL: S3 — sube el dataset completo como CSV al
  // bucket. Credenciales vacías ⇒ cadena por defecto de AWS (env/perfil).
  // Libre para todos, sin licencia.
  s3: {
    name: t('Amazon S3'),
    real: true,
    badge: 'REAL',
    action: t('Subir a S3'),
    warn: t('Conexión real: al exportar, el dataset completo se subirá como CSV al bucket que indiques. comprueba bucket, región y ruta — con «Sobrescribir» el objeto existente se reemplaza.'),
    fields: [
      { id: 's3-bucket', label: t('Bucket'), placeholder: t('mi-bucket-datos'), required: true },
      { id: 's3-region', label: t('Región'), placeholder: 'eu-west-1', required: true },
      { id: 's3-endpoint', label: t('Endpoint (opcional · MinIO/R2)'), placeholder: 'https://s3.eu-west-1.amazonaws.com' },
      { id: 's3-key-id', label: t('Access key ID (opcional)'), placeholder: t('vacío = cadena por defecto de AWS') },
      { id: 's3-secret', label: t('Secret access key'), type: 'password', placeholder: t('vacío = cadena por defecto de AWS') },
      { id: 's3-prefix', label: t('Prefijo (carpeta)'), placeholder: t('etl/limpios') },
      { id: 's3-key', label: t('Ruta destino'), placeholder: t('empleados_limpios.csv'), required: true },
      { id: 's3-mode', label: t('Si el objeto existe'), type: 'select', options: [
        { value: 'overwrite', label: t('Sobrescribir objeto') },
        { value: 'fail', label: t('Fallar si existe') },
      ] },
    ],
  },
  // Conector REAL: BigQuery — carga el dataset completo en
  // `<dataset>.<tabla>` (WRITE_TRUNCATE / WRITE_APPEND con autodetect).
  // Credencial vacía ⇒ cadena por defecto del SDK (Application Default
  // Credentials: env, gcloud o la instancia). Gated también en el
  // servidor, libre para todos.
  bigquery: {
    name: t('Google BigQuery'),
    real: true,
    badge: 'REAL',
    action: t('Exportar a tabla'),
    warn: t('Conexión real: al exportar, el dataset completo se cargará en la tabla que indiques. comprueba proyecto, dataset y tabla — con «Reemplazar» la tabla destino se reescribe.'),
    fields: [
      { id: 'bq-project', label: t('Proyecto'), placeholder: t('mi-proyecto-42'), required: true },
      { id: 'bq-dataset', label: t('Dataset'), placeholder: 'analytics', required: true },
      { id: 'bq-table', label: t('Tabla destino'), placeholder: t('empleados_limpios'), required: true },
      { id: 'bq-creds', label: t('Cuenta de servicio (JSON, opcional)'), type: 'password', placeholder: t('vacío = credenciales del entorno (ADC)') },
      { id: 'bq-location', label: t('Ubicación (opcional)'), placeholder: t('US, EU…') },
      { id: 'bq-mode', label: t('Si la tabla existe'), type: 'select', options: [
        { value: 'replace', label: t('Reemplazar tabla') },
        { value: 'append', label: t('Añadir filas') },
      ] },
    ],
  },
  // ── Conectores de ENTRADA (solo lectura) ──────────────────────────────
  postgres_import: {
    name: t('PostgreSQL (origen)'),
    real: true,
    import: true,
    badge: t('REAL · SOLO LECTURA'),
    action: t('Importar a Cat_flip'),
    warn: t('Conexión real de solo lectura: se ejecuta un SELECT con límite sobre la tabla origen y la sesión de Postgres se abre en modo read only. Usa un usuario con permisos de solo lectura.'),
    fields: [
      { id: 'pg-host', label: t('Host'), placeholder: '127.0.0.1', required: true },
      { id: 'pg-port', label: t('Puerto'), placeholder: '5432' },
      { id: 'pg-dbname', label: t('Base de datos'), placeholder: 'analytics', required: true },
      { id: 'pg-user', label: t('Usuario (solo lectura)'), placeholder: t('lector'), required: true },
      { id: 'pg-password', label: t('Contraseña'), type: 'password', placeholder: t('opcional si tu entorno la maneja') },
      { id: 'pg-schema', label: t('Esquema'), placeholder: 'public' },
      { id: 'pg-table', label: t('Tabla origen'), placeholder: t('empleados'), required: true },
      { id: 'pg-limit', label: t('Límite de filas (1–100000)'), type: 'number', default: '1000', min: 1, max: 100000, required: true },
    ],
  },
  s3_import: {
    name: t('Amazon S3 (origen)'),
    real: true,
    import: true,
    badge: t('REAL · SOLO LECTURA'),
    action: t('Importar a Cat_flip'),
    warn: t('Conexión real de solo lectura: solo se descarga el objeto (GetObject); nunca se escribe en el bucket. Usa credenciales IAM con permiso s3:GetObject. Formatos: .csv, .tsv, .json y .parquet.'),
    fields: [
      { id: 's3-bucket', label: t('Bucket'), placeholder: t('mi-bucket-datos'), required: true },
      { id: 's3-region', label: t('Región'), placeholder: 'eu-west-1', required: true },
      { id: 's3-endpoint', label: t('Endpoint (opcional · MinIO/R2)'), placeholder: 'https://s3.eu-west-1.amazonaws.com' },
      { id: 's3-key-id', label: t('Access key ID (opcional)'), placeholder: t('vacío = cadena por defecto de AWS') },
      { id: 's3-secret', label: t('Secret access key'), type: 'password', placeholder: t('vacío = cadena por defecto de AWS') },
      { id: 's3-prefix', label: t('Prefijo (carpeta)'), placeholder: t('etl/datos') },
      { id: 's3-key', label: t('Ruta del objeto'), placeholder: t('empleados.csv'), required: true },
      { id: 's3-limit', label: t('Límite de filas (1–100000)'), type: 'number', default: '1000', min: 1, max: 100000, required: true },
    ],
  },
  bigquery_import: {
    name: t('Google BigQuery (origen)'),
    real: true,
    import: true,
    badge: t('REAL · SOLO LECTURA'),
    action: t('Importar a Cat_flip'),
    warn: t('Conexión real de solo lectura: se ejecuta un SELECT limitado; no se carga ni modifica ninguna tabla. Usa una cuenta de servicio con el rol BigQuery Data Viewer (no Editor).'),
    fields: [
      { id: 'bq-project', label: t('Proyecto'), placeholder: t('mi-proyecto-42'), required: true },
      { id: 'bq-dataset', label: t('Dataset'), placeholder: 'analytics', required: true },
      { id: 'bq-table', label: t('Tabla origen'), placeholder: t('empleados'), required: true },
      { id: 'bq-creds', label: t('Cuenta de servicio (JSON, opcional)'), type: 'password', placeholder: t('vacío = credenciales del entorno (ADC)') },
      { id: 'bq-location', label: t('Ubicación (opcional)'), placeholder: t('US, EU…') },
      { id: 'bq-limit', label: t('Límite de filas (1–100000)'), type: 'number', default: '1000', min: 1, max: 100000, required: true },
    ],
  },
};

let cnKind = null;    // conector abierto (para saber qué validar)
let cnTimer = null;   // animación de la consola

function openConnector(kind) {
  const cfg = CONNECTORS[kind];
  if (!cfg) return;
  if (!cfg.import && !currentColumns.length) {
    toast(t('Carga un archivo antes de usar un destino'), 'info');
    return;
  }
  clearTimeout(cnTimer);
  cnKind = kind;

  document.getElementById('cn-name').textContent = cfg.name;
  document.getElementById('cn-form').innerHTML = cfg.fields.map(f => {
    let input;
    if (f.type === 'select') {
      input = `<select id="${f.id}">` + f.options.map(o => {
        const value = typeof o === 'string' ? o : o.value;
        const label = typeof o === 'string' ? t(o) : o.label;
        return `<option value="${escapeHtml(value)}">${escapeHtml(label)}</option>`;
      }).join('') + '</select>';
    } else {
      const extra = (f.default !== undefined ? ` value="${escapeHtml(String(f.default))}"` : '')
        + (f.min !== undefined ? ` min="${f.min}"` : '')
        + (f.max !== undefined ? ` max="${f.max}"` : '');
      input = `<input type="${f.type || 'text'}" id="${f.id}" placeholder="${escapeHtml(f.placeholder || '')}"${extra}${f.required ? ' data-required="1"' : ''}>`;
    }
    return `<label class="cn-field"><span>${escapeHtml(f.label)}</span>${input}</label>`;
  }).join('');

  // El modal es compartido: los mocks conservan el marco DEMO y el conector
  // real cambia badge, aviso, botón principal y muestra «Probar conexión».
  document.getElementById('cn-badge').textContent = cfg.badge || 'DEMO';
  document.getElementById('cn-warn').textContent = cfg.warn ||
    t('Conector de demostración: la simulación no contacta con ningún servicio y tus datos nunca salen de tu equipo.');
  document.getElementById('cn-console').innerHTML = '';
  document.getElementById('cn-status').textContent = cfg.real
    ? (cfg.import
      ? t('Conexión real de solo lectura — nada se modifica en el origen')
      : t('Conexión real — nada se envía hasta que pulses {action}', { action: cfg.action || t('Exportar') }))
    : t('Modo demo — nada sale de tu equipo');
  const send = document.getElementById('cn-send');
  send.disabled = false;
  send.querySelector('span').textContent = cfg.real ? (cfg.action || t('Exportar a tabla')) : t('Simular envío');
  document.getElementById('cn-test').hidden = !cfg.real;
  document.getElementById('connector-overlay').classList.add('open');
  const first = document.querySelector('#cn-form input');
  if (first) first.focus();
}

function closeConnector() {
  clearTimeout(cnTimer);
  cnKind = null;
  const overlay = document.getElementById('connector-overlay');
  if (overlay) overlay.classList.remove('open');
}

function cnLog(text, cls) {
  const box = document.getElementById('cn-console');
  const line = document.createElement('div');
  line.className = 'cn-line' + (cls ? ' ' + cls : '');
  line.textContent = text;  // contenido controlado por la app, sin HTML
  box.appendChild(line);
  box.scrollTop = box.scrollHeight;
}

async function sendConnector() {
  const cfg = CONNECTORS[cnKind];
  if (!cfg) return;

  // Validación de campos obligatorios (mismo estilo que los modales de ops)
  const required = [...document.querySelectorAll('#cn-form [data-required]')];
  const missing = required.filter(el => !el.value.trim());
  if (missing.length) {
    toast(t('Completa los campos obligatorios del conector'), 'error');
    missing[0].focus();
    return;
  }
  // El webhook exige una URL http(s) creíble
  const urlEl = document.getElementById('wh-url');
  if (urlEl && !/^https?:\/\/\S+$/i.test(urlEl.value.trim())) {
    toast(t('La URL del webhook debe empezar por http:// o https://'), 'error');
    urlEl.focus();
    return;
  }

  // Conector real: la exportación/importación va al servidor (libre, sin licencia)
  if (cnKind === 'postgres') return sendPostgres();
  if (cnKind === 's3') return sendS3();
  if (cnKind === 'bigquery') return sendBigQuery();
  if (cnKind === 'postgres_import') return sendImport('postgres');
  if (cnKind === 's3_import') return sendImport('s3');
  if (cnKind === 'bigquery_import') return sendImport('bigquery');

  // Destinos demo: misma compuerta de calidad que los reales (sin red)
  try {
    const res = await fetch('/schema_validate');
    const gate = await res.json();
    if (!gate.error && gate.total > 0) {
      showQualityGate(gate, t('Simular envío de todos modos'), sendDemoConnector);
      return;
    }
  } catch (e) { /* sin validación accesible: la simulación sigue */ }
  sendDemoConnector();
}

// Simulación animada — NUNCA se abre ninguna conexión (modo demo)
function sendDemoConnector() {
  const cfg = CONNECTORS[cnKind];
  if (!cfg) return;
  const rows = currentRawData ? currentRawData.shape[0] : 0;
  const fmtEl = document.querySelector('#cn-form select');
  const fmt = fmtEl ? fmtEl.value : 'JSON Records';
  const kb = Math.max(1, Math.round(rows * Math.max(1, currentColumns.length) * 0.08));
  const lines = [
    `$ catflip send --to ${cnKind} --demo`,
    t('Validando configuración… OK'),
    t('Serializando {rows} fila(s) × {cols} columna(s)…', { rows, cols: currentColumns.length }),
    t('Paquete preparado ({fmt}, ~{kb} KB)', { fmt, kb }),
    t('✔ Simulación completada — no se envió nada (modo demo)'),
  ];

  const send = document.getElementById('cn-send');
  send.disabled = true;
  document.getElementById('cn-console').innerHTML = '';
  document.getElementById('cn-status').textContent = t('Simulando…');

  let i = 0;
  const step = () => {
    const last = i === lines.length - 1;
    cnLog(lines[i], i === 0 ? 'cn-cmd' : last ? 'cn-ok' : 'cn-dim');
    i++;
    if (i < lines.length) {
      cnTimer = setTimeout(step, 240);
    } else {
      document.getElementById('cn-status').textContent = t('Simulación completada (sin envío real)');
      send.querySelector('span').textContent = t('Simulado ✓');
      toast(t('Simulación completada en {name} — sin envío real (modo demo)', { name: cfg.name }), 'info');
    }
  };
  cnTimer = setTimeout(step, 120);
}

// ── Conectores REALES: Postgres, S3 y BigQuery ─────────────────────
// A diferencia de los mocks de arriba, estos botones SÍ hablan con el
// servidor: POST /connectors/{postgres,s3,bigquery}/{test,export}, libres
// para todos. La lógica (SQL/quoting, claves S3, jobs de
// BigQuery, drivers opcionales) vive en `connectors.py`; aquí solo se
// recogen los campos y se pinta la consola. `cnLog` usa textContent, así
// que los valores del usuario nunca se interpretan como HTML.

function pgField(id, fallback) {
  const el = document.getElementById(id);
  const value = el ? String(el.value).trim() : '';
  return value || fallback || '';
}

function pgPayload() {
  const mode = document.getElementById('pg-mode');
  return {
    host: pgField('pg-host'),
    port: pgField('pg-port'),
    dbname: pgField('pg-dbname'),
    user: pgField('pg-user'),
    password: pgField('pg-password'),
    schema: pgField('pg-schema', 'public'),
    table: pgField('pg-table'),
    mode: mode ? mode.value : 'replace',
  };
}

async function cnPost(path, payload) {
  const res = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(data.error || t('El servidor respondió {status}', { status: res.status }));
    if (data.code === 'quality_gate') err.quality = data;
    throw err;
  }
  return data;
}

// Payload del conector abierto (el mismo dispatch que sendConnector).
function importLimit(id) {
  const raw = pgField(id, '1000');
  return /^\d+$/.test(raw) ? Number(raw) : raw;
}

function pgImportPayload() {
  return {
    host: pgField('pg-host'),
    port: pgField('pg-port'),
    dbname: pgField('pg-dbname'),
    user: pgField('pg-user'),
    password: pgField('pg-password'),
    schema: pgField('pg-schema', 'public'),
    table: pgField('pg-table'),
    limit: importLimit('pg-limit'),
  };
}

function s3ImportPayload() {
  return {
    bucket: pgField('s3-bucket'),
    region: pgField('s3-region'),
    endpoint_url: pgField('s3-endpoint'),
    aws_access_key_id: pgField('s3-key-id'),
    aws_secret_access_key: pgField('s3-secret'),
    prefix: pgField('s3-prefix'),
    key: pgField('s3-key'),
    limit: importLimit('s3-limit'),
  };
}

function bqImportPayload() {
  return {
    project: pgField('bq-project'),
    dataset: pgField('bq-dataset'),
    table: pgField('bq-table'),
    credentials: pgField('bq-creds'),
    location: pgField('bq-location'),
    limit: importLimit('bq-limit'),
  };
}

function cnPayload() {
  if (cnKind === 's3') return s3Payload();
  if (cnKind === 's3_import') return s3ImportPayload();
  if (cnKind === 'bigquery') return bqPayload();
  if (cnKind === 'bigquery_import') return bqImportPayload();
  if (cnKind === 'postgres_import') return pgImportPayload();
  return pgPayload();
}

async function testConnector() {
  const btn = document.getElementById('cn-test');
  const payload = cnPayload();
  btn.disabled = true;
  const base = cnKind.replace('_import', '');
  if (base === 's3') {
    cnLog(`$ catflip probe --to s3 --bucket ${payload.bucket}`, 'cn-cmd');
    cnLog(t('Comprobando acceso a {bucket} ({region})…', { bucket: payload.bucket, region: payload.region }), 'cn-dim');
  } else if (base === 'bigquery') {
    cnLog(`$ catflip probe --to bigquery --project ${payload.project}`, 'cn-cmd');
    cnLog(t('Consultando el proyecto {project}…', { project: payload.project }), 'cn-dim');
  } else {
    cnLog(`$ catflip probe --to postgres --host ${payload.host}:${payload.port}`, 'cn-cmd');
    cnLog(t('Conectando a {host}:{port}/{dbname}…', { host: payload.host, port: payload.port, dbname: payload.dbname }), 'cn-dim');
  }
  try {
    const data = await cnPost(`/connectors/${base}/test`, payload);
    if (base === 's3') {
      cnLog(t('✔ Conexión correcta — {bucket} en {region}', { bucket: data.bucket, region: data.region }), 'cn-ok');
      toast(t('Conexión a S3 verificada'), 'success');
    } else if (base === 'bigquery') {
      cnLog(t('✔ Conexión correcta — {project} ({driver})', { project: data.project, driver: data.driver }), 'cn-ok');
      toast(t('Conexión a BigQuery verificada'), 'success');
    } else {
      cnLog(t('✔ Conexión correcta — {version}', { version: data.version }), 'cn-ok');
      toast(t('Conexión a Postgres verificada'), 'success');
    }
  } catch (e) {
    cnLog(`✘ ${e.message}`, 'cn-err');
    toast(e.message, 'error');
  } finally {
    btn.disabled = false;
  }
}

async function sendPostgres(force) {
  const payload = { ...pgPayload(), force: force === true };
  const send = document.getElementById('cn-send');
  const rows = currentRawData ? currentRawData.shape[0] : 0;
  send.disabled = true;
  document.getElementById('cn-console').innerHTML = '';
  document.getElementById('cn-status').textContent = t('Exportando…');
  cnLog(`$ catflip send --to postgres --table ${payload.schema}.${payload.table}`, 'cn-cmd');
  cnLog(t('Conectando a {host}:{port}/{dbname}…', { host: payload.host, port: payload.port, dbname: payload.dbname }), 'cn-dim');
  cnLog(t('Serializando {rows} fila(s) × {cols} columna(s)…', { rows, cols: currentColumns.length }), 'cn-dim');
  try {
    const data = await cnPost('/connectors/postgres/export', payload);
    const modo = data.mode === 'replace' ? t('tabla reemplazada') : t('filas añadidas');
    if (data.quality_override) cnLog(t('⚠ Exportación forzada con violaciones de calidad'), 'cn-err');
    cnLog(t('✔ {rows} fila(s) escritas en {schema}.{table} ({modo})', { rows: data.rows, schema: data.schema, table: data.table, modo }), 'cn-ok');
    document.getElementById('cn-status').textContent = data.quality_override
      ? t('Exportación completada con aviso de calidad') : t('Exportación completada');
    toast(t('Exportadas {rows} filas a {schema}.{table}', { rows: data.rows, schema: data.schema, table: data.table }), 'success');
  } catch (e) {
    cnLog(`✘ ${e.message}`, 'cn-err');
    if (e.quality) {
      logQualityGate(e.quality);
      document.getElementById('cn-status').textContent = t('Bloqueado por la compuerta de calidad');
      showQualityGate(e.quality, t('Enviar de todos modos'), () => sendPostgres(true));
      return;
    }
    document.getElementById('cn-status').textContent = t('La exportación ha fallado');
    toast(e.message, 'error');
  } finally {
    send.disabled = false;
  }
}

// ── Conector REAL de S3 ───────────────────────────────────────────
// `s3Payload` recoge los campos del modal y `sendS3` sube el dataset como
// CSV a s3://bucket/<prefijo>/<ruta>. El SDK (boto3), la validación de la
// clave y el enmascarado de credenciales viven en `connectors.py`.

function s3Payload() {
  const mode = document.getElementById('s3-mode');
  return {
    bucket: pgField('s3-bucket'),
    region: pgField('s3-region'),
    endpoint_url: pgField('s3-endpoint'),
    aws_access_key_id: pgField('s3-key-id'),
    aws_secret_access_key: pgField('s3-secret'),
    prefix: pgField('s3-prefix'),
    key: pgField('s3-key'),
    mode: mode ? mode.value : 'overwrite',
  };
}

async function sendS3(force) {
  const payload = { ...s3Payload(), force: force === true };
  const send = document.getElementById('cn-send');
  const rows = currentRawData ? currentRawData.shape[0] : 0;
  send.disabled = true;
  document.getElementById('cn-console').innerHTML = '';
  document.getElementById('cn-status').textContent = t('Exportando…');
  const dest = payload.prefix ? `${payload.prefix}/${payload.key}` : payload.key;
  cnLog(`$ catflip send --to s3 --bucket ${payload.bucket} --key ${dest}`, 'cn-cmd');
  const endpointPart = payload.endpoint_url ? t(' · endpoint {url}', { url: payload.endpoint_url }) : '';
  cnLog(t('Región {region}{endpoint}…', { region: payload.region, endpoint: endpointPart }), 'cn-dim');
  cnLog(t('Serializando {rows} fila(s) × {cols} columna(s) a CSV…', { rows, cols: currentColumns.length }), 'cn-dim');
  try {
    const data = await cnPost('/connectors/s3/export', payload);
    const modo = data.mode === 'overwrite' ? t('objeto sobrescrito') : t('objeto nuevo sin sobrescribir');
    if (data.quality_override) cnLog(t('⚠ Exportación forzada con violaciones de calidad'), 'cn-err');
    cnLog(t('✔ {rows} fila(s) · {bytes} bytes subidos a s3://{bucket}/{key} ({modo})', { rows: data.rows, bytes: data.bytes, bucket: data.bucket, key: data.key, modo }), 'cn-ok');
    document.getElementById('cn-status').textContent = data.quality_override
      ? t('Exportación completada con aviso de calidad') : t('Exportación completada');
    toast(t('Exportadas {rows} filas a s3://{bucket}/{key}', { rows: data.rows, bucket: data.bucket, key: data.key }), 'success');
  } catch (e) {
    cnLog(`✘ ${e.message}`, 'cn-err');
    if (e.quality) {
      logQualityGate(e.quality);
      document.getElementById('cn-status').textContent = t('Bloqueado por la compuerta de calidad');
      showQualityGate(e.quality, t('Enviar de todos modos'), () => sendS3(true));
      return;
    }
    document.getElementById('cn-status').textContent = t('La exportación ha fallado');
    toast(e.message, 'error');
  } finally {
    send.disabled = false;
  }
}

// ── Conector REAL de BigQuery ──────────────────────────────────────
// `bqPayload` recoge los campos del modal y `sendBigQuery` carga el
// dataset completo en `<dataset>.<tabla>` con WRITE_TRUNCATE (Reemplazar)
// o WRITE_APPEND (Añadir filas). El SDK (google-cloud-bigquery), la
// validación de dataset/tabla y el enmascado de la clave privada viven en
// `connectors.py`; la credencial opcional NUNCA se muestra ni se registra
// en la consola.

function bqPayload() {
  const mode = document.getElementById('bq-mode');
  return {
    project: pgField('bq-project'),
    dataset: pgField('bq-dataset'),
    table: pgField('bq-table'),
    credentials: pgField('bq-creds'),
    location: pgField('bq-location'),
    mode: mode ? mode.value : 'replace',
  };
}

async function sendBigQuery(force) {
  const payload = { ...bqPayload(), force: force === true };
  const send = document.getElementById('cn-send');
  const rows = currentRawData ? currentRawData.shape[0] : 0;
  send.disabled = true;
  document.getElementById('cn-console').innerHTML = '';
  document.getElementById('cn-status').textContent = t('Exportando…');
  cnLog(`$ catflip send --to bigquery --table ${payload.dataset}.${payload.table}`, 'cn-cmd');
  const locPart = payload.location ? t(' · ubicación {loc}', { loc: payload.location }) : '';
  const adcPart = payload.credentials ? '' : t(' · credenciales del entorno (ADC)');
  cnLog(t('Proyecto {project}{location}{adc}…', { project: payload.project, location: locPart, adc: adcPart }), 'cn-dim');
  cnLog(t('Serializando {rows} fila(s) × {cols} columna(s)…', { rows, cols: currentColumns.length }), 'cn-dim');
  try {
    const data = await cnPost('/connectors/bigquery/export', payload);
    const modo = data.mode === 'replace' ? t('tabla reemplazada') : t('filas añadidas');
    if (data.quality_override) cnLog(t('⚠ Exportación forzada con violaciones de calidad'), 'cn-err');
    cnLog(t('✔ {rows} fila(s) cargadas en {dataset}.{table} ({modo})', { rows: data.rows, dataset: data.dataset, table: data.table, modo }), 'cn-ok');
    document.getElementById('cn-status').textContent = data.quality_override
      ? t('Exportación completada con aviso de calidad') : t('Exportación completada');
    toast(t('Exportadas {rows} filas a {dataset}.{table}', { rows: data.rows, dataset: data.dataset, table: data.table }), 'success');
  } catch (e) {
    cnLog(`✘ ${e.message}`, 'cn-err');
    if (e.quality) {
      logQualityGate(e.quality);
      document.getElementById('cn-status').textContent = t('Bloqueado por la compuerta de calidad');
      showQualityGate(e.quality, t('Enviar de todos modos'), () => sendBigQuery(true));
      return;
    }
    document.getElementById('cn-status').textContent = t('La exportación ha fallado');
    toast(e.message, 'error');
  } finally {
    send.disabled = false;
  }
}
// ── Conectores de ENTRADA (solo lectura) ───────────────────────────
// `sendImport` llama a POST /connectors/<base>/import con el mismo payload
// de conexión que «Probar conexión» más la tabla/clave y el límite de
// filas. El backend devuelve el dataset ya con la forma de /upload, así
// que handleUploadSuccess refresca grid, código, sugerencias y pipeline.
async function sendImport(base) {
  const payload = cnPayload();
  const send = document.getElementById('cn-send');
  send.disabled = true;
  document.getElementById('cn-console').innerHTML = '';
  document.getElementById('cn-status').textContent = t('Importando…');
  const limit = payload.limit || 1000;
  if (base === 'postgres') {
    cnLog(`$ catflip import --from postgres --table ${payload.schema}.${payload.table} --limit ${limit}`, 'cn-cmd');
    cnLog(t('Conectando a {host}:{port}/{dbname} (solo lectura)…', { host: payload.host, port: payload.port, dbname: payload.dbname }), 'cn-dim');
  } else if (base === 's3') {
    const obj = payload.prefix ? `${payload.prefix}/${payload.key}` : payload.key;
    cnLog(`$ catflip import --from s3 --bucket ${payload.bucket} --key ${obj} --limit ${limit}`, 'cn-cmd');
    cnLog(t('Descargando s3://{bucket}/{obj} (solo lectura)…', { bucket: payload.bucket, obj }), 'cn-dim');
  } else {
    cnLog(`$ catflip import --from bigquery --table ${payload.project}.${payload.dataset}.${payload.table} --limit ${limit}`, 'cn-cmd');
    cnLog(t('Consultando {project}.{dataset}.{table} (solo lectura)…', { project: payload.project, dataset: payload.dataset, table: payload.table }), 'cn-dim');
  }
  try {
    const data = await cnPost(`/connectors/${base}/import`, payload);
    handleUploadSuccess(data, data.name);
    cnLog(t('✔ {rows} fila(s) × {cols} columna(s) importadas desde {name}', { rows: data.rows, cols: data.columns, name: data.name }), 'cn-ok');
    if (data.truncated) {
      cnLog(t('⚠ Se alcanzó el límite de {limit} filas: el origen tiene más filas. Sube el límite si necesitas más.', { limit: data.limit }), 'cn-dim');
    }
    document.getElementById('cn-status').textContent = t('Importación completada');
    toast(t('Importadas {rows} filas desde {name}', { rows: data.rows, name: data.name }), 'success');
    if (data.truncated) toast(t('Límite de {limit} filas alcanzado: hay más filas en el origen', { limit: data.limit }), 'info');
  } catch (e) {
    cnLog(`✘ ${e.message}`, 'cn-err');
    document.getElementById('cn-status').textContent = t('La importación ha fallado');
    toast(e.message, 'error');
  } finally {
    send.disabled = false;
  }
}

// ── BIBLIOTECA LOCAL DE RECETAS — guardadas, recientes y plantillas ─────
// La biblioteca vive en el servidor local (GET/POST /recipes, PUT/DELETE
// /recipes/<id>, POST /recipes/use) y el archivo nunca sale del equipo.
let rlData = { recipes: [], recent: [], templates: [] };
let rlEditing = null;

function rlHasPipeline() {
  return typeof pipelineSteps !== 'undefined' && Array.isArray(pipelineSteps) && pipelineSteps.length > 0;
}

function rlUpdateSaveState() {
  const btn = document.getElementById('rl-save');
  const hint = document.getElementById('rl-save-hint');
  if (!btn || !hint) return;
  const n = rlHasPipeline() ? pipelineSteps.length : 0;
  btn.disabled = n === 0;
  hint.textContent = n > 0
    ? (n === 1 ? t('1 paso en el pipeline actual') : t('{n} pasos en el pipeline actual', { n }))
    : t('Carga un archivo y aplica pasos para guardar tu receta.');
}

function closeRecipeLibrary() {
  rlEditing = null;
  const overlay = document.getElementById('recipes-overlay');
  if (overlay) overlay.classList.remove('open');
}

function rlApplyLibrary(data) {
  rlData = {
    recipes: Array.isArray(data.recipes) ? data.recipes : [],
    recent: Array.isArray(data.recent) ? data.recent : [],
    templates: Array.isArray(data.templates) ? data.templates : [],
  };
  renderRecipeLibrary();
}

async function openRecipeLibrary() {
  const overlay = document.getElementById('recipes-overlay');
  if (!overlay) return;
  overlay.classList.add('open');
  rlUpdateSaveState();
  const status = document.getElementById('rl-status');
  if (status) status.textContent = t('Cargando biblioteca…');
  try {
    const res = await fetch('/recipes');
    const data = await res.json();
    if (!res.ok || data.error) {
      const msg = data.error || t('No se pudo leer la biblioteca');
      if (status) status.textContent = msg;
      toast(msg, 'error');
      return;
    }
    rlApplyLibrary(data);
    if (status) status.textContent = '';
  } catch (e) {
    const msg = t('No se pudo leer la biblioteca');
    if (status) status.textContent = msg;
    toast(msg, 'error');
  }
}

function rlCardHtml(item, opts) {
  const kind = item.kind === 'template' ? 'template' : 'saved';
  const steps = Array.isArray(item.steps) ? item.steps : [];
  const label = kind === 'template' ? t('Plantilla') : t('Guardada');
  const nameSafe = escapeHtml(item.name || t('Sin nombre'));
  const desc = (!opts.compact && item.description)
    ? '<p class="rl-desc">' + escapeHtml(item.description) + '</p>' : '';
  const ops = !opts.compact
    ? '<p class="rl-ops">' + escapeHtml(steps.map(s => String((s && s.op) || '').replace(/_/g, ' ')).join(' · ')) + '</p>'
    : '';
  const edit = (opts.allowEdit && kind === 'saved')
    ? '<button type="button" class="btn btn-secondary rl-edit" data-rl-edit data-id="' + escapeHtml(item.id || '') + '" aria-label="' + escapeHtml(t('Editar la receta {name}', { name: nameSafe })) + '">' + t('Editar') + '</button>'
    : '';
  const del = (opts.allowDelete && kind === 'saved')
    ? '<button type="button" class="btn btn-secondary rl-del" data-rl-del data-id="' + escapeHtml(item.id || '') + '" aria-label="' + escapeHtml(t('Eliminar la receta {name}', { name: nameSafe })) + '">' + t('Eliminar') + '</button>'
    : '';
  return '<li class="rl-card">'
    + '<div class="rl-card-head"><span class="rl-card-name">' + nameSafe + '</span>'
    + '<span class="rl-tag rl-tag-' + kind + '">' + label + '</span>'
    + '<span class="rl-meta">' + (steps.length === 1 ? t('1 paso') : t('{n} pasos', { n: steps.length })) + '</span></div>'
    + desc + ops
    + '<div class="rl-actions">'
    + '<button type="button" class="btn btn-secondary rl-use" data-rl-use data-kind="' + kind + '" data-id="' + escapeHtml(item.id || '') + '" aria-label="' + escapeHtml(t('Usar la plantilla {name}', { name: nameSafe })) + '">' + t('Usar') + '</button>'
    + edit + del + '</div></li>';
}

function rlEditFormHtml(item) {
  const hasPipe = rlHasPipeline();
  const n = hasPipe ? pipelineSteps.length : 0;
  const steps = Array.isArray(item.steps) ? item.steps.length : 0;
  const pipeLabel = hasPipe
    ? t('Actualizar pasos con el pipeline actual ({n} paso(s))', { n })
    : t('Actualizar pasos con el pipeline actual (sin pipeline cargado)');
  return '<li class="rl-card rl-card-edit">'
    + '<div class="rl-card-head"><span class="rl-card-name">' + t('Editar receta') + '</span>'
    + '<span class="rl-tag rl-tag-saved">' + t('Guardada') + '</span>'
    + '<span class="rl-meta">' + (steps === 1 ? t('1 paso') : t('{n} pasos', { n: steps })) + '</span></div>'
    + '<label for="rl-edit-name">' + t('Nombre') + '</label>'
    + '<input type="text" id="rl-edit-name" maxlength="80" value="' + escapeHtml(item.name || '') + '" autocomplete="off">'
    + '<label for="rl-edit-desc">' + t('Descripción (opcional)') + '</label>'
    + '<input type="text" id="rl-edit-desc" maxlength="300" value="' + escapeHtml(item.description || '') + '" autocomplete="off">'
    + '<label class="rl-edit-check" for="rl-edit-pipe"><input type="checkbox" id="rl-edit-pipe"' + (hasPipe ? '' : ' disabled') + '> '
    + escapeHtml(pipeLabel) + '</label>'
    + '<div class="rl-actions rl-edit-row">'
    + '<button type="button" class="btn btn-secondary" data-rl-edit-cancel>' + t('Cancelar') + '</button>'
    + '<button type="button" class="btn btn-primary" data-rl-edit-save data-id="' + escapeHtml(item.id || '') + '">' + t('Guardar cambios') + '</button>'
    + '</div></li>';
}

function rlRenderList(elId, items, opts) {
  const el = document.getElementById(elId);
  if (!el) return;
  if (!items.length) {
    el.innerHTML = '<li class="rl-empty">' + escapeHtml(opts.empty) + '</li>';
    return;
  }
  el.innerHTML = items.map(item => (
    opts.allowEdit && rlEditing === item.id ? rlEditFormHtml(item) : rlCardHtml(item, opts)
  )).join('');
  el.querySelectorAll('[data-rl-use]').forEach(btn => {
    btn.addEventListener('click', () => rlUse(btn.dataset.kind, btn.dataset.id));
  });
  el.querySelectorAll('[data-rl-del]').forEach(btn => {
    btn.addEventListener('click', () => rlDelete(btn.dataset.id));
  });
  el.querySelectorAll('[data-rl-edit]').forEach(btn => {
    btn.addEventListener('click', () => rlEditStart(btn.dataset.id));
  });
  el.querySelectorAll('[data-rl-edit-cancel]').forEach(btn => {
    btn.addEventListener('click', rlEditCancel);
  });
  el.querySelectorAll('[data-rl-edit-save]').forEach(btn => {
    btn.addEventListener('click', () => rlEditSave(btn.dataset.id));
  });
}

function renderRecipeLibrary() {
  rlUpdateSaveState();
  rlRenderList('rl-recent', rlData.recent, {
    compact: true, allowDelete: false, allowEdit: false, empty: t('Aún no hay recetas recientes.'),
  });
  rlRenderList('rl-saved', rlData.recipes, {
    compact: false, allowDelete: true, allowEdit: true, empty: t('No hay recetas guardadas todavía.'),
  });
  rlRenderList('rl-templates', rlData.templates, {
    compact: false, allowDelete: false, allowEdit: false, empty: t('No hay plantillas disponibles.'),
  });
}

function rlEditStart(id) {
  rlEditing = id;
  renderRecipeLibrary();
  const input = document.getElementById('rl-edit-name');
  if (input) {
    input.focus();
    input.setSelectionRange(input.value.length, input.value.length);
  }
}

function rlEditCancel() {
  rlEditing = null;
  renderRecipeLibrary();
}

async function rlEditSave(id) {
  const nameEl = document.getElementById('rl-edit-name');
  const descEl = document.getElementById('rl-edit-desc');
  const pipeEl = document.getElementById('rl-edit-pipe');
  if (!nameEl || !descEl) return;
  const name = (nameEl.value || '').trim();
  if (!name) {
    toast(t('Escribe un nombre para la receta'), 'error');
    nameEl.focus();
    return;
  }
  const usePipe = !!(pipeEl && pipeEl.checked);
  if (usePipe && !rlHasPipeline()) {
    toast(t('Carga un archivo y aplica pasos para usar el pipeline actual'), 'info');
    return;
  }
  const payload = { name, description: (descEl.value || '').trim() };
  if (usePipe) payload.use_pipeline = true;
  const status = document.getElementById('rl-status');
  try {
    const res = await fetch('/recipes/' + encodeURIComponent(id), {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok || data.error) {
      const msg = data.error || t('No se pudo actualizar la receta');
      if (status) status.textContent = msg;
      toast(msg, 'error');
      return;
    }
    rlEditing = null;
    rlApplyLibrary(data);
    if (status) status.textContent = usePipe
      ? t('Receta actualizada con el pipeline actual.')
      : t('Receta actualizada en la biblioteca local.');
    toast(t('Receta actualizada en la biblioteca local'));
  } catch (e) {
    toast(t('No se pudo actualizar la receta'), 'error');
  }
}

async function rlUse(kind, id) {
  if (!currentColumns.length) {
    toast(t('Carga un archivo antes de aplicar una receta'), 'info');
    return;
  }
  const status = document.getElementById('rl-status');
  try {
    const res = await fetch('/recipes/use', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ kind, id }),
    });
    const data = await res.json();
    if (!res.ok || data.error) {
      const msg = data.error || t('No se pudo abrir la receta');
      if (status) status.textContent = msg;
      toast(msg, 'error');
      return;
    }
    closeRecipeLibrary();
    openExecPipeline(data.recipe, (data.name || t('receta')) + '.catrecipe');
  } catch (e) {
    toast(t('No se pudo abrir la receta'), 'error');
  }
}

async function rlSaveCurrent() {
  const nameEl = document.getElementById('rl-name');
  const descEl = document.getElementById('rl-desc');
  const status = document.getElementById('rl-status');
  const btn = document.getElementById('rl-save');
  if (!nameEl || !descEl || !btn) return;
  const name = (nameEl.value || '').trim();
  if (!name) {
    toast(t('Escribe un nombre para guardar la receta'), 'error');
    nameEl.focus();
    return;
  }
  btn.disabled = true;
  try {
    const res = await fetch('/recipes', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, description: (descEl.value || '').trim() }),
    });
    const data = await res.json();
    if (!res.ok || data.error) {
      const msg = data.error || t('No se pudo guardar la receta');
      if (status) status.textContent = msg;
      toast(msg, 'error');
      return;
    }
    nameEl.value = '';
    descEl.value = '';
    rlEditing = null;
    rlApplyLibrary(data);
    if (status) status.textContent = t('Receta guardada en la biblioteca local.');
    toast(t('Receta guardada en la biblioteca local'));
  } catch (e) {
    toast(t('No se pudo guardar la receta'), 'error');
  } finally {
    rlUpdateSaveState();
  }
}

async function rlDelete(id) {
  const item = rlData.recipes.find(r => r.id === id);
  const name = item ? item.name : t('esta receta');
  if (typeof window.confirm === 'function'
      && !window.confirm(t('¿Eliminar la receta «') + name + t('» de la biblioteca local?'))) return;
  try {
    const res = await fetch('/recipes/' + encodeURIComponent(id), { method: 'DELETE' });
    const data = await res.json();
    if (!res.ok || data.error) {
      toast(data.error || t('No se pudo eliminar la receta'), 'error');
      return;
    }
    if (rlEditing === id) rlEditing = null;
    rlApplyLibrary(data);
    const status = document.getElementById('rl-status');
    if (status) status.textContent = t('Receta eliminada de la biblioteca local.');
    toast(t('Receta eliminada de la biblioteca local'), 'info');
  } catch (e) {
    toast(t('No se pudo eliminar la receta'), 'error');
  }
}

// ── VALIDACIÓN DE ESQUEMA — reglas no-nulo / único / regex / rango ──────
// Reglas que viven en el servidor (se limpian al subir otro archivo) y
// SOLO anotan: no entran en la receta ni en el script. `svDraft` es el
// estado del modal; «Aplicar reglas» envía la lista COMPLETA al backend
// (POST /schema_rules) y el backend responde con las violaciones ya
// calculadas. Las celdas se pintan en el grid vía `currentViolations`.
let svDraft = [];

async function openSchemaRules() {
  if (!currentColumns.length) {
    toast(t('Carga un archivo para gestionar reglas de validación'), 'info');
    return;
  }
  document.getElementById('sv-col').innerHTML = colOptions();
  const ruleSel = document.getElementById('sv-rule');
  ruleSel.value = 'not_null';
  if (!ruleSel.dataset.bound) {
    ruleSel.addEventListener('change', svRuleChanged);
    ruleSel.dataset.bound = '1';
  }
  svRuleChanged();
  try {
    const res = await fetch('/schema_validate');
    const data = await res.json();
    if (data.error) { toast(data.error, 'error'); return; }
    svDraft = (data.rules || []).slice();
    applyValidationResult(data);
  } catch (e) {
    toast(t('Error al leer las reglas de validación'), 'error');
    return;
  }
  renderSchemaRules();
  document.getElementById('schemaval-overlay').classList.add('open');
}

function closeSchemaRules() {
  const overlay = document.getElementById('schemaval-overlay');
  if (overlay) overlay.classList.remove('open');
}

// Campos condicionales: patrón solo para regex, mínimo/máximo solo para rango
function svRuleChanged() {
  const kind = document.getElementById('sv-rule').value;
  document.getElementById('sv-regex-wrap').style.display = kind === 'regex' ? 'flex' : 'none';
  document.getElementById('sv-range-wrap').style.display = kind === 'range' ? 'flex' : 'none';
}

function renderSchemaRules() {
  const list = document.getElementById('sv-list');
  if (!list) return;
  if (!svDraft.length) {
    list.innerHTML = '<li class="sv-empty">' + t('Sin reglas activas. Añade una abajo y pulsa «Aplicar reglas».') + '</li>';
    return;
  }
  list.innerHTML = svDraft.map((r, i) => {
    let detail = '';
    if (r.rule === 'regex') detail = ' — ' + escapeHtml(String(r.pattern));
    else if (r.rule === 'range') {
      const lo = (r.min !== undefined && r.min !== null) ? r.min : '−∞';
      const hi = (r.max !== undefined && r.max !== null) ? r.max : '∞';
      detail = ' — [' + lo + ', ' + hi + ']';
    }
    return '<li class="sv-item">' +
      '<span class="sv-item-text"><strong>' + escapeHtml(r.column) + '</strong> · ' +
      SV_RULE_LABELS[r.rule] + detail + '</span>' +
      '<button type="button" class="sv-del" data-i="' + i + '"' +
      ' aria-label="' + escapeHtml(t('Eliminar la regla {n}', { n: i + 1 })) + '" title="' + escapeHtml(t('Eliminar regla')) + '">' +
      icon('x') + '</button>' +
      '</li>';
  }).join('');
  list.querySelectorAll('.sv-del').forEach(btn => {
    btn.addEventListener('click', () => {
      svDraft.splice(parseInt(btn.dataset.i, 10), 1);
      renderSchemaRules();
      markSchemaPending();
    });
  });
}

// Añade la regla del formulario al borrador (la escribe el servidor al
// pulsar «Aplicar reglas»). Los duplicados exactos se descartan aquí.
function addSchemaRule() {
  const column = document.getElementById('sv-col').value;
  const kind = document.getElementById('sv-rule').value;
  const rule = { column: column, rule: kind };
  if (kind === 'regex') {
    rule.pattern = document.getElementById('sv-pattern').value;
    if (!rule.pattern) { toast(t('Escribe un patrón para la regla regex'), 'error'); return; }
  } else if (kind === 'range') {
    const lo = document.getElementById('sv-min').value;
    const hi = document.getElementById('sv-max').value;
    if (lo === '' && hi === '') {
      toast(t('Indica el mínimo y/o el máximo del rango'), 'error');
      return;
    }
    if (lo !== '') {
      rule.min = parseFloat(lo);
      if (isNaN(rule.min)) { toast(t('El mínimo debe ser numérico'), 'error'); return; }
    }
    if (hi !== '') {
      rule.max = parseFloat(hi);
      if (isNaN(rule.max)) { toast(t('El máximo debe ser numérico'), 'error'); return; }
    }
  }
  if (svDraft.some(r => JSON.stringify(r) === JSON.stringify(rule))) {
    toast(t('Esa regla ya está añadida'), 'info');
    return;
  }
  svDraft.push(rule);
  renderSchemaRules();
  markSchemaPending();
}

function markSchemaPending() {
  const box = document.getElementById('sv-results');
  if (box) box.innerHTML = '<p class="sv-pending">' + t('Cambios sin aplicar — pulsa «Aplicar reglas».') + '</p>';
}

async function applySchemaRules() {
  try {
    const res = await fetch('/schema_rules', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ rules: svDraft })
    });
    const data = await res.json();
    if (!res.ok || data.error) { toast(data.error || t('Error al aplicar las reglas'), 'error'); return; }
    svDraft = (data.rules || []).slice();
    renderSchemaRules();
    applyValidationResult(data);
    toast(data.total === 0 ? t('Reglas aplicadas — sin violaciones')
      : data.total === 1 ? t('1 celda incumple las reglas')
      : t('{n} celdas incumplen las reglas', { n: data.total }));
  } catch (e) {
    toast(t('Error al aplicar las reglas'), 'error');
  }
}

async function clearSchemaRules() {
  svDraft = [];
  renderSchemaRules();
  try {
    const res = await fetch('/schema_rules', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ rules: [] })
    });
    const data = await res.json();
    if (!res.ok || data.error) { toast(data.error || t('Error al limpiar las reglas'), 'error'); return; }
    applyValidationResult(data);
    toast(t('Reglas de validación eliminadas'), 'info');
  } catch (e) {
    toast(t('Error al limpiar las reglas'), 'error');
  }
}

// Refresco en segundo plano tras cada op/undo/redo/receta (el backend
// recalcula contra el df vigente). Silenciosa: sin datos no hay nada que
// revalidar.
async function refreshValidation() {
  if (!currentColumns.length) return;
  try {
    const res = await fetch('/schema_validate');
    const data = await res.json();
    if (data.error) return;
    applyValidationResult(data);
  } catch (e) { /* refresco en segundo plano */ }
}

// Pinta el resultado: mapa de celdas, badge del panel, resumen del modal
// y repinto del grid. Se usa desde el open/apply y desde el refresco.
function applyValidationResult(data) {
  currentViolations = new Map();
  (data.violations || []).forEach(v => {
    currentViolations.set(v.row + '\u0000' + v.column, v.rule);
  });
  const badge = document.getElementById('valid-badge');
  if (badge) {
    const total = data.total || 0;
    if (total > 0) {
      badge.hidden = false;
      badge.textContent = total > 999 ? '999+' : String(total);
      badge.title = t('{n} celda(s) incumplen las reglas de validación', { n: total });
    } else {
      badge.hidden = true;
      badge.textContent = '';
    }
  }
  renderSchemaResults(data);
  if (currentRawData) renderTable(currentRawData);
}

function renderSchemaResults(data) {
  const box = document.getElementById('sv-results');
  if (!box) return;
  const rules = data.rules || [];
  if (!rules.length) {
    box.innerHTML = '<p class="sv-ok">' + t('Sin reglas activas.') + '</p>';
    return;
  }
  if (!data.total) {
    box.innerHTML = '<p class="sv-ok">✓ ' +
      (rules.length === 1 ? t('1 regla activa — sin violaciones.') : t('{n} reglas activas — sin violaciones.', { n: rules.length })) +
      '</p>';
    return;
  }
  const rows = (data.counts || []).map(c =>
    '<li><strong>' + escapeHtml(c.column) + '</strong> · ' + SV_RULE_LABELS[c.rule] +
    ': <span class="sv-count">' + c.count + '</span></li>'
  ).join('');
  box.innerHTML = '<p class="sv-bad">' +
    (data.total === 1 ? t('1 celda incumple') : t('{n} celdas incumplen', { n: data.total })) +
    t(' las reglas:</p><ul class="sv-counts">') + rows + '</ul>';
}
