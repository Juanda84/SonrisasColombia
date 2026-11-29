# Material pendiente para sonrisascolombia.com

En el sitio, cada recuadro punteado con la etiqueta **"Contenido pendiente"** empieza por **"Aquí pones:"** y dice qué va en ese lugar. Todos los textos están en `src/content.json` (español en `es`, inglés en `en`). Al reemplazar un texto que empieza por "Aquí pones:", el recuadro desaparece solo y se muestra el contenido normal.

## 1. Precios (lo más urgente)

Están en **un solo lugar**: `PRICES` en `src/build.py` (USD por diente). Se actualizan solos en portada, tratamientos, calculadora, tabla comparativa y preguntas frecuentes.

| Dato | Valor de referencia actual | Fuente aproximada (nov. 2026) |
|---|---|---|
| Resina en Colombia | USD 180 | Rango de mercado USD 120–400 |
| Porcelana en Colombia | USD 420 | Rango de mercado USD 300–650 |
| Resina en Puerto Rico | USD 400 | Estimado (no hay buen dato público) |
| Porcelana en Puerto Rico | USD 750 | Rango USD 600–900 |
| Resina en EE. UU. | USD 800 | Promedio nacional |
| Porcelana en EE. UU. | USD 1.450 | Promedio nacional |
| Ortodoncia "desde" | — | `treatments[2].price` en `content.json` |

Confirma también los días de referencia en Colombia (hoy: resina 3–5 días, porcelana 7–10 días).

## 2. Fotos

| Dónde | Qué necesitas | Formato sugerido |
|---|---|---|
| Resultados | Foto real ANTES de un paciente, con autorización firmada | Horizontal 4:3, 1600×1200, mismo encuadre que el DESPUÉS |
| Resultados | Foto real DESPUÉS del mismo paciente, misma luz y ángulo | Horizontal 4:3, 1600×1200 |
| Ciudades (opcional) | Fotos reales de las 5 sedes (hoy se ven fotos de cada ciudad) | Horizontal, 1600×1000 |

- Navidad en Armenia: no hay fotos libres del alumbrado de Armenia. Por ahora se muestran fotos del Quindío (faroles de Quimbaya, la plaza de Salento y faroles de la Noche de Velitas). Si tienes fotos propias del alumbrado de Armenia, cámbialas por `site/assets/xmas-armenia-*`.

## 3. Textos y datos

- **Direcciones de las 5 sedes** (Bogotá, Medellín, Cali, Pereira y Armenia).
- **¿Ofrecen traslado desde el aeropuerto?** Sí o no, y en qué ciudades.
- **Garantía** de las carillas (años en porcelana y en resina).
- **Formas de pago** (tarjeta, transferencia, financiación).
- **Datos legales:** razón social, NIT y dirección del responsable (pie de página).
- **Política de tratamiento de datos** completa (enlace en el aviso de privacidad).

## 4. Revisar antes de anunciar

- "Te respondemos con un estimado": confirma que el equipo puede contestar rápido por WhatsApp.
- "Vuelos desde San Juan" (Bogotá): verifica las rutas vigentes antes de pautar.
- La indexación ya está activa con `ENABLE_INDEXING=true`. Usa `false` solo para una copia privada de revisión.

## 5. SEO, GEO y AEO (fuera del código)

- **Indexación:** `ENABLE_INDEXING=true` debe permanecer configurado en Coolify para que Google y las IAs puedan rastrear el sitio.
- **Google Business Profile:** un perfil por sede (Bogotá, Medellín, Cali, Pereira) con dirección, horario, fotos y el enlace a su página (`/carillas-<ciudad>/`).
- **Google Search Console:** verificar el dominio y enviar `https://sonrisascolombia.com/sitemap.xml`.
- **Reseñas reales** en Google de pacientes de Puerto Rico y EE. UU. para fortalecer los perfiles de cada sede.
- **Redes sociales:** cuando existan, agregar sus enlaces en `sameAs` (datos estructurados) para que Google y las IAs conecten la marca.
