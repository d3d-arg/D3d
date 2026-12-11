# Adornos navideños con nombre — STL

Bolas de Navidad planas con el nombre en cursiva, en relieve y en rojo, sobre un
contorno blanco. Llevan argolla para colgar, 3 estrellitas colgantes arriba y 3
arbolitos abajo.

![Vista previa](vista_previa.png)

## Medidas

- 75 mm de ancho × 89 mm de alto (con la argolla).
- Base blanca: 3,0 mm de espesor. Letras rojas: sobresalen 1,2 mm (total 4,2 mm).
- Unos 8 cm³ por adorno (aprox. 10 g de filamento).
- Los nombres cortos (Sole, Juan, Yaya…) llevan una barrita detrás que une el nombre
  con el aro; en los nombres largos queda oculta debajo del contorno.

## Archivos

**`stl_completos/`**: los 30 adornos completos, un STL por nombre (`Mariano.stl`, `Sole.stl`…).
También están todos juntos en `adornos_completos_stl.zip`.

Además, para impresión multicolor por partes, 
En `stl/<Nombre>/` hay 3 archivos por nombre, alineados entre sí:

| Archivo | Para qué |
|---|---|
| `<Nombre>_base_blanco.stl` | La bola blanca (aro, argolla, estrellas, arbolitos, contorno del nombre). |
| `<Nombre>_texto_rojo.stl` | Solo las letras rojas, apoyadas sobre la base. |
| `<Nombre>_completo.stl` | Todo en una sola pieza, para impresoras de un solo color. |

**Victoria** y **Julieta** están dos veces en la lista: imprimí 2 de cada uno
(30 nombres distintos, 32 adornos en total).

## Cómo imprimir

**Con AMS / multicolor (Bambu Studio, OrcaSlicer, PrusaSlicer):**
1. Arrastrá juntos `_base_blanco.stl` y `_texto_rojo.stl` del mismo nombre.
2. Cuando pregunte si querés cargarlos como un solo objeto con varias partes, respondé **Sí**.
3. Asigná el filamento blanco a la base y el rojo al texto.

**Con un solo extrusor (cambio de filamento):**
1. Cargá el STL del nombre desde `stl_completos/`.
2. En la vista de capas, agregá un cambio de filamento (o pausa) en la primera capa
   por encima de los 3,0 mm (3,2 mm si imprimís a 0,2 mm de capa).
3. Empezá en blanco y cambiá a rojo cuando la impresora se detenga.

Recomendado: capa de 0,2 mm, 15–20 % de relleno, sin soportes, cara plana sobre la cama.

## Volver a generar (otros nombres)

```bash
pip install -r generador/requirements.txt
cd generador
# editar nombres.txt (un nombre por línea)
python3 adorno.py --nombres nombres.txt --fuente fuentes/Pacifico-Regular.ttf --salida ../stl
python3 vista_previa.py nombres.txt fuentes/Pacifico-Regular.ttf ../vista_previa.png
```

Las medidas (diámetro, espesores, tamaño del texto) están al principio de
`generador/adorno.py`. Fuente: Pacifico (licencia SIL Open Font License, ver
`generador/fuentes/OFL.txt`).
