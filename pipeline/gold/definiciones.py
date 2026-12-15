"""Registro único de indicadores: definición exacta, fuente y notas.

Este archivo es la fuente de verdad: el tablero muestra estas definiciones en el
recuadro de cada gráfico y `docs/indicadores.md` se genera desde aquí. Cambiar una
definición ya publicada requiere consultarlo antes (regla 9) y subir `version`.
"""
from __future__ import annotations

FUENTE_SPLEY = ("Sistema de Proposiciones Legislativas (SPLEY), Congreso de la República: "
                "\"Listado de proposiciones legislativas\" consultado mediante el servicio público del portal")
URL_SPLEY = "https://wb2server.congreso.gob.pe/spley-portal/"
FUENTE_SMOCIONES = "Portal de mociones (SMOCIONES), Congreso de la República: listado y detalle de cada moción"
URL_SMOCIONES = "https://wb2server.congreso.gob.pe/smociones-portal/"
URL_ADLP = "https://wb2server.congreso.gob.pe/adlp-visor/#/"

FUENTE_ACTAS = ("Actas de asistencia y votación del Pleno adjuntas a las mociones en el portal de mociones (SMOCIONES), "
                "Congreso de la República")
AVISO_MUESTRA_ACTAS = ("Cubre solo las votaciones y pasadas de lista cuyas actas el portal de mociones adjunta a una moción; no es el "
                       "total de votaciones del Pleno. El registro completo (\"Asistencias y votaciones del Pleno\") no fue accesible "
                       "desde este proyecto (ver «Cómo se elaboró este tablero» en la página de inicio). Hasta el corte, solo hay actas de la Cámara de Diputados.")

AVISO_BICAMERAL = ("El Congreso 2021-2026 era unicameral y el actual es bicameral: las cifras por cámara no son "
                   "directamente comparables con el periodo anterior. El comparativo usa \"Congreso total\".")

INDICADORES: dict[str, dict] = {
    "A1": {
        "titulo": "Propuestas legislativas presentadas",
        "definicion": ("Número de registros del listado de SPLEY del periodo 2026-2031 con fecha de presentación hasta el corte. "
                       "\"Congreso total\" suma Diputados, Senado y Congreso en sesión conjunta, sin contar dos veces las "
                       "propuestas que una cámara remite a la otra (proponente \"Cámara de Diputados\" en el Senado, o "
                       "\"Senado de la República\" en Diputados)."),
        "unidad": "propuestas", "fuente": FUENTE_SPLEY, "url": URL_SPLEY,
        "desagregaciones": ["cámara", "mes", "tipo de proponente", "bancada"],
        "notas": ["El tipo de proponente sale del campo Proponente del listado (consultado con el filtro de proponente del portal).",
                  "La bancada es la que el portal asigna a la propuesta (filtro de grupo parlamentario); vacía para propuestas que no son de parlamentarios."],
        "version": 1,
    },
    "A2": {
        "titulo": "Embudo de propuestas por etapa",
        "definicion": ("Distribución de las propuestas según la etapa en que está hoy su estado en SPLEY: 1 Presentado; "
                       "2 En comisión; 3 Con dictamen o en Pleno (con dictamen, en agenda del Pleno, en debate, en reconsideración); "
                       "4 Aprobado por la cámara (aprobado o remitido a la otra cámara); 5 Publicada en El Peruano; "
                       "6 Archivado o retirado. En \"Congreso total\", cada norma publicada cuenta una sola vez en la etapa 5, "
                       "también cuando su publicación figura en el registro que el Senado abrió al recibirla de Diputados."),
        "unidad": "propuestas", "fuente": FUENTE_SPLEY, "url": URL_SPLEY,
        "desagregaciones": ["cámara", "bancada", "tipo", "origen en el Senado (propias o remitidas)"],
        "notas": ["Es una fotografía del estado al corte, no un historial: una propuesta archivada después de tener dictamen figura solo como archivada.",
                  "En \"Congreso total\", las propuestas que Diputados aprobó y remitió al Senado quedan en la etapa 4 según su registro de origen: SPLEY no enlaza ese registro con el que abre el Senado. Su avance posterior se ve en \"Senado: remitidas por Diputados\".",
                  "Cuando el Senado publica una norma que recibió de Diputados, en \"Congreso total\" esa norma se cuenta en la etapa 5 y se descuenta una propuesta de la etapa 4, donde figura su registro de origen. Así la distribución suma el total de propuestas y la etapa 5 es igual al total de normas publicadas (A6). Si una norma reunió varias propuestas de Diputados, las demás siguen en la etapa 4. El campo segun_registro conserva el conteo por registro de origen.",
                  "La equivalencia completa entre estados y etapas está en pipeline/catalogos/estados_propuesta.csv."],
        "version": 2,
    },
    "A3": {
        "titulo": "Tasa de propuestas que superaron la comisión",
        "definicion": "(Propuestas en las etapas 3, 4 y 5) / propuestas presentadas.",
        "unidad": "porcentaje", "fuente": FUENTE_SPLEY, "url": URL_SPLEY,
        "desagregaciones": ["cámara", "bancada (solo propuestas de parlamentarios)", "Senado: propias y remitidas por Diputados"],
        "notas": ["Incluye propuestas exoneradas de dictamen que llegaron al Pleno.",
                  "No incluye propuestas archivadas o retiradas, aunque hayan tenido dictamen antes.",
                  "En el Senado se separan las propuestas propias de las remitidas por Diputados, que ya pasaron un trámite completo."],
        "version": 1,
    },
    "A4": {
        "titulo": "Proporción de reingresos del Congreso anterior",
        "definicion": ("Propuestas cuyo título indica \"ANTES PL …\" (proyectos del Congreso 2021-2026 actualizados por acuerdo "
                       "de la Junta de Portavoces) / propuestas presentadas."),
        "unidad": "porcentaje", "fuente": FUENTE_SPLEY, "url": URL_SPLEY,
        "desagregaciones": ["cámara", "tipo de proponente", "bancada"],
        "notas": ["La mayoría de reingresos los presentan el Poder Ejecutivo y otras instituciones, que no tienen bancada; por eso el tablero los desagrega por tipo de proponente.",
                  "Se informa aparte el proponente oficial \"Cámara de Diputados - Actualización\", que marca un grupo más pequeño de propuestas: son conceptos distintos.",
                  "No se intenta detectar propuestas de texto parecido a otras anteriores."],
        "version": 1,
    },
    "A5": {
        "titulo": "Concentración de la autoría",
        "definicion": ("Menor número de diputados (o de senadores) que, como autor principal, suman al menos el 50% de las propuestas "
                       "presentadas por parlamentarios en su cámara."),
        "unidad": "diputados o senadores", "fuente": FUENTE_SPLEY, "url": URL_SPLEY,
        "desagregaciones": ["cámara"],
        "notas": ["El autor principal es el diputado o senador que SPLEY registra con el rol \"Autor principal\" (filtro tipo de firmante = 1).",
                  "La marca \"(P)\" de los reportes en Excel no identifica al autor principal; aquí no se usa.",
                  "Se muestra también el cálculo con el primer firmante de la lista de autores, para comparar.",
                  "No es un ranking: la cantidad de propuestas no mide su calidad ni su importancia."],
        "version": 1,
    },
    "A6": {
        "titulo": "Normas publicadas en El Peruano",
        "definicion": ("Propuestas cuyo estado en SPLEY es \"Publicada en el Diario Oficial El Peruano\" (etapa 5) en cualquiera de los "
                       "tres registros: Diputados, Senado (incluidas las que recibió de Diputados) y sesión conjunta. Cada norma "
                       "se cuenta una sola vez, en el registro donde concluyó su trámite. Se distinguen las leyes (con la Cuenta "
                       "General de la República) de las resoluciones legislativas."),
        "unidad": "propuestas", "fuente": FUENTE_SPLEY, "url": URL_SPLEY,
        "desagregaciones": ["tipo (ley, resolución legislativa, Cuenta General)", "origen", "cámara"],
        "notas": ["El número de ley y la fecha de publicación vienen del Archivo Digital de la Legislación del Perú (ADLP), cuyo expediente enlaza cada ley con su propuesta en SPLEY. Las resoluciones legislativas del periodo no figuran en el ADLP y quedan sin número.",
                  "Una propuesta aprobada por Diputados y remitida al Senado figura en ambos listados con números distintos (-CD y -S). El registro de Diputados se queda en \"remitida\" aunque el Senado publique la ley, así que en \"Congreso total\" se suman las publicadas de los tres listados (Diputados, Senado con las remitidas, y sesión conjunta) sin contar dos veces.",
                  "Es el único criterio de publicadas del tablero: lo usan la etapa 5 de \"Congreso total\" (A2), la cifra de Propuestas y el resumen de Inicio. El comparativo con 2021-2026 (D1) cuenta solo las leyes, por su fecha de publicación en el ADLP."],
        "version": 2,
    },
    "A7": {
        "titulo": "Tiempo mediano de trámite de las propuestas",
        "definicion": ("Mediana de días entre la presentación y el primer dictamen, y entre el primer dictamen y la aprobación "
                       "en el Pleno (fecha de aprobación de la autógrafa), entre las propuestas que alcanzaron cada hito."),
        "unidad": "días", "fuente": FUENTE_SPLEY + " (listados de dictámenes y autógrafas)", "url": URL_SPLEY,
        "desagregaciones": ["cámara"],
        "notas": ["Solo cuenta propuestas que ya alcanzaron el hito: las más lentas aún no entran en la mediana.",
                  "Un dictamen puede agrupar varias propuestas (acumuladas): cada una toma la fecha de ese dictamen."],
        "version": 1,
    },
    "B1": {
        "titulo": "Proporción de mociones de saludo",
        "definicion": "Mociones de la categoría Saludo / mociones presentadas.",
        "unidad": "porcentaje", "fuente": FUENTE_SMOCIONES, "url": URL_SMOCIONES,
        "desagregaciones": ["cámara", "bancada asignada por el portal", "mes"],
        "notas": ["La categoría agrupa los tipos de moción de ambas cámaras (pipeline/catalogos/tipos_mocion.csv).",
                  "La bancada es la que el portal asigna a la moción y difiere de la del primer firmante en algunos casos."],
        "version": 1,
    },
    "B2": {
        "titulo": "Embudo de mociones por etapa",
        "definicion": ("Mociones según la etapa de su estado actual: Presentada, Leída, En agenda, Tramitada, Aprobada, "
                       "Archivada y Retirada, por categoría."),
        "unidad": "mociones", "fuente": FUENTE_SMOCIONES, "url": URL_SMOCIONES,
        "desagregaciones": ["cámara", "categoría", "bancada"],
        "notas": ["El portal guarda el estado, no el resultado de la votación; el resultado está en el texto del seguimiento.",
                  "Los saludos terminan al ser leídos o tramitados y no pasan por la agenda del Pleno.",
                  "La equivalencia completa está en pipeline/catalogos/estados_mocion.csv."],
        "version": 1,
    },
    "B3": {
        "titulo": "Espera en la Junta de Portavoces",
        "definicion": ("Mociones con alguna acción: mediana de días entre la presentación y la primera acción (primer movimiento "
                       "posterior a la presentación con un estado distinto de \"Para ser vista por la Junta de Portavoces\"). "
                       "Mociones pendientes (aún en etapa Presentada): cantidad, mediana y percentil 90 de los días desde la "
                       "presentación hasta el corte."),
        "unidad": "días", "fuente": FUENTE_SMOCIONES, "url": URL_SMOCIONES,
        "desagregaciones": ["cámara", "saludo o resto"],
        "notas": ["Los estados son una fotografía del momento de la descarga; el Pleno puede cambiarlos el mismo día."],
        "version": 1,
    },
    "B4": {
        "titulo": "Interpelaciones y censuras",
        "definicion": ("Cada moción de interpelación o censura con su recorrido (fecha y estado de cada movimiento), su resultado "
                       "y los votos cuando el texto del movimiento los trae."),
        "unidad": "casos", "fuente": FUENTE_SMOCIONES, "url": URL_SMOCIONES,
        "desagregaciones": ["cámara", "tipo"],
        "notas": ["El resultado y los votos se leen del texto libre del movimiento, que no sigue un formato fijo; cuando no se pueden leer quedan vacíos.",
                  "Firmas: \"registradas\" son las firmas vigentes más las retiradas. Mínimo para presentar la moción en la Cámara de Diputados: "
                  "15 % del número legal para una interpelación (20 de 130; Constitución, art. 131; Reglamento, art. 154 a) o una censura a la "
                  "Mesa Directiva (Reglamento, art. 100), y 25 % para una censura a ministros (33 de 130; Constitución, art. 132; Reglamento, art. 157 b). "
                  "El tablero no evalúa si una moción cumplía el requisito al presentarse."],
        "version": 1,
    },
    "B5": {
        "titulo": "Comisiones de investigación y especiales: días en agenda",
        "definicion": ("Para las mociones de comisión de investigación o especial que hoy están en la etapa En agenda: días desde "
                       "su primer movimiento en esa etapa hasta el corte."),
        "unidad": "días", "fuente": FUENTE_SMOCIONES, "url": URL_SMOCIONES,
        "desagregaciones": ["cámara", "categoría"],
        "notas": [],
        "version": 1,
    },
    "B6": {
        "titulo": "Invitaciones a ministros",
        "definicion": ("Mociones de invitación a ministros y si el ministro concurrió (estado \"Concurre …\" en algún movimiento)."),
        "unidad": "mociones", "fuente": FUENTE_SMOCIONES, "url": URL_SMOCIONES,
        "desagregaciones": ["cámara"],
        "notas": ["\"Concurrió\" se basa en el estado registrado en el portal, no en el acta de la sesión."],
        "version": 1,
    },
    # --- C. Votaciones y representación (Fase 3) ---
    "C1": {
        "titulo": "Votaciones del Pleno con acta nominal disponible",
        "definicion": ("Cada votación del Pleno cuya acta nominal (PDF con el voto de cada diputado o senador) el portal de mociones "
                       "adjunta a una moción: fecha y hora, asunto, y número de diputados o senadores por opción (a favor, en contra, "
                       "abstención, sin respuesta), ausentes y con licencia, en total y por bancada."),
        "unidad": "votaciones", "fuente": FUENTE_ACTAS, "url": URL_SMOCIONES,
        "desagregaciones": ["cámara", "bancada (según el acta)", "tipo de asunto"],
        "notas": [AVISO_MUESTRA_ACTAS,
                  "Las actas escaneadas se leen con reconocimiento óptico de caracteres (OCR) y las digitales desde su capa de texto. "
                  "Cada acta se valida contra los cuadros impresos en ella (totales y conteo por bancada); solo se publican votos de actas que cuadran.",
                  "Quien preside la sesión no vota; el sistema del Pleno lo cuenta como \"sin respuesta\" en el cuadro por bancada. Aquí figura como \"Preside\".",
                  "El acta no indica si la votación aprobó o rechazó el asunto: el resultado, cuando existe, está en el movimiento de la moción (B4).",
                  "Votos que exige la norma: admitir una interpelación requiere el voto de al menos un tercio de los diputados hábiles "
                  "(Constitución, art. 131, modificado por la Ley 31988; Reglamento de la Cámara de Diputados, art. 154 b); aprobar una censura, "
                  "más de la mitad del número legal, es decir 66 de 130 (Constitución, art. 132; Reglamento, art. 157 d); admitir a debate una "
                  "comisión de investigación, el 35 % de los miembros de la Cámara, es decir 46 de 130 (Reglamento, art. 161 a). Por eso una "
                  "interpelación puede ser admitida con más votos en contra que a favor.",
                  "Diputados hábiles = número legal (130) menos los diputados con licencia o suspendidos según el acta de esa votación "
                  "(Reglamento, art. 64). Con esa cuenta se obtiene el quórum impreso en cada acta de asistencia (la mitad más uno de los hábiles). "
                  "\"Votos requeridos\" aplica la regla a ese número: con 124 hábiles, un tercio son 42 votos.",
                  "Las demás mociones de orden del día se admiten a debate con \"el voto favorable de la mayoría de los diputados hábiles, salvo "
                  "disposición constitucional o reglamentaria diferente\" (Reglamento, art. 100); el tablero lo lee como más de la mitad de los "
                  "hábiles de la sesión. Una comisión de investigación \"se aprueba con el 45 % de votos\" (art. 161 a): el artículo no dice sobre "
                  "qué total, y el tablero usa los miembros de la Cámara (59 de 130), la base de la oración anterior. Para esas dos reglas, cada "
                  "votación muestra también la cifra con otras lecturas (hábiles, presentes y votos emitidos).",
                  "Comprobación con el portal: si los votos a favor alcanzaron la cifra, el portal de mociones debe registrar la moción como "
                  "admitida o aprobada ese mismo día; si no la alcanzaron, como no admitida o no aprobada. Las columnas \"Resultado según el "
                  "portal\" y \"La regla explica el resultado del portal\" muestran ese contraste; una discrepancia detiene la actualización."],
        "version": 1,
    },
    "C2": {
        "titulo": "Asistencia y participación en las actas disponibles",
        "definicion": ("Asistencia: pasadas de lista (actas de asistencia) en las que el diputado o senador figura como presente / "
                       "pasadas de lista disponibles. Participación: votaciones en las que votó a favor, en contra o se abstuvo / "
                       "votaciones disponibles, sin contar aquellas en las que presidía la sesión. Las licencias se cuentan aparte, no como ausencias."),
        "unidad": "porcentaje", "fuente": FUENTE_ACTAS, "url": URL_SMOCIONES,
        "desagregaciones": ["diputado o senador", "bancada actual"],
        "notas": [AVISO_MUESTRA_ACTAS,
                  "Por bancada, la tasa se calcula sobre el total de registros de sus integrantes (no es el promedio de las tasas individuales).",
                  "No es un ranking: una ausencia puede deberse a una comisión, una representación u otra tarea que el acta no registra como licencia."],
        "version": 1,
    },
    "C3": {
        "titulo": "Cohesión de bancada (índice de Rice)",
        "definicion": ("Para cada votación y bancada: |a favor − en contra| / (a favor + en contra), con los integrantes de la bancada "
                       "(según el acta) que votaron a favor o en contra. Vale 1 si todos votaron igual y 0 si se dividieron en mitades. "
                       "El promedio por bancada es la media simple de sus votaciones con al menos dos votos a favor o en contra."),
        "unidad": "índice de 0 a 1", "fuente": FUENTE_ACTAS, "url": URL_SMOCIONES,
        "desagregaciones": ["bancada", "votación"],
        "notas": [AVISO_MUESTRA_ACTAS,
                  "Las abstenciones y los \"sin respuesta\" no entran en el índice, como en su definición original (Rice, 1925).",
                  "Con pocas votaciones el promedio es inestable: léase junto al número de votaciones de cada bancada."],
        "version": 1,
    },
    "D1": {
        "titulo": "Comparativo con el Congreso 2021-2026 al mismo día del periodo",
        "definicion": ("Valores acumulados desde la instalación de cada Congreso (27 de julio) hasta el mismo número de días "
                       "transcurridos: 2026-2031 hasta la fecha de corte y 2021-2026 hasta la fecha equivalente (27/07/2021 más "
                       "los mismos días). Se compara el \"Congreso total\" 2026-2031 (Diputados, Senado y sesión conjunta, sin "
                       "contar dos veces las propuestas remitidas entre cámaras) con el Congreso unicameral 2021-2026. "
                       "\"Por escaño\" divide entre los escaños legales: 130 congresistas en 2021-2026 y 190 (130 diputados y 60 senadores) en 2026-2031."),
        "unidad": "varias (ver cada medida)", "fuente": FUENTE_SPLEY + "; " + FUENTE_SMOCIONES + "; Archivo Digital de la Legislación del Perú (ADLP)",
        "url": URL_SPLEY,
        "desagregaciones": ["día del periodo", "medida"],
        "medidas": {
            "propuestas_presentadas": "Propuestas legislativas con fecha de presentación hasta el día.",
            "tasa_superaron_comision": ("Entre las propuestas presentadas hasta el día, proporción que hasta ese mismo día tenía un dictamen "
                                        "registrado en SPLEY, una autógrafa aprobada por el Pleno o una ley publicada. Se calcula con las fechas "
                                        "de esos hitos, igual en ambos periodos, y por eso puede diferir de A3, que usa el estado actual."),
            "leyes_publicadas": ("Leyes publicadas en El Peruano hasta el día cuyo expediente en el ADLP enlaza una propuesta del propio periodo. "
                                 "No incluye resoluciones legislativas: el ADLP aún no registra las del periodo 2026-2031. "
                                 "Son las leyes del total de normas publicadas (A6); el ADLP puede incorporar una ley unos días después que SPLEY."),
            "mociones_presentadas": "Mociones con fecha de presentación hasta el día (Diputados y Senado en 2026-2031).",
            "proporcion_saludos": ("Mociones de saludo entre las presentadas hasta el día. En 2021-2026 incluye el tipo \"Pesar\", que en "
                                   "2026-2031 se registra como saludo."),
            "interpelaciones_censuras": "Mociones de interpelación o de censura a ministros presentadas hasta el día.",
        },
        "fuentes_medida": {
            "propuestas_presentadas": [FUENTE_SPLEY + " (periodos 2021-2026 y 2026-2031)", URL_SPLEY],
            "tasa_superaron_comision": [FUENTE_SPLEY + ": listados de propuestas, dictámenes y autógrafas (periodos 2021-2026 y 2026-2031)", URL_SPLEY],
            "leyes_publicadas": ["Archivo Digital de la Legislación del Perú (ADLP), Congreso de la República: fecha de publicación y expediente de cada ley", URL_ADLP],
            "mociones_presentadas": [FUENTE_SMOCIONES + " (periodos 2021-2026 y 2026-2031)", URL_SMOCIONES],
            "proporcion_saludos": [FUENTE_SMOCIONES + " (periodos 2021-2026 y 2026-2031)", URL_SMOCIONES],
            "interpelaciones_censuras": [FUENTE_SMOCIONES + " (periodos 2021-2026 y 2026-2031)", URL_SMOCIONES],
        },
        "notas": [AVISO_BICAMERAL,
                  "El día de corte de 2026-2031 puede estar incompleto: el periodo 2021-2026 se cuenta hasta el final del día equivalente.",
                  "Las cifras de 2021-2026 se validaron contra \"Funcionamiento del Congreso 2021-2022\" y los resúmenes estadísticos "
                  "mensuales del Área de Estadística (tabla de validación en la página Comparación).",
                  "En 2021-2026 el Congreso empezó a registrar propuestas y mociones el 3 de agosto; las leyes publicadas antes del "
                  "17 de setiembre de 2021 provienen del Congreso anterior y no se cuentan."],
        "version": 1,
    },
}
