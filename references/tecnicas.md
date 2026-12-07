# Técnicas

Solo lo que sirve para cualquier producto. Lo propio de uno concreto va en `productos/<nombre>/ficha.md`.

## Elegir motor
- **EEVEE** (usa la gráfica): superficies opacas. Primera opción.
- **Cycles**: vidrio, líquidos y transparencias. Mucho más lento; comprobar antes si ofrece la gráfica (en AMD necesita el runtime HIP).
- Si algo no parece real, revisar formas, materiales y luz antes que muestras o motor.

## Medir en las fotos
- Con foto frontal sobre blanco, sacar la silueta de la foto en vez de dibujarla a ojo (máscara, contornos y suavizado). Hacerlo con un `medir.py` en la carpeta del producto.
- Separar zonas de distinto material por color y textura. Lo que quede tapado, trazarlo a mano con una rejilla.

## Modelado
- Bordes biselados; nada de aristas vivas ni facetas. Piezas redondas torneadas y `set_sharp_from_angle`; perfiles curvos suavizados.
- Piezas blandas o ergonómicas: «hinchar» la silueta 2D (`delaunay_2d_cdt`, altura según la distancia al borde), cerrar la malla, remallar y alisar.
- Donde dos materiales son una misma pieza, continuar el volumen en la unión, sin escalón ni rendija.
- Cada elemento con su silueta real: confirmar el nombre y la forma de los objetos antes de modelarlos.
- Piezas que giran sobre ejes inclinados: animar en cuaternión.

## Materiales
- Rugosidad variada: ruido suave, arañazos y polvo. Una superficie uniforme parece falsa.
- Tejidos o materiales compuestos: patrón procedural a la escala real.
- Transparencias: cristal de cubierta en EEVEE con Transparent + Glossy y `BLENDED`; líquidos con *Volume Absorption*; etiquetas sobre vidrio, ocultas a los rayos indirectos.
- Pantallas y luces del producto: emisión sobre base negra.

## Luz y fondo
- Principal, contras y relleno, con contraste cálido/frío para separar el producto.
- HDRI, texturas y modelos de Poly Haven (CC0): `scripts/polyhaven.py` (quedan en `recursos/`, fuera de Git). Para decorados completos, `scripts/entornos.py` y `references/entornos.md`.
- A través de un material transparente debe verse el mismo fondo que ve la cámara.
- EEVEE: una luz pegada por detrás de una pieza fina se filtra y deja manchas.
- Reflejos que destellan en un giro: bajar el componente especular de esa luz.

## Que no parezca pegado ni de videojuego
- Contacto real con la superficie: reflejo, sombra y apoyo.
- Superficie con relieve; fondo con profundidad y desenfoque.
- Desorden creíble y a escala. Nada de rejillas de elementos idénticos.
- No mover piezas sin motivo.

## Cámara y acabado
- 70-85 mm con profundidad de campo moderada.
- Acabado de cámara con `sc["post_grano"]`, `sc["post_vineta"]` y `sc["post_aberracion"]` (lo aplica `scripts/render.py`); desenfoque de movimiento si la cámara se mueve.
- Fundido de un escenario a fondo liso: mezclar sus materiales con emisión, apagar sus luces y quitar el viñeteado.
- Texto sobre fondo claro: casi negro.
