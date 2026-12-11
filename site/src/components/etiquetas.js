// Nombres visibles (en español) de los campos de las tablas y de los CSV.
import {html} from "npm:htl";
import {fecha} from "./formato.js";

export const ETIQUETAS = {
  propuesta_id: "Propuesta", codigo: "Moción", camara: "Cámara", camara_nombre: "Cámara", numero: "Número",
  fecha_presentacion: "Fecha de presentación", mes: "Mes", titulo: "Título", tipo: "Tipo", estado_spley: "Estado en SPLEY",
  etapa: "Etapa", etapa_nombre: "Etapa", tipo_proponente: "Quién la presenta", es_remitida: "Remitida por la otra cámara",
  bancada_id: "Bancada (código)", bancada: "Bancada", autor_principal: "Autor principal", primer_firmante: "Primer firmante",
  n_autores: "Número de autores", es_reingreso: "Reingreso (ANTES PL)", url_expediente: "Expediente", url_portal: "Registro",
  tipo_portal: "Tipo en el portal", categoria: "Categoría", es_saludo: "Es saludo", estado_portal: "Estado en el portal",
  estado: "Estado", n_firmantes: "Firmantes", dias_hasta_primera_accion: "Días hasta la primera acción",
  dias_sin_movimiento: "Días sin movimiento", dias_desde_presentacion: "Días desde la presentación", sumilla: "Sumilla",
  presentadas: "Presentadas", superaron: "Superaron la comisión", tasa: "Tasa", propuestas: "Propuestas", porcentaje: "Porcentaje",
  total: "Total", mociones: "Mociones", saludos: "Saludos", proporcion_saludos: "Proporción de saludos", proporcion: "Proporción",
  reingresos: "Reingresos", grupo_nombre: "Grupo", congresistas: "Integrantes", diputados: "Diputados", senadores: "Senadores", proporcion_acumulada: "Proporción acumulada",
  resultado: "Resultado", votos_favor: "Votos a favor", votos_contra: "Votos en contra", abstenciones: "Abstenciones",
  concurrio: "Concurrió", fecha_concurrencia: "Fecha de concurrencia", en_agenda: "En agenda",
  mediana_dias_en_agenda: "Mediana de días en agenda", max_dias_en_agenda: "Máximo de días en agenda", aprobadas: "Aprobadas",
  dias_en_agenda: "Días en agenda", nombre: "Nombre", sexo: "Sexo", valor: "Valor", medida: "Medida",
  propuestas_como_autor_principal: "Propuestas como autor principal", propuestas_como_firmante: "Propuestas como autor o coautor",
  propuestas_principal_superaron_comision: "De ellas, superaron la comisión", mociones_firmadas: "Mociones firmadas",
  mociones_firmadas_no_saludo: "Mociones firmadas que no son de saludo", fecha_aprobacion_autografa: "Aprobación de la autógrafa",
  origen: "Origen", proponente: "Proponente", con_accion: "Con alguna acción", pendientes: "Pendientes",
  mediana_dias_primera_accion: "Mediana de días hasta la primera acción", mediana_dias_pendientes: "Mediana de días pendientes",
  p90_dias_pendientes: "Percentil 90 de días pendientes", grupo: "Grupo", con_dictamen: "Con dictamen",
  mediana_dias_a_dictamen: "Mediana de días hasta el dictamen", con_aprobacion: "Con aprobación",
  mediana_dias_dictamen_a_aprobacion: "Mediana de días del dictamen a la aprobación", fecha_evento: "Fecha", detalle: "Detalle",
  numero_ley: "Número de ley", fecha_publicacion: "Publicación en El Peruano", url_ley: "Ley en el ADLP",
  // Votaciones (Fase 3)
  votacion_id: "Acta", fecha: "Fecha", hora: "Hora", tipo_asunto: "Tipo de asunto", asunto: "Asunto",
  a_favor: "A favor", en_contra: "En contra", abstencion: "Abstención", sin_respuesta: "Sin respuesta", preside: "Preside",
  ausentes: "Ausentes", licencias: "Con licencia", suspendidos: "Suspendidos", registros: "Registros", control: "Validada contra",
  url_pdf: "Acta (PDF)", pasadas_de_lista: "Pasadas de lista", presente: "Presente", ausente: "Ausente", licencia: "Licencia",
  tasa_asistencia: "Asistencia", votaciones: "Votaciones", votos_emitidos: "Votos emitidos", tasa_participacion: "Participación",
  ausente_votacion: "Ausente en votaciones", licencia_votacion: "Licencia en votaciones", rice: "Índice de Rice",
  rice_promedio: "Índice de Rice promedio", rice_minimo: "Índice de Rice mínimo", votaciones_unanimes: "Votaciones sin división",
  presentes: "Presentes", quorum: "Quórum según el acta", quorum_calculado: "Quórum calculado (mitad más uno de los hábiles)",
  habiles: "Diputados hábiles", votos_requeridos: "Votos requeridos", alcanza: "Alcanzó los votos requeridos", regla: "Regla",
  resultado_portal: "Resultado según el portal", coincide_portal: "La regla explica el resultado del portal", interpretacion: "Lectura del tablero",
  firmas_registradas: "Firmas registradas (incluye retiradas)", firmas_minimas: "Firmas mínimas para presentarla", n_retiros_firma: "Retiros de firma",
  caso: "Caso", momento: "Momento", norma: "Norma", requeridos_con_todos: "Con los 130 escaños hábiles", pagina_pdf: "Página del PDF", significado: "Voto", bancada_acta: "Bancada en el acta",
  acta: "Acta", congresista: "Diputado", lectura: "Lectura", metodo: "Método", observacion: "Observación",
  documento: "Documento", ausencias: "Ausencias",
  // Comparativo 2021-2026 (Fase 4)
  dia: "Día del periodo", fecha_2021: "Fecha en 2021-2026", fecha_2026: "Fecha en 2026-2031",
  valor_2021: "2021-2026", valor_2026: "2026-2031", etiqueta: "Medida",
  por_congresista_2021: "Por escaño 2021-2026", por_congresista_2026: "Por escaño 2026-2031",
  desde: "Desde", hasta: "Hasta", periodo: "Periodo", pagina: "Página", valor_oficial: "Cifra oficial", valor_tablero: "Cifra del tablero",
  diferencia: "Diferencia", coincide: "Coincide", nota: "Explicación", url: "Documento oficial"
};

const enlace = (texto) => (u) => (u ? html`<a href=${u} target="_blank" rel="noopener">${texto}</a>` : "");
const siNo = (v) => (v === true ? "Sí" : v === false ? "No" : "");

// Formatos de celda para Inputs.table.
export const FORMATOS = {
  url_expediente: enlace("Ver expediente"), url_portal: enlace("Ver moción"), url_ley: enlace("Ver ley"), url_pdf: enlace("Ver acta"),
  fecha: fecha, mociones: (v) => (Array.isArray(v) ? v.join(", ") : v ?? ""),
  tasa_asistencia: (v) => (v == null ? "—" : `${(v * 100).toFixed(1)}%`), tasa_participacion: (v) => (v == null ? "—" : `${(v * 100).toFixed(1)}%`),
  rice: (v) => (v == null ? "—" : v.toFixed(2)), rice_promedio: (v) => (v == null ? "—" : v.toFixed(2)), rice_minimo: (v) => (v == null ? "—" : v.toFixed(2)),
  fecha_presentacion: fecha, fecha_aprobacion_autografa: fecha, fecha_concurrencia: fecha, fecha_evento: fecha, fecha_publicacion: fecha,
  es_remitida: siNo, es_reingreso: siNo, es_saludo: siNo, concurrio: siNo, alcanza: siNo, coincide_portal: siNo,
  fecha_2021: fecha, fecha_2026: fecha, desde: fecha, hasta: fecha, coincide: siNo, url: enlace("Ver PDF"),
  diferencia: (v) => (v == null ? "—" : v > 0 ? `+${v}` : String(v))
};
