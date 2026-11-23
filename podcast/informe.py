"""Informe de clases de los lunes: un diálogo ya escrito por la tarea programada de Claude «Informe de clases
del lunes», que lee las notas en Supabase y lo deja en Dropbox. El pódcast solo lo pone con las voces, en lugar
del momento Distinto Básico (lo pidió Iago el 23-nov-2026).

Formato del fichero (Dropbox, carpeta del pódcast, «/Informe de clases/AAAA-MM-DD.md»):
    ## Para el pódcast
    Lucía: …
    Martín: …
    ## Detalle            (o cualquier otro apartado: no se lee en voz alta)
"""
import re

from . import config, dropbox, util

RE_TURNO = re.compile(r"^\s*(?:[-*]\s*)?\**\s*([^\W\d_]+)\s*\**\s*:\s*\**\s*(.+?)\s*$")


def ruta(hoy):
    return config.DROPBOX_INFORME_CLASES.format(fecha=hoy.isoformat())


def turnos(texto):
    """Los turnos del apartado «Para el pódcast» como segmentos del guion (voz A/B según el nombre)."""
    voz_de = {}
    for clave, v in config.LOCUTORES.items():
        voz_de[util.sin_tildes(v["nombre"]).lower()] = clave
    segs, dentro = [], False
    for linea in texto.splitlines():
        if linea.lstrip().startswith("#"):
            dentro = "podcast" in util.sin_tildes(linea).lower().replace("ó", "o")
            continue
        if not dentro:
            continue
        m = RE_TURNO.match(linea)
        if not m:
            continue
        voz = voz_de.get(util.sin_tildes(m.group(1)).lower())
        frase = m.group(2).strip().strip("*").strip()
        if voz and frase:
            segs.append({"bloque": "informe", "noticia": 900, "voz": voz, "texto": frase})
    return segs


def leer(token, hoy):
    """→ (segmentos, avisos). Vacío si hoy no es lunes o no hay informe."""
    if hoy.weekday() != 0 or not token:
        return [], []
    try:
        datos = dropbox.descargar(token, ruta(hoy))
    except Exception as e:
        return [], [f"Informe de clases: no se pudo leer ({type(e).__name__})"]
    if not datos:
        return [], [f"Informe de clases: no está {ruta(hoy)} (va el Distinto Básico)"]
    segs = turnos(datos.decode("utf-8-sig", "replace"))
    if not segs:
        return [], ["Informe de clases: el fichero no trae turnos de Lucía/Martín (va el Distinto Básico)"]
    return segs, []
