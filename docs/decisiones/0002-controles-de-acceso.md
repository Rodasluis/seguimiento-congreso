# 0002. No usar endpoints protegidos por captcha, tokens cifrados o credenciales

Fecha: 11/12/2026. Estado: adoptada.

## Contexto

Al leer el código público de los portales del Congreso aparecieron tres endpoints útiles con controles de acceso:

1. Exportación a Excel de SPLEY: exige un token de reCAPTCHA.
2. Detalle de expediente de SPLEY: exige un token que el navegador genera cifrando la hora actual con una clave incluida en el código.
3. Servicio del visor de sesiones (asistencia y votaciones): responde 401 y el cliente web envía credenciales fijas incrustadas.

Técnicamente se podrían replicar los tres desde el pipeline.

## Decisión

No se usan. La regla 6 del proyecto prohíbe eludir un bloqueo del servidor, y estos mecanismos existen precisamente para limitar el acceso automatizado. Usarlos expondría al OFC a un reclamo legítimo del Congreso y pondría en duda la neutralidad del observatorio.

## Consecuencias

- No hay historial de estados por propuesta. Los tiempos de trámite se calculan con las fechas de dictámenes y autógrafas, que sí son públicas.
- No hay votaciones nominales completas. La Fase 3 usa las actas escaneadas adjuntas a las mociones, que son documentos públicos.
- Si el OFC obtiene autorización del Congreso (convenio o solicitud de acceso a la información pública), basta con agregar un módulo en `pipeline/fuentes/`.
