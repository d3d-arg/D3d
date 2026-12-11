"""Genera una imagen con la vista previa (desde arriba) de todos los adornos.

Uso: python3 vista_previa.py nombres.txt fuentes/Pacifico-Regular.ttf ../vista_previa.png
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from adorno import _poligonos, geometria
from texto import Fuente

FONDO, BLANCO, ROJO = "#8a8a8a", "#f4f1ea", "#d8261f"


def main(lista, fuente_path, salida):
    fuente = Fuente(fuente_path)
    with open(lista, encoding="utf-8") as f:
        nombres = list(dict.fromkeys(l.strip() for l in f if l.strip()))
    cols = 5
    filas = (len(nombres) + cols - 1) // cols
    fig, axes = plt.subplots(filas, cols, figsize=(3.0 * cols, 3.4 * filas), facecolor=FONDO, squeeze=False)
    for ax in axes.flat:
        ax.axis("off")
    for ax, n in zip(axes.flat, nombres):
        base, letras = geometria(fuente, n)
        for geom, color, color_hueco in [(base, BLANCO, FONDO), (letras, ROJO, BLANCO)]:
            for p in _poligonos(geom):
                ax.fill(*p.exterior.xy, color=color, lw=0)
                for h in p.interiors:
                    ax.fill(*h.xy, color=color_hueco, lw=0)
        ax.set_aspect("equal")
        ax.set_xlim(-44, 44)
        ax.set_ylim(-42, 54)
        ax.set_title(n, color="white", fontsize=12)
    plt.tight_layout()
    plt.savefig(salida, dpi=90, facecolor=FONDO)


if __name__ == "__main__":
    main(*sys.argv[1:4])
