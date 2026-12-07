# Entornos

Cómo integrar un producto en un decorado para que parezca fotografiado, no pegado. Lo marcado **[F]** sale de guías de fotografía de producto (fuentes al final); **[Criterio]** es lo comprobado en nuestros renders.

## Los cuatro entornos de `scripts/entornos.py`

| Entorno | Esquema de luz | Para qué |
|---|---|---|
| `estudio_blanco` | Ciclorama blanco; softbox grande casi cenital, principal a unos 45° algo por encima, relleno suave, recorte trasero y luz aparte para el fondo [F1–F3] | Tienda, catálogo, productos de cualquier color |
| `estudio_oscuro` | Fondo gris carbón y suelo de metacrilato negro; dos tiras detrás y a los lados para recortar los bordes, con rejilla para que no manchen el fondo [F4–F6] | Lujo, vidrio, metal, productos con luz propia |
| `marmol` (hasta 20 cm) | Encimera de mármol, luz de ventana con sombra de persiana, jarrón y planta desenfocados detrás | Cosmética, baño, hogar |
| `madera` (hasta 20 cm) | Mesa de madera, luz cálida de tarde, libros apilados con una planta y un limón | Estilo de vida, comida, regalo, tecnología cálida |
| `galeria` (20 cm o más) | Sala de exposición de 7 × 7 m: hormigón, paredes blancas, ventanal con sol. Hasta 60 cm, el producto va sobre una peana de 90 cm (las de exposición miden 60-100 cm con tablero de 38-55 cm [F9]); más grande, en el suelo. Planta grande y una segunda peana más baja con un jarrón, a otra altura [F9] | Tecnología, accesorios, objetos de diseño medianos |
| `salon` (grandes) | Salón de 6 × 5,4 m con suelo de espiga, ventana con sol y luz de cielo, planta y estantería contra la pared | Muebles, bicicletas, electrodomésticos |

En `galeria` y `salon` hay una habitación real con ventana: el sol entra por el hueco y dibuja la sombra de los parteluces; por la ventana se ve el cielo del HDRI. En `marmol` y `madera` el fondo es el propio HDRI (una foto real de 360°) desenfocado: el giro de cámara funciona en cualquier dirección. Los estudios son un ciclorama cerrado alrededor del producto.

## Reglas de integración [Criterio salvo indicación]

**Escala.** Indicar siempre `metros_por_unidad`. Mesa, atrezo y luces salen del tamaño real del producto: un limón mide lo que mide un limón al lado de un frasco de 11 cm o de un volante de 30 cm. Tres cosas delatan una escala falsa (efecto maqueta):
- **Mesa para todo.** Los decorados de mesa (`marmol`, `madera`) solo valen hasta unos 20 cm (`MESA_MAXIMO`). Un objeto mayor sobre una mesa con atrezo de mesa parece un juguete, aunque todo esté a escala: el entorno pasa solo a `galeria`, donde va sobre una peana o en el suelo.
- **Distancias proporcionales al producto.** El atrezo se separa en metros reales, no en tamaños de producto: si un volante empuja la planta a un metro, la planta parece diminuta y el volante, un juguete.
- **Desenfoque de maqueta.** El diafragma de `planos.py` es un número f real y se convierte con la escala; un producto grande con el desenfoque de uno pequeño parece una miniatura.

**Apoyo.** El producto descansa en la superficie a la altura de su punto más bajo. El atrezo se apoya con rayos (`apoyar`): toca, no flota ni se hunde. Para poner algo encima de otra cosa se apoya sobre esa cosa (planta sobre libros); para meterlo dentro, `meter`. Cada objeto en su postura natural: un limón tumbado, un libro con el lomo legible, un volante con soporte.

**Atrezo.** Coherente con el producto en uso y tamaño, detrás y desenfocado: sitúa la escena sin competir [F7, F8].

**Atrezo y movimientos de cámara.** Un objeto que queda detrás en el plano de presentación queda delante en un giro o un travelling. El atrezo no se mueve para despejar (dejaría de verse o de tener sentido donde está): se adaptan las cámaras. `planos.montar` lanza rayos desde cada posición de cámara (cada 3 fotogramas) al producto y, si el atrezo se interpone, prueba en orden: subir la cámara, desviarla hacia un lado y, en los giros, acortarlos. Elige el primer recorrido limpio y lo anota en el registro. Al escribir el guion conviene elegir ya movimientos compatibles con el atrezo: giros parciales por el lado libre, travellings por delante, cenitales. Revisar también que el atrezo no quede pegado al borde del encuadre.

**Habitaciones.** Medidas reales, no proporcionales al producto. La cámara no puede salir: `planos.py` acorta el objetivo lo necesario (como un fotógrafo en un interior) usando `radio_libre`. Los muebles van contra la pared (`contra_pared`), no en mitad de la sala. El sol, bajo, para que entre por el hueco de la ventana y llegue al producto; un cielo azul que lo ilumina todo enfría las paredes: luz de rebote cálida y pared con tinte cálido. En estos entornos conviene un plano abierto (`presentacion` con `distancia` 2-3) para que se vea dónde está el producto; con el encuadre ajustado al producto la sala no se aprecia.

**Superficies.** Sin bordes a la vista: la mesa se alarga hacia la cámara y a los lados lo necesario para que ningún plano (tampoco en vertical) vea su canto. Un borde visible con el fondo debajo hace que todo parezca flotar.

**Sombras.** La sombra de contacto es lo que más ancla el producto. Luces grandes y cercanas = sombras suaves; el sol de ventana con ángulo pequeño = sombras nítidas [F7]. Un relleno muy fuerte borra la sombra de contacto.

**Reflejos.**
- Las luces de área ya se ven en los reflejos con su forma; no añadir paneles emisivos aparte (cruzaban el vidrio en diagonal).
- Ningún softbox puede atravesar el suelo: su reflejo en una superficie brillante sale cortado.
- Las luces que solo iluminan el decorado no deben aparecer en los brillos del producto (`reflejo=False`).
- En superficies muy brillantes (metacrilato, mármol pulido) el reflejo debe ser suave, no espejo.

**Vidrio y líquidos.** Una luz baja justo detrás (`trasluz`) hace que el líquido brille sin lavar la etiqueta; poca potencia. El foco de luz no debe verse a través del vidrio.

**Fondo oscuro en EEVEE.** Sin HDRI: donde el reflejo del suelo no encuentra la pared, EEVEE muestra el HDRI y aparece una franja.

**Desenfoque.** Números f reales: f/8-f/11 para el producto entero, f/2-f/5,6 para detalles. El producto debe seguir nítido.

## Recursos (Poly Haven, CC0)
Se descargan con `scripts/polyhaven.py [raíz] [entorno]`, a `recursos/polyhaven/` (fuera de Git):
- HDRI: `studio_small_09`, `modern_bathroom`, `photo_studio_loft_hall`, `kloofendal_48d_partly_cloudy_puresky` (exterior, por la ventana).
- Texturas: `wood_table_001`, `smooth_concrete_floor`, `white_plaster_02`, `herringbone_parquet`. El mármol es procedural: Poly Haven solo tiene mármol en baldosas.
- Modelos: `ceramic_vase_02`, `potted_plant_04`, `book_encyclopedia_set_01`, `lemon`, `potted_plant_02`, `wooden_display_shelves_01`.

## Antes de producir
Renderizar un fotograma de cada plano y una vista general sin desenfoque para comprobar apoyos, escala y que no se vean bordes ni luces.

## Fuentes
- F1 The Digital Picture, montaje general de fotografía de producto: https://the-digital-picture.com/Photography-Tips/Product-Photography.aspx
- F2 Format, montaje de fotografía de producto: https://www.format.com/magazine/product-photography-setup
- F3 Envato Tuts+, fondo blanco puro: https://photography.tutsplus.com/tutorials/photograph-on-a-purely-white-background--cms-23013
- F4 PetaPixel, vidrio con fondo negro: https://petapixel.com/2021/10/29/how-to-shoot-clean-glassware-with-speedlights-on-a-black-background
- F5 PetaPixel, luz de recorte con tira: https://petapixel.com/2016/06/06/basic-rim-lighting-striplight
- F6 Strobist, juguetes negros sobre metacrilato: https://strobist.blogspot.com/2013/01/on-assignment-shiny-black-toys.html
- F7 Shopify, fotografía de producto con luz natural: https://www.shopify.com/blog/natural-lighting-product-photography
- F8 Adobe, atrezo en fotografía de producto: https://www.adobe.com/creativecloud/photography/discover/product-photography-props.html
- F9 Slimline Warehouse, peanas de exposición (alturas y tableros habituales; catálogo comercial, solo como referencia de medidas): https://slimlinewarehouse.com.au/dscb36wt/tall-white-wooden-plinth y https://www.slimlinewarehouse.com.au/dscb24wt/61cm-display-plinth
