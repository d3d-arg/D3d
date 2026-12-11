"""Convierte texto en polígonos 2D (shapely) usando una fuente TTF.

Usa HarfBuzz para el shaping (kerning y ligaduras, importante en fuentes
script donde las letras se unen) y fontTools para leer los contornos.
El relleno sigue la regla "nonzero" de TrueType, así que los contornos
solapados dentro de un glifo se resuelven bien.
"""
from functools import lru_cache

import uharfbuzz as hb
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import polygonize, unary_union
from shapely import affinity


class _FlattenPen(BasePen):
    """Pen que aproxima las curvas con segmentos rectos."""

    def __init__(self, glyphset, steps=12):
        super().__init__(glyphset)
        self.steps = steps
        self.contours = []
        self._cur = None

    def _moveTo(self, p):
        self._cur = [p]

    def _lineTo(self, p):
        self._cur.append(p)

    def _curveToOne(self, p1, p2, p3):
        p0 = self._cur[-1]
        for i in range(1, self.steps + 1):
            t = i / self.steps
            mt = 1 - t
            x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
            y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
            self._cur.append((x, y))

    def _qCurveToOne(self, p1, p2):
        p0 = self._cur[-1]
        for i in range(1, self.steps + 1):
            t = i / self.steps
            mt = 1 - t
            x = mt**2 * p0[0] + 2 * mt * t * p1[0] + t**2 * p2[0]
            y = mt**2 * p0[1] + 2 * mt * t * p1[1] + t**2 * p2[1]
            self._cur.append((x, y))

    def _closePath(self):
        if self._cur and len(self._cur) >= 3:
            self.contours.append(self._cur)
        self._cur = None

    _endPath = _closePath


def _winding(pt, contour):
    """Número de vueltas (winding number) de un contorno alrededor de pt."""
    x, y = pt
    w = 0
    n = len(contour)
    for i in range(n):
        x0, y0 = contour[i]
        x1, y1 = contour[(i + 1) % n]
        if y0 <= y:
            if y1 > y and (x1 - x0) * (y - y0) - (x - x0) * (y1 - y0) > 0:
                w += 1
        elif y1 <= y and (x1 - x0) * (y - y0) - (x - x0) * (y1 - y0) < 0:
            w -= 1
    return w


def _contours_to_geometry(contours):
    """Aplica la regla nonzero a un conjunto de contornos."""
    if not contours:
        return Polygon()
    lines = [LineString(list(c) + [c[0]]) for c in contours]
    noded = unary_union(lines)
    faces = []
    for face in polygonize(noded):
        if face.area < 1e-9:
            continue
        p = face.representative_point()
        if sum(_winding((p.x, p.y), c) for c in contours) != 0:
            faces.append(face)
    return unary_union(faces).buffer(0)


class Fuente:
    def __init__(self, path):
        self.path = path
        self.tt = TTFont(path)
        self.glyphset = self.tt.getGlyphSet()
        self.upem = self.tt["head"].unitsPerEm
        self.order = self.tt.getGlyphOrder()
        os2 = self.tt["OS/2"]
        self.x_height = getattr(os2, "sxHeight", 0) or int(self.upem * 0.5)
        self.cap_height = getattr(os2, "sCapHeight", 0) or int(self.upem * 0.7)
        with open(path, "rb") as f:
            blob = hb.Blob(f.read())
        self.hb_font = hb.Font(hb.Face(blob))

    @lru_cache(maxsize=None)
    def glifo(self, gid):
        name = self.order[gid]
        pen = _FlattenPen(self.glyphset)
        self.glyphset[name].draw(pen)
        return _contours_to_geometry(pen.contours)

    def texto(self, s):
        """Devuelve la geometría del texto en unidades de la fuente
        (línea base en y=0, comienza en x=0)."""
        buf = hb.Buffer()
        buf.add_str(s)
        buf.guess_segment_properties()
        hb.shape(self.hb_font, buf, {"kern": True, "liga": True, "calt": True})
        x = y = 0
        partes = []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            g = self.glifo(info.codepoint)
            if not g.is_empty:
                partes.append(affinity.translate(g, x + pos.x_offset, y + pos.y_offset))
            x += pos.x_advance
            y += pos.y_advance
        return unary_union(partes).buffer(0)
