# Guía de montajes

Consultada en diciembre de 2026. Cada regla lleva su origen: **[F1]…[F6]** son recomendaciones publicadas por la plataforma u organismo; **[Criterio]** es juicio propio o experiencia de nuestros proyectos y no está probado con datos.

Las fuentes de plataformas son interesadas y sus cifras de resultados son correlacionales: son un buen punto de partida, no una garantía. Revisar la fuente antes de una campaña de pago y probar variantes (TikTok recomienda 3-5 creatividades por grupo [F1]).

## Reglas con fuente

| Regla | Origen |
|---|---|
| Presentar la propuesta en los primeros 3 s y concentrar el gancho en los 6 primeros | F1 |
| Ir al grano, ritmo ágil y encuadre cercano; colores vivos y con contraste | F2 |
| Terminar con una llamada a la acción | F1, F2, F5 |
| Vertical 9:16 para redes; mínimo 720p | F1, F3 |
| En Reels, el 35 % inferior sin texto, logotipos ni elementos clave | F3 |
| Pensar los Reels con sonido; reforzar el mensaje con audio y texto sin que compitan | F2, F3 |
| Tienda (vídeo patrocinado de Amazon): 7 s o más, 16:9 a 1920×1080, producto ≥ 50 % del encuadre, sin audio, sin fotogramas borrosos ni pase de diapositivas | F4 |
| Web: lo más corto posible, arrancar fuerte, que el usuario pueda parar y reproducir; subtítulos si hay voz | F5 |
| Web: movimiento automático de más de 5 s junto a otro contenido necesita pausa o parada (WCAG 2.2.2); nada de destellos de más de 3 por segundo | F6 |
| Web en bucle: `autoplay muted loop playsinline`, sin pista de audio, WebM con MP4 de respaldo | F7 |

Dato incómodo: TikTok recomienda además personas en cámara y un estilo poco pulido [F1], y Amazon, alguien usando el producto [F4]. Un 3D limpio de producto no es lo que más favorecen; si el objetivo es venta en redes, proponer combinarlo con grabación real.

## Montajes tipo [Criterio, apoyado en las reglas de arriba]

| Montaje | Guion (segundos) |
|---|---|
| Reel o TikTok, 10 s, 9:16 | `gancho` 1,2 · `macro` 1,8 (barrido) · `giro` 3 · `travelling` 1,8 (barrido) · `cierre` 2,2 (hueco arriba) |
| Lanzamiento, 12 s | `revelado` 2,5 (negro) · `heroe` 2 · `recorrido` 3 · `giro` 2 · `cierre` 2,5 |
| Anuncio horizontal, 15 s | `gancho` 1,5 · `presentacion` 2,5 · `macro` 2 · `foco` 2 · `travelling` 2 · `giro` 2,5 · `cierre` 2,5 |
| Cabecera web en bucle, 6 s | `giro` 360° completo: empieza y acaba igual. Con botón de pausa [F6] |
| Tienda, 15 s, 16:9 | `presentacion` 3 · `giro` 5 · `recorrido` 4 · `cierre` 3. Sin barridos ni desenfoques largos [F4] |

Los planos de menos de 1,2 s no se leen; más de 3 s sin cambio aburre. [Criterio]

## Qué plano según el producto [Criterio]

| Producto | Funciona | Cuidado con |
|---|---|---|
| Pequeño o con joya de detalle | `macro`, `foco`, `revelado` | Poco foco: que lo importante quede nítido |
| Plano (volante, mando, teclado) | `presentacion` de frente, `recorrido`, `cenital` | `heroe` y los giros de canto se ven pobres |
| Alto (botella, frasco) | `heroe`, `travelling`, `foco` | `cenital` lo aplasta y lo apaga |
| Vidrio o brillante | `travelling`, `giro` parcial | Al cambiar de ángulo aparecen reflejos de las luces |
| Con muchas piezas | `recorrido` | Cada parada, al menos 1 s |

## Transiciones [Criterio]
- `corte`: la de por defecto.
- `barrido`: ritmo en redes; como mucho dos por vídeo.
- `negro`: abrir o separar bloques. `blanco`: pasar a fondo de estudio claro.
- No hay fundido encadenado entre planos.

## Antes de entregar
- Texto con `scripts/texto.py` y `red` correcta; en Reels respeta el 35 % inferior [F3]. Los márgenes superior y laterales son [Criterio].
- El `giro` completo exige la parte trasera acabada.
- Texto: pocas palabras, tamaño legible en móvil y fuera de las zonas de interfaz. Amazon limita títulos a 3 palabras o 15 caracteres [F4].

## Fuentes
- F1 TikTok Ads, buenas prácticas creativas (actualizada en junio de 2025): https://ads.tiktok.com/help/article/creative-best-practices
- F2 Google Ads, ABCD de los anuncios de vídeo: https://support.google.com/google-ads/answer/14783551
- F3 Meta, anuncios en Reels: https://developers.facebook.com/documentation/ads-commerce/marketing-api/creative/reels-ads
- F4 Amazon Ads, Sponsored Products video (leída en parte): https://advertising.amazon.com/library/guides/sponsored-products-video
- F5 Nielsen Norman Group, usabilidad del vídeo (2014): https://www.nngroup.com/articles/video-usability/
- F6 W3C, WCAG 2.2.2 Pausar, detener, ocultar: https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html
- F7 web.dev, rendimiento de vídeo: https://web.dev/learn/performance/video-performance
