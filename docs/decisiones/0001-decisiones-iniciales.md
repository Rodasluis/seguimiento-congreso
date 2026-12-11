# 0001. Decisiones iniciales (paso 1 aprobado)

Fecha: 11/12/2026. Estado: adoptadas. Fuente: `docs/00-propuesta-inicial.md` aprobada por el usuario, que pidió ejecutar todas las fases sin pausas.

| Tema | Decisión |
|---|---|
| Congreso total de propuestas | Diputados + Senado sin remitidas + Congreso en sesión conjunta (1,125 propuestas únicas en el corte de referencia; 1,144 registros) |
| Etapa 4 | "Aprobado por la cámara" en todas las cámaras |
| Senado | Propuestas propias y remitidas por Diputados por separado |
| Embudo de mociones | 7 etapas (Presentada, Leída, En agenda, Tramitada, Aprobada, Archivada, Retirada) con catálogo `pipeline/catalogos/estados_mocion.csv`; vista separada para saludos y resto |
| Primera acción | Primer seguimiento posterior a la presentación con estado distinto de "Para ser vista por la Junta de Portavoces". Cambia la mediana de los saludos de Diputados de 76 días (base de referencia) a 53.5 días, porque ahora incluye los 136 saludos "leídos en sesión" |
| Ventana del comparativo | Mismos días transcurridos desde la instalación (27/07 de cada periodo) hasta la fecha de corte vigente |
| Denominador por congresista | Escaños legales: 130 (2021) y 190 (2026) |
| Datos crudos | Comprimidos en la rama `datos`; en `main` solo código, gold, Markdown y documentación. Desde la decisión 0003, un paquete `.tar.xz` por corte |
| Herramientas | `uv` con Python 3.12; `python -m pipeline …` en vez de `make` en Windows; `Makefile` como envoltura para CI |
| OCR | Tesseract 5 con el modelo oficial `spa`. Se usa la integración de PyMuPDF y la línea de comandos de Tesseract en vez de OCRmyPDF, que en Windows exige además Ghostscript |
| Marco del sitio | Observable Framework 1.13 (mantenido; compila con Node 26) |
