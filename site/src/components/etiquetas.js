// Nombres visibles (en español) de los campos de las tablas y de los CSV.
import {html} from "npm:htl";
import {fecha} from "./formato.js";

export const ETIQUETAS = {
  propuesta_id: "Propuesta", codigo: "Moción", camara: "Cámara", camara_nombre: "Cámara", numero: "Número",
  fecha_presentacion: "Fecha de presentación", mes: "Mes", titulo: "Título", tipo: "Tipo", estado_spley: "Estado en SPLEY",
  etapa: "Etapa", etapa_nombre: "Etapa", tipo_proponente: "Tipo de proponente", es_remitida: "Remitida por la otra cámara",
  bancada_id: "Bancada (código)", bancada: "Bancada", autor_principal: "Autor principal", primer_firmante: "Primer firmante",
  n_autores: "Número de autores", es_reingreso: "Reingreso (ANTES PL)", url_expediente: "Expediente", url_portal: "Registro",
  tipo_portal: "Tipo en el portal", categoria: "Categoría", es_saludo: "Es saludo", estado_portal: "Estado en el portal",
  estado: "Estado", n_firmantes: "Firmantes", dias_hasta_primera_accion: "Días hasta la primera acción",
  dias_sin_movimiento: "Días sin movimiento", dias_desde_presentacion: "Días desde la presentación", sumilla: "Sumilla",
  presentadas: "Presentadas", superaron: "Superaron la comisión", tasa: "Tasa", propuestas: "Propuestas", porcentaje: "Porcentaje",
  total: "Total", mociones: "Mociones", saludos: "Saludos", proporcion_saludos: "Proporción de saludos", proporcion: "Proporción",
  reingresos: "Reingresos", grupo_nombre: "Grupo", congresistas: "Congresistas", proporcion_acumulada: "Proporción acumulada",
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
  mediana_dias_dictamen_a_aprobacion: "Mediana de días del dictamen a la aprobación", fecha_evento: "Fecha", detalle: "Detalle"
};

const enlace = (texto) => (u) => (u ? html`<a href=${u} target="_blank" rel="noopener">${texto}</a>` : "");
const siNo = (v) => (v === true ? "Sí" : v === false ? "No" : "");

// Formatos de celda para Inputs.table.
export const FORMATOS = {
  url_expediente: enlace("Ver expediente"), url_portal: enlace("Ver moción"),
  fecha_presentacion: fecha, fecha_aprobacion_autografa: fecha, fecha_concurrencia: fecha, fecha_evento: fecha,
  es_remitida: siNo, es_reingreso: siNo, es_saludo: siNo, concurrio: siNo
};
