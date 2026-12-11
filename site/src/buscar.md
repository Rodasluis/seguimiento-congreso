---
title: Buscar en textos
---

# Buscar en los textos de mociones y leyes

<p class="entrada">Busca palabras en el texto completo de las mociones que no son de saludo y de las leyes publicadas en el periodo. Los textos se extraen de los PDF oficiales; cuando el PDF es una imagen escaneada se usa reconocimiento óptico de caracteres (OCR), que puede tener errores.</p>

```js
import {tablaDatos} from "./components/tarjeta.js";
import {entero, pct, fecha, fechaHora} from "./components/formato.js";
import {descargarCSV} from "./components/exportar.js";
const T = FileAttachment("data/textos.json").json();
```

```js
// Pagefind se genera al construir el sitio; en la vista previa local puede no existir.
const pagefind = await import(new URL("./pagefind/pagefind.js", location.href).href).then(async (pf) => {
  await pf.options({excerptLength: 28});
  await pf.init();
  return pf;
}).catch(() => null);
const filtrosDisponibles = pagefind ? await pagefind.filters() : {};
```

<div class="filtros">

```js
const consulta = view(Inputs.text({label: "Buscar", placeholder: "Por ejemplo: agua potable, Puno, minería", submit: false, autocomplete: "off"}));
```

```js
const opciones = (clave) => ["Todos", ...Object.keys(filtrosDisponibles[clave] ?? {}).sort()];
const tipo = view(Inputs.select(opciones("tipo"), {label: "Tipo"}));
```

```js
const camara = view(Inputs.select(opciones("camara"), {label: "Cámara"}));
```

```js
const categoria = view(Inputs.select(opciones("categoria"), {label: "Categoría"}));
```

```js
const metodo = view(Inputs.select(opciones("metodo"), {label: "Extracción"}));
```

</div>

```js
const filtros = Object.fromEntries([["tipo", tipo], ["camara", camara], ["categoria", categoria], ["metodo", metodo]].filter(([, v]) => v && v !== "Todos"));
const busqueda = !pagefind
  ? null
  : consulta?.trim() || Object.keys(filtros).length
  ? await pagefind.debouncedSearch(consulta?.trim() || null, {filters: filtros}, 250)
  : null;
const resultados = busqueda ? await Promise.all(busqueda.results.slice(0, 30).map((r) => r.data())) : [];
```

```js
function fragmento(htmlTexto) {
  // Pagefind escapa el texto y solo marca las coincidencias con <mark>.
  const span = document.createElement("span");
  span.innerHTML = htmlTexto;
  return span;
}
display(!pagefind
  ? html`<div class="aviso">El buscador se activa en el sitio publicado (el índice se genera al construirlo).</div>`
  : !busqueda
  ? html`<p class="corte">Escribe una palabra o elige un filtro. Hay ${entero(T.documentos.length)} textos: ${entero(T.documentos.filter((d) => d.tipo === "mocion").length)} mociones y ${entero(T.documentos.filter((d) => d.tipo === "ley").length)} leyes.</p>`
  : html`<section class="tarjeta">
      <h3>${entero(busqueda.results.length)} textos encontrados${busqueda.results.length > 30 ? " (se muestran los 30 más relevantes)" : ""}</h3>
      ${resultados.map((r) => html`<div class="caso">
        <a href=${r.url}><strong>${r.meta.title}</strong></a>
        ${r.meta.metodo === "ocr" || r.meta.metodo === "mixto" ? html` <span class="marca-ocr" title="Texto obtenido por OCR: puede contener errores">OCR</span>` : ""}
        <br><span class="corte">${r.meta.sumilla?.slice(0, 220)}${r.meta.sumilla?.length > 220 ? "…" : ""}</span>
        <br>${fragmento(r.excerpt)}
      </div>`)}
      <div class="pie"><p>Índice de búsqueda generado con Pagefind sobre los textos extraídos. Corte de los textos: ${fechaHora(T.fecha_corte)}.</p></div>
    </section>`);
```

## Todos los textos

```js
const filas = T.documentos.map((d) => ({
  documento: d.tipo === "ley" ? `Ley ${d.numero_ley}` : d.codigo,
  tipo: d.tipo === "ley" ? "Ley" : "Moción",
  camara: d.camara_nombre ?? "—",
  categoria: d.categoria ?? d.tipo_documento,
  fecha: d.fecha_presentacion ?? d.fecha_publicacion,
  titulo: d.titulo,
  metodo: d.metodo,
  paginas: d.paginas,
  paginas_ocr: d.paginas_ocr,
  enlace: `./textos/${d.tipo === "ley" ? "leyes/" + d.id : "mociones/" + d.codigo}`,
  url_pdf: d.url_pdf
})).sort((a, b) => d3.descending(a.fecha, b.fecha));
const boton = html`<button type="button" class="boton">Descargar lista (CSV)</button>`;
boton.onclick = () => descargarCSV(filas, `textos_${(T.fecha_corte ?? "").slice(0, 10)}`, null,
  {documento: "Documento", tipo: "Tipo", camara: "Cámara", categoria: "Categoría", fecha: "Fecha", titulo: "Título o sumilla", metodo: "Método de extracción", paginas: "Páginas", paginas_ocr: "Páginas con OCR", enlace: "Página en el tablero", url_pdf: "PDF oficial"});
display(html`<section class="tarjeta">
  ${Inputs.table(filas, {
    columns: ["documento", "tipo", "camara", "categoria", "fecha", "titulo", "metodo", "paginas", "enlace"],
    header: {documento: "Documento", tipo: "Tipo", camara: "Cámara", categoria: "Categoría", fecha: "Fecha", titulo: "Título o sumilla", metodo: "Extracción", paginas: "Páginas", enlace: "Texto"},
    format: {
      fecha: fecha,
      titulo: (t) => html`<span title=${t}>${t?.length > 90 ? t.slice(0, 90) + "…" : t}</span>`,
      metodo: (m) => html`<span class=${m === "texto" ? "etiqueta-metodo" : "marca-ocr"}>${m === "texto" ? "Texto del PDF" : m === "ocr" ? "OCR" : m === "mixto" ? "Texto y OCR" : m}</span>`,
      enlace: (u) => html`<a href=${u}>Leer</a>`
    },
    rows: 12, layout: "auto", select: false
  })}
  <div class="pie"><p>Fuentes: portal de mociones (SMOCIONES) y Archivo Digital de la Legislación del Perú, Congreso de la República. Corte: ${fechaHora(T.fecha_corte)}.</p><div class="acciones">${boton}</div></div>
</section>`);
```

<h2 id="calidad">Calidad de la extracción</h2>

```js
display(html`<section class="tarjeta">
  <h3>Calidad por método de extracción</h3>
  <p class="definicion">${T.definicion}</p>
  ${Inputs.table(T.calidad, {
    columns: ["metodo", "documentos", "paginas", "paginas_ocr", "mediana_caracteres_por_pagina", "mediana_bien_formadas", "mediana_en_lexico"],
    header: {metodo: "Método", documentos: "Documentos", paginas: "Páginas", paginas_ocr: "Páginas con OCR", mediana_caracteres_por_pagina: "Caracteres por página (mediana)", mediana_bien_formadas: "Palabras bien formadas (mediana)", mediana_en_lexico: "Palabras en el léxico (mediana)"},
    format: {mediana_bien_formadas: pct, mediana_en_lexico: pct, metodo: (m) => (m === "texto" ? "Texto del PDF" : m === "ocr" ? "OCR" : m === "mixto" ? "Texto y OCR" : m)},
    layout: "auto", select: false
  })}
  <div class="pie"><p>Fuente: ${T.fuente}. Corte: ${fechaHora(T.fecha_corte)}.</p></div>
</section>`);
```

```js
T.revision ? display(html`<section class="tarjeta">
  <h3>Revisión manual de ${T.revision.datos.length} textos</h3>
  <p class="definicion">${T.revision.definicion}</p>
  ${T.revision.conclusion ? html`<p class="definicion"><strong>${T.revision.conclusion}</strong></p>` : ""}
  ${Inputs.table(T.revision.datos, {
    columns: ["documento", "metodo", "resultado", "observacion"],
    header: {documento: "Documento", metodo: "Extracción", resultado: "Resultado", observacion: "Observación"},
    layout: "auto", select: false, rows: 20
  })}
  <div class="pie"><p>Revisión realizada el ${fecha(T.revision.fecha)} comparando una página de cada PDF con el texto extraído. Detalle en el repositorio: docs/revision-textos.md.</p></div>
</section>`) : null;
```
