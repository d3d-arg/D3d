"""Genera adornos navideños planos (bola de Navidad) con un nombre en relieve.

Por cada nombre se generan 3 STL alineados entre sí:
  - <Nombre>_base_blanco.stl : la bola (aro, gancho, estrellas, arbolitos y
                               el contorno blanco del nombre).
  - <Nombre>_texto_rojo.stl  : solo las letras, apoyadas sobre la base.
  - <Nombre>_completo.stl    : todo en una sola pieza (para imprimir con
                               una sola boquilla y cambio de filamento).
Además, opcionalmente:
  - <Nombre>.3mf (--salida-3mf): un objeto con dos partes que ya viene con
    la base en el filamento 1 (blanco) y las letras en el filamento 2 (rojo).
  - <Nombre>.stl (--salida-completos): la pieza completa, todos en una carpeta.

Uso:
    python3 adorno.py --nombres nombres.txt --fuente fuentes/Pacifico-Regular.ttf \
        --salida ../stl --salida-3mf ../3mf_color --salida-completos ../stl_completos
"""
import argparse
import math
import os
import unicodedata

import numpy as np
import trimesh
from shapely import affinity
from shapely.geometry import MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

from exportar_3mf import exportar_3mf
from texto import Fuente

# ---------------------------------------------------------------- medidas (mm)
R_EXT = 37.5          # radio exterior del aro (diámetro 75 mm)
ANCHO_ARO = 4.0
R_INT = R_EXT - ANCHO_ARO

ESPESOR_BASE = 3.0    # parte blanca
ESPESOR_TEXTO = 1.2   # cuánto sobresalen las letras rojas

CONTORNO_TEXTO = 2.0  # borde blanco alrededor de las letras
TEXTO_ANCHO_MAX = 72.0
TEXTO_ALTO_MAX = 23.0
TEXTO_CENTRO_Y = -4.5

ANCHO_HILO = 1.4      # hilos de las estrellas
BARRA_ALTO = 3.5      # barra de unión (solo visible en nombres cortos)


def estrella(cx, cy, r, puntas=5, rel_int=0.42):
    pts = []
    for i in range(puntas * 2):
        ang = math.pi / 2 + i * math.pi / puntas
        rr = r if i % 2 == 0 else r * rel_int
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    return Polygon(pts)


def arbolito(cx, y_base, alto):
    """Pino de 3 pisos con tronco. y_base es el pie del tronco."""
    h = alto
    tronco = box(cx - 0.08 * h, y_base, cx + 0.08 * h, y_base + 0.2 * h)
    pisos = []
    for (y0, y1, ancho) in [(0.17, 0.55, 0.66), (0.40, 0.78, 0.52), (0.62, 1.0, 0.38)]:
        pisos.append(Polygon([
            (cx - ancho / 2 * h, y_base + y0 * h),
            (cx + ancho / 2 * h, y_base + y0 * h),
            (cx, y_base + y1 * h),
        ]))
    return unary_union([tronco] + pisos)


def y_borde_inferior(x):
    """Altura del borde interior del aro (parte de abajo) en la posición x."""
    return -math.sqrt(R_INT**2 - x**2)


def y_borde_superior(x):
    return math.sqrt(R_INT**2 - x**2)


def bola_decorada():
    """Aro + tapita + gancho + estrellas colgantes + arbolitos."""
    piezas = []

    # aro
    piezas.append(Point(0, 0).buffer(R_EXT, 256).difference(Point(0, 0).buffer(R_INT, 256)))

    # tapita de la bola y argolla para colgar
    tapa_y0, tapa_y1 = R_EXT - 1.5, R_EXT + 5.0
    piezas.append(box(-7.0, tapa_y0, 7.0, tapa_y1).buffer(0.6, join_style=1).buffer(-0.6, join_style=1))
    argolla_cy = tapa_y1 + 3.6
    piezas.append(Point(0, argolla_cy).buffer(5.3, 128).difference(Point(0, argolla_cy).buffer(3.0, 128)))

    # estrellas colgando de hilos
    for (x, cy, r) in [(-15.0, 20.5, 4.8), (0.0, 15.0, 6.0), (15.0, 20.5, 4.8)]:
        arriba = y_borde_superior(x) + 1.0
        piezas.append(box(x - ANCHO_HILO / 2, cy, x + ANCHO_HILO / 2, arriba))
        piezas.append(estrella(x, cy, r))

    # arbolitos apoyados en el borde de abajo
    for (x, alto) in [(-15.5, 10.0), (0.0, 14.0), (15.5, 10.0)]:
        y0 = y_borde_inferior(abs(x) + 0.08 * alto) - 1.0  # se mete 1 mm en el aro
        piezas.append(arbolito(x, y0, alto + 1.0))

    return unary_union(piezas)


def colocar_texto(fuente, nombre):
    """Escala y centra el nombre. Devuelve (letras, y_centro_barra)."""
    g = fuente.texto(nombre)
    minx, miny, maxx, maxy = g.bounds
    w, h = maxx - minx, maxy - miny
    s = min(TEXTO_ANCHO_MAX / w, TEXTO_ALTO_MAX / h)
    g = affinity.scale(g, s, s, origin=(0, 0))
    minx, miny, maxx, maxy = g.bounds
    dx = -(minx + maxx) / 2
    dy = TEXTO_CENTRO_Y - (miny + maxy) / 2
    g = affinity.translate(g, dx, dy)
    # la barra pasa por el medio de las minúsculas (entre línea base y altura x)
    y_barra = dy + fuente.x_height * s / 2
    return g, y_barra


def geometria(fuente, nombre):
    letras, y_barra = colocar_texto(fuente, nombre)
    contorno = letras.buffer(CONTORNO_TEXTO, 64)
    barra = box(-R_EXT + 1.0, y_barra - BARRA_ALTO / 2, R_EXT - 1.0, y_barra + BARRA_ALTO / 2)
    base = unary_union([bola_decorada(), contorno, barra])
    # cierra rendijas menores a 1 mm (imposibles de imprimir) y redondea esquinas internas
    base = base.buffer(0.5, 32).buffer(-0.5, 32)
    base = unary_union([base, contorno])
    return base, letras


def _poligonos(geom):
    if isinstance(geom, Polygon):
        return [geom]
    if isinstance(geom, MultiPolygon):
        return list(geom.geoms)
    return [g for g in getattr(geom, "geoms", []) if isinstance(g, Polygon)]


def extruir(geom, z0, alto):
    mallas = []
    for p in _poligonos(geom):
        if p.area < 0.05:
            continue
        p = p.simplify(0.02, preserve_topology=True)
        m = trimesh.creation.extrude_polygon(p, alto, engine="earcut")
        m.apply_translation([0, 0, z0])
        mallas.append(m)
    return trimesh.util.concatenate(mallas)


def nombre_archivo(nombre):
    s = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    return "".join(c for c in s if c.isalnum() or c in "-_")


def generar(fuente, nombre, carpeta, carpeta_3mf=None, carpeta_completos=None):
    base2d, letras2d = geometria(fuente, nombre)
    assert isinstance(base2d, Polygon), f"{nombre}: la base quedó en varias piezas"

    base = extruir(base2d, 0.0, ESPESOR_BASE)
    texto = extruir(letras2d, ESPESOR_BASE, ESPESOR_TEXTO)
    # pieza única: las letras arrancan un poco dentro de la base para que la unión sea sólida
    texto_solapado = extruir(letras2d, ESPESOR_BASE - 0.4, ESPESOR_TEXTO + 0.4)
    completo = trimesh.boolean.union([base, texto_solapado], engine="manifold")

    for m, etiqueta in [(base, "base"), (texto, "texto"), (completo, "completo")]:
        assert m.is_watertight, f"{nombre}: malla {etiqueta} no es cerrada"

    archivo = nombre_archivo(nombre)
    destino = os.path.join(carpeta, archivo)
    os.makedirs(destino, exist_ok=True)
    base.export(os.path.join(destino, f"{archivo}_base_blanco.stl"))
    texto.export(os.path.join(destino, f"{archivo}_texto_rojo.stl"))
    completo.export(os.path.join(destino, f"{archivo}_completo.stl"))
    if carpeta_completos:
        os.makedirs(carpeta_completos, exist_ok=True)
        completo.export(os.path.join(carpeta_completos, f"{archivo}.stl"))
    if carpeta_3mf:
        os.makedirs(carpeta_3mf, exist_ok=True)
        exportar_3mf(os.path.join(carpeta_3mf, f"{archivo}.3mf"), nombre,
                     [("base (blanco)", base, 1), ("texto (rojo)", texto, 2)])
    return base2d, letras2d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nombres", required=True)
    ap.add_argument("--fuente", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--salida-3mf")
    ap.add_argument("--salida-completos")
    args = ap.parse_args()

    fuente = Fuente(args.fuente)
    with open(args.nombres, encoding="utf-8") as f:
        nombres = [l.strip() for l in f if l.strip()]

    vistos = set()
    for n in nombres:
        if n in vistos:
            continue
        vistos.add(n)
        base2d, letras2d = generar(fuente, n, args.salida, args.salida_3mf, args.salida_completos)
        b = base2d.bounds
        print(f"{n:12s} {b[2]-b[0]:5.1f} x {b[3]-b[1]:5.1f} mm")


if __name__ == "__main__":
    main()
