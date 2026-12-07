---
name: media-producto
description: Método propio para producir imágenes, vídeos y animaciones de producto con Blender y Python, en local y sin servicios con créditos, para redes, web, tienda o anuncios. Úsala cuando se pida un render, foto, vídeo, anuncio, giro 360, reel o animación de un producto u objeto.
---

# Nuestro método de media de producto

Responde en el idioma del usuario. Todo en scripts de Python: MCP de Blender para diseñar y mirar, Blender en segundo plano para renderizar.

## Reglas
- Nada que consuma créditos o dinero (`generate_3d`, `generate_image`, `generate_video`, `generate_gaussian_world`, Seedance, Higgsfield, Meshy…). Poly Haven sí.
- Nunca borrar la escena del usuario: una escena nueva por producto.
- Marca, logo y diseño propios, o los del cliente si son suyos. Avisar si un nombre coincide con una marca real.
- Decir siempre qué se ha revisado y qué no.

## Fases
Se trabaja por pasadas, de barato a caro: boceto → materiales → acabado. Cada ✋ termina enseñando algo y esperando el visto bueno. No se pasa a la siguiente pasada sin él, porque cambiar forma o encuadre es barato en el boceto y caro después.

### 1. Encargo ✋
Rellenar `productos/<nombre>/ficha.md` a partir de `assets/ficha-producto.md`: producto, uso, piezas y formatos (`references/formatos.md`), estilo, textos y colores. Preguntar solo lo que cambie el resultado; el resto decidirlo y anotarlo.

### 2. Referencias
Si el usuario aporta fotos, usarlas como fuente principal: copiarlas a `productos/<nombre>/referencias/` (fuera de Git), recortar y aclarar cada zona antes de modelarla (así se ve si algo sobresale o está hundido y dónde cambia el material) y, si hay frontal sobre blanco, medir las formas en la foto. Para el producto y cada pieza que se vea de cerca, buscar fotos reales en el navegador integrado (solo mirarlas) y anotar la anatomía en la ficha. Mirar 2 o 3 fotos publicitarias para luz y composición, sin copiar ninguna.

### 3. Pasada 1: boceto 3D ✋
Antes de enseñarlo, comparar foto y modelo lado a lado y comprobar la escala real de lo que lo rodea (cada elemento de la escena, en proporción a las medidas reales del producto). Modelo en gris con las formas y proporciones reales, composición, bloques de los textos y movimiento de cámara. Sin materiales ni luces.
Enseñar un fotograma (`--boceto --fotograma N`) y, si hay vídeo, el movimiento completo (`--boceto`).
Se aprueba: forma, proporciones, encuadre, guion, duración y sitio de los textos.

### 4. Pasada 2: materiales ✋
Texturas, colores, etiquetas y logo, con luz sencilla y neutra. Enseñar uno o dos fotogramas.
Se aprueba: materiales, colores y marca.

### 5. Pasada 3: acabado ✋
Luces, sombras, reflejos, fondo, ambiente, profundidad de campo y efectos. Para más realismo: HDRI y texturas de Poly Haven (pedir permiso antes de descargar), desorden creíble en la escena y acabado de cámara (ver `references/tecnicas.md`). Primero un fotograma a calidad final, mirado a tamaño real y comparado con las referencias. Después, si hay vídeo, vista previa en movimiento (`--previa`).
Se aprueba: el aspecto final.

### 6. Producción y entrega
Render final sin opciones. Antes de lanzarlo, decir cuánto tardará (s/fotograma × fotogramas). Entregar en `salidas/` las piezas de la ficha, decir qué no se ha revisado y anotar lo aprendido: en `references/tecnicas.md` solo lo que sirva para cualquier producto, formulado en general; lo propio de este producto, en su `ficha.md`.

## Planos
`scripts/planos.py` monta la cámara a partir de un guion; las distancias salen del tamaño del producto. Usarlo por defecto. En el encargo, proponer un montaje de `references/montajes.md` según el uso y el producto, ajustarlo y anotarlo en la ficha para aprobarlo.

| Plano | Para qué |
|---|---|
| `presentacion` | Abrir: acercamiento lento |
| `macro` | Un detalle (`punto`) |
| `foco` | Pasar la atención de un punto a otro (`desde`, `hasta`) |
| `giro` | Enseñar el volumen (`grados`) |
| `cenital` | Forma vista desde arriba |
| `heroe` | Contrapicado que engrandece |
| `cierre` | Dejar hueco para el texto (`hueco`: derecha, izquierda, arriba, abajo) |
| `gancho` | Primer segundo en redes |
| `travelling` | Pasar por delante (`sentido`) |
| `revelado` | Aparecer desde el desenfoque o la sombra |
| `recorrido` | Ir de un detalle a otro (`puntos`) |

Transiciones con `"entrada"`: `corte`, `barrido`, `negro`, `blanco`.

Duración orientativa: 1,5-2,5 s por plano; 4 a 6 planos en 10-12 s. Con planos cercanos, revisar que no aparezcan reflejos de luces o huecos de decorado que antes no se veían. El guion va en un script del producto (`import planos`), como indica la cabecera de `scripts/planos.py`.

## Textos
Todo texto sobre el vídeo va con `scripts/texto.py` (no como objetos 3D de la escena): se coloca en las zonas seguras de la red, no se desenfoca ni cambia con la cámara, y `comprobar()` avisa si algo se sale. Llamarlo después de montar la cámara. Uso en la cabecera del script.

| Pieza | Para qué |
|---|---|
| `titulo` | Nombre y lema, con línea de acento |
| `lista` | Características que aparecen una a una |
| `rotulo` | Señalar una pieza; la línea la sigue al moverse la cámara |
| `accion` | Llamada a la acción final (recomendada por las plataformas, ver `references/montajes.md`) |

Criterio: una sola idea por plano, pocas palabras, al menos 1,5 s en pantalla, `tinta` clara sobre fondo oscuro y al revés. Comprobar que el rótulo señala una pieza visible en ese plano.

## Entornos
`scripts/entornos.py` pone el decorado, la luz y los apoyos alrededor del producto: `estudio_blanco`, `estudio_oscuro`, `marmol`, `madera` (de mesa), `galeria` (peana o suelo) y `salon` (suelo, productos grandes). Se llama después de modelar y antes de montar la cámara, con la escala real (`metros_por_unidad`); `--entorno` lo cambia sin tocar el script. Necesita `scripts/polyhaven.py` (pedir permiso antes de descargar). Devuelve el color de texto que mejor se lee.
`marmol` y `madera` son de mesa: solo para productos de hasta 20 cm. Con uno mayor se cambia solo a `galeria` y lo avisa: un objeto grande sobre una mesa con atrezo de mesa parece de juguete. En `galeria` y `salon` incluir un plano abierto para que se vea la sala.
El atrezo no puede tapar el producto en ningún momento del vídeo, y tampoco se aparta: es la cámara la que se adapta. Al montarla, `planos.py` comprueba con rayos cada plano y, si pasaría por detrás del atrezo, prueba el recorrido más parecido que no lo haga (más alta, desviada o con un giro más corto) y lo dice en el registro (`PLANO … ajustado`). Al elegir el guion, pensar ya en esto: con atrezo, mejor giros parciales y travellings por delante que giros completos a ras de mesa.
Reglas de integración y su porqué en `references/entornos.md`. Antes de producir, revisar una vista general sin desenfoque: apoyos, escala, bordes de mesa y luces que se vean.

## Formatos
Con `--formato`, el mismo guion sale en 16:9, 9:16, 4:5 o 1:1: la cámara se reencuadra, los textos cambian de sitio y de zona segura. Solo con scripts que usan `planos.py`.
- En los planos con texto, añadir `"deja": "arriba"` para que en cuadrado y vertical el producto no se pise.
- Mirar un fotograma de cada plano en cada formato antes de producir: el decorado pensado para horizontal puede quedar corto o vacío.
- Cada formato es un render completo; decir el tiempo total antes de lanzarlos, y de uno en uno.

## Renders sin sustos
- Probar cada cambio con fotogramas sueltos; el vídeo completo solo cuando gusten.
- Un único render a la vez: dos a la vez pueden colgar el equipo. Antes de uno largo, avisar para que el usuario guarde su trabajo.
- Renders de más de unos minutos, en segundo plano.
- Antes de producir, probar por separado los tramos delicados (fundidos, cambios de luz).
- Medir, no suponer: choques entre piezas, destellos y tiempos se pueden comprobar con un script.

## Cómo escribir el script del producto
Un solo script, ordenado en bloques: geometría y cámara (pasada 1), materiales (pasada 2), luces, mundo y efectos (pasada 3). En cada pasada se añade su bloque sin rehacer los anteriores.
```
blender -b --factory-startup -P <skill>/scripts/render.py -- productos/<nombre>/<nombre>.py <Escena> [--boceto|--previa] [--fotograma N] [--formato horizontal|vertical|retrato|cuadrado] [--entorno NOMBRE]
```
Es reanudable: si se corta, repetir la orden. Si cambia el script, empieza de cero.

Si el usuario pide cambiar algo de una pasada anterior, hacerlo y volver a enseñar desde esa pasada.

## Archivos de la skill
`<skill>` es la carpeta de esta skill (la «Base directory» que se indica al cargarla).

| Archivo | Para qué |
|---|---|
| `scripts/render.py` | Render reanudable: boceto, vista previa, fotograma suelto y vídeo |
| `scripts/planos.py` | Biblioteca de planos de cámara |
| `scripts/texto.py` | Rótulos y zonas seguras |
| `scripts/entornos.py` | Decorados, luz, apoyar y meter objetos |
| `scripts/formato.py` | Tamaños de cada formato |
| `scripts/post.py` | Grano, viñeteado y aberración (lo llama `render.py`) |
| `scripts/polyhaven.py` | Descarga HDRI, texturas y modelos libres a `recursos/` |
| `assets/ficha-producto.md` | Ficha en blanco de cada producto |
| `references/entornos.md` | Reglas de integración y esquemas de luz, con fuentes |
| `references/montajes.md` | Montajes tipo, qué plano usar y reglas con sus fuentes |
| `references/formatos.md` | Medidas para redes, web y tienda |
| `references/tecnicas.md` | Técnicas de modelado, materiales, luz y cámara |

En un proyecto nuevo, crear `productos/<nombre>/` con su `ficha.md` y su script, e ignorar en Git `salidas/`, `recursos/` y las referencias.
