"""Informes ya escritos por tareas programadas de Claude, que el pódcast solo pone con las voces al final, en lugar
del momento Distinto Básico:
- «Cómo van tus clases» (tarea «Informe de clases del sábado»): los SÁBADOS (pedido el 23-nov-2026 para los lunes;
  pasado al sábado el 3-dic-2026, cuando ya ha terminado la semana de clase).
- «Cómo va tu entreno» (tarea «Informe de entreno del lunes», 3-dic-2026): los LUNES; ese día, además, sin temas de interés.

Formato de los ficheros (Dropbox, carpeta del pódcast, «/Informe de clases/AAAA-MM-DD.md» o «/Informe de entreno/…»):
    ## Para el pódcast
    Lucía: …
    Martín: …
    ## Detalle            (o cualquier otro apartado: no se lee en voz alta)
"""
import re

from . import config, dropbox, util

RE_TURNO = re.compile(r"^\s*(?:[-*]\s*)?\**\s*([^\W\d_]+)\s*\**\s*:\s*\**\s*(.+?)\s*$")


# día de la semana (lunes = 0) → (ruta en Dropbox, bloque del guion, nombre para los avisos)
INFORMES = {
    # 5 (sábados, «Cómo van tus clases»): QUITADO el 4-dic-2026 por protección de datos (lo pidió Iago):
    # el pódcast ya no lee ningún informe de clases ni datos de alumnos. No volver a activarlo sin que él lo pida.
    0: (config.DROPBOX_INFORME_ENTRENO, "entreno", "Informe de entreno"),
}


def ruta(hoy, dia=None):
    plantilla = INFORMES[hoy.weekday() if dia is None else dia][0]
    return plantilla.format(fecha=hoy.isoformat())


def turnos(texto, bloque="informe"):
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
            segs.append({"bloque": bloque, "noticia": 900, "voz": voz, "texto": frase})
    return segs


def leer(token, hoy):
    """→ (segmentos, bloque, avisos). Vacío si hoy no toca informe o no está el fichero."""
    if hoy.weekday() not in INFORMES or not token:
        return [], None, []
    _, bloque, nombre = INFORMES[hoy.weekday()]
    try:
        datos = dropbox.descargar(token, ruta(hoy))
    except Exception as e:
        return [], None, [f"{nombre}: no se pudo leer ({type(e).__name__})"]
    if not datos:
        return [], None, [f"{nombre}: no está {ruta(hoy)} (va el Distinto Básico)"]
    segs = turnos(datos.decode("utf-8-sig", "replace"), bloque)
    if not segs:
        return [], None, [f"{nombre}: el fichero no trae turnos de Lucía/Martín (va el Distinto Básico)"]
    return segs, bloque, []


def aviso_entradas(token, hoy):
    """Aviso de entradas (tarea de Claude «Avisos de entradas», 4-dic-2026): si hoy hay fichero, el texto de su
    apartado «## Para el pódcast» (una o dos frases, sin nombres de locutor), para decirlo en lo rápido. Si no, ""."""
    if not token:
        return ""
    datos = dropbox.descargar(token, config.DROPBOX_AVISO_ENTRADAS.format(fecha=hoy.isoformat()))
    if not datos:
        return ""
    dentro, frases = False, []
    for linea in datos.decode("utf-8-sig", "replace").splitlines():
        if linea.lstrip().startswith("#"):
            dentro = bool(re.search(r"p[óo]dcast", linea, re.I))
            continue
        if dentro and linea.strip():
            m = RE_TURNO.match(linea)
            frases.append((m.group(2) if m and m.group(1) in ("Lucía", "Lucia", "Martín", "Martin") else linea).strip())
    return " ".join(frases)[:900]
