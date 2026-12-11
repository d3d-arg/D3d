"""Exporta un adorno como 3MF de un solo objeto con dos partes, cada una con
su filamento asignado (base -> filamento 1, texto -> filamento 2).

Bambu Studio y OrcaSlicer leen la asignación desde Metadata/model_settings.config:
cada <part> lleva la metadata "extruder". El archivo no incluye colores por
triángulo a propósito: si los tuviera, Bambu Studio descartaría la asignación
de filamentos y abriría el diálogo de mapeo de colores.
"""
import zipfile
from xml.sax.saxutils import quoteattr

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
 <Default Extension="config" ContentType="text/xml"/>
</Types>
"""

RELS = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>
"""


def _malla_xml(obj_id, nombre, mesh):
    v = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in mesh.vertices)
    t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in mesh.faces)
    return (f' <object id="{obj_id}" name={quoteattr(nombre)} type="model">\n'
            f'  <mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh>\n'
            f' </object>\n')


def exportar_3mf(ruta, nombre, partes, centro=(128.0, 128.0)):
    """partes: lista de (etiqueta, malla trimesh, número de filamento)."""
    objetos = []
    componentes = []
    config_partes = []
    for i, (etiqueta, malla, filamento) in enumerate(partes, start=1):
        nombre_parte = f"{nombre} - {etiqueta}"
        objetos.append(_malla_xml(i, nombre_parte, malla))
        componentes.append(f'   <component objectid="{i}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n')
        config_partes.append(
            f'    <part id="{i}" subtype="normal_part">\n'
            f'      <metadata key="name" value={quoteattr(nombre_parte)}/>\n'
            f'      <metadata key="extruder" value="{filamento}"/>\n'
            f'    </part>\n')
    padre = len(partes) + 1
    cx, cy = centro

    modelo = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="es-AR" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
        f' <metadata name="Title">{nombre}</metadata>\n'
        ' <resources>\n'
        + "".join(objetos)
        + f' <object id="{padre}" name={quoteattr(nombre)} type="model">\n'
        '  <components>\n' + "".join(componentes) + '  </components>\n'
        ' </object>\n'
        ' </resources>\n'
        ' <build>\n'
        f'  <item objectid="{padre}" transform="1 0 0 0 1 0 0 0 1 {cx} {cy} 0" printable="1"/>\n'
        ' </build>\n'
        '</model>\n')

    config = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        f'  <object id="{padre}">\n'
        f'    <metadata key="name" value={quoteattr(nombre)}/>\n'
        f'    <metadata key="extruder" value="{partes[0][2]}"/>\n'
        + "".join(config_partes)
        + '  </object>\n'
        '</config>\n')

    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", RELS)
        z.writestr("3D/3dmodel.model", modelo)
        z.writestr("Metadata/model_settings.config", config)
