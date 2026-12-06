"""Momento Distinto Básico: una propuesta de plan distinta cada día para Iago y Laura.

Gemini lee las agendas de A Coruña de hoy y de los próximos días (herramienta «url_context», que
sí entra en el plan gratuito; la búsqueda de Google no) y elige un plan siguiendo los criterios
que Iago tiene en su Distinto Básico. Los criterios viven SOLO en su Dropbox privado
(«Distinto Básico.txt» en la carpeta del pódcast), nunca en este repositorio público, y lo ya
propuesto se apunta en «Distinto Básico - propuestas.txt» para no repetir.
"""
import datetime as dt
import json
import os
import queue
import re
import threading
import time

import requests

from . import config, util

URL = "https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"
# lo más que se espera una respuesta: leer cinco agendas y pensar lleva de uno a cuatro minutos
# (el 21-oct-2026, con 150 s, dos peticiones seguidas se cortaron antes de responder)
ESPERA_PETICION = int(os.environ.get("PLAN_ESPERA_PETICION") or 240)
ESPERA_RELEVO = 100          # si en este tiempo no ha contestado, se pide también al siguiente modelo
RESPIRO = 10                 # tras un «saturado» (503) o «demasiadas peticiones» (429), antes de la siguiente
MINIMO = 45                  # con menos tiempo que esto por delante ya no se lanza otra petición
PROHIBIDO = re.compile(r"acuario|aquarium|zoo\b|zool[oó]gico|delf[ií]n|granja[- ]escuela|circo con animales|"
                       r"doma|rodeo|corrida|tauri", re.I)


MESES_URL = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
             "octubre", "noviembre", "diciembre"]


def leer_criterios(token):
    """Los criterios de Iago (Dropbox «Distinto Básico.txt») más, si existe, «Distinto Básico - añadidos.txt» y
    la gente y los temas de «Distinto Básico - divulgadores.txt». None si no está el principal."""
    from . import config, dropbox
    crit = dropbox.descargar(token, config.DROPBOX_PLANES_CRITERIOS)
    if not crit:
        return None
    texto = crit.decode("utf-8-sig", "replace")
    extra = dropbox.descargar(token, config.DROPBOX_PLANES_ANADIDOS)
    if extra:
        texto += "\n\n" + extra.decode("utf-8-sig", "replace")
    nombres, temas = divulgadores(token)
    if nombres or temas:
        texto += ("\n\nGENTE Y TEMAS QUE LES ENCANTAN (prioridad alta): si alguna de estas personas, u otra parecida "
                  "de divulgación, da una charla, un espectáculo o un directo cerca, propónlo aunque sea con semanas de "
                  "antelación (di cuándo sacar entradas). ZONA: el Distinto Básico es en A Coruña ciudad (planes con Laura). Fuera de "
                  "la ciudad (resto de la provincia, Santiago…) SOLO algo muy gordo (gente de esta lista o un concierto o "
                  "evento muy importante), como un «aviso». En Narón o Ferrol, de viernes a domingo, también algo "
                  "importante de esta lista o un evento importante, dicho de pasada como «aviso» (ese plan sería con sus "
                  "padres, que viven allí). "
                  "Gente: " + ("; ".join(" o ".join(n) for n in nombres) or "—") + ". "
                  "También les interesan mucho las charlas, documentales, actos y actividades de estos temas: "
                  + (", ".join(temas) or "ciencia") + ".")
    return texto


def divulgadores(token):
    """De Dropbox «Distinto Básico - divulgadores.txt»: ([[nombre, alias…], …], [temas]).
    Una persona por línea (alias separados por «|»); la línea «Temas: a, b, c» da los temas; # = comentario."""
    from . import config, dropbox
    # el conector de Dropbox de Claude no sobrescribe: lo nuevo va en «… divulgadores 2.txt», «… 3.txt»…
    textos = []
    for n in ["", " 2", " 3", " 4", " 5", " 6", " 7", " 8", " 9"]:
        try:
            datos = dropbox.descargar(token, config.DROPBOX_PLANES_DIVULGADORES.replace(".txt", n + ".txt"))
        except Exception:
            datos = None
        if not datos:
            if n:
                break
            continue
        textos.append(datos.decode("utf-8-sig", "replace"))
    nombres, temas = [], []
    for l in "\n".join(textos).splitlines():
        l = l.strip().lstrip("-• ").strip()
        if not l or l.startswith("#"):
            continue
        if l.lower().startswith("temas:"):
            temas += [t.strip() for t in l.split(":", 1)[1].split(",") if t.strip()]
        else:
            alias = [a.strip() for a in l.split("|") if len(a.strip()) >= 4]
            if alias:
                nombres.append(alias)
    return nombres, temas


SITIOS_GALICIA = re.compile(r"coru|galicia|galega|gallega|santiago|compostela|vigo|ferrol|lugo|ourense|pontevedra|"
                            r"oleiros|arteixo|culleredo|betanzos|carballo|narón|naron|palexco|coliseum")


def radar(nombres, hoy, espera=20):
    """Noticias de los últimos meses que nombran a esa gente junto a un sitio de Galicia (Google Noticias, sin cupo):
    [{'nombre', 'titulo', 'fecha', 'enlace'}], lo más reciente primero, como mucho 2 por persona y 10 en total."""
    import urllib.parse
    from .noticias import _rss
    hallado, cerrojo = [], threading.Lock()

    def uno(alias):
        q = "(" + " OR ".join(f'"{a}"' for a in alias) + ") (Coruña OR Galicia OR Santiago OR Vigo OR Ferrol " \
            "OR Lugo OR Ourense OR Pontevedra) when:120d"
        url = "https://news.google.com/rss/search?q=" + urllib.parse.quote(q) + "&hl=es&gl=ES&ceid=ES:es"
        try:
            items = _rss(url, timeout=espera)
        except Exception:
            return
        claves = [util.sin_tildes(a).lower() for a in alias]
        propios = []
        for it in items[:20]:
            t = util.sin_tildes(it["titulo"] + " " + it["descripcion"]).lower()
            sin_nombre = t
            for c in claves:
                sin_nombre = sin_nombre.replace(c, " ")
            if any(c in t for c in claves) and SITIOS_GALICIA.search(sin_nombre):
                propios.append({"nombre": alias[0], "titulo": it["titulo"][:200], "enlace": it["enlace"],
                                "fecha": it["fecha"].date().isoformat() if it.get("fecha") else ""})
        propios.sort(key=lambda h: h["fecha"], reverse=True)
        with cerrojo:
            hallado.extend(propios[:2])

    hilos = [threading.Thread(target=uno, args=(a,), daemon=True) for a in nombres]
    for h in hilos:
        h.start()
    fin = time.time() + espera + 5
    for h in hilos:
        h.join(max(0.1, fin - time.time()))
    with cerrojo:
        return sorted(hallado, key=lambda h: h["fecha"], reverse=True)[:10]


def fuentes_del_dia(hoy):
    """Agendas que se le dan a leer: la del Concello, la de Quincemil de varios días (rotando),
    los conciertos del mes, un agregador de planes y los monólogos de Coruña."""
    urls = ["https://www.coruna.gal/cultura/es/agenda/proximos-eventos",
            f"https://www.elespanol.com/quincemil/servicios/agenda/dia/{hoy.day}-{hoy.month}-{hoy.year}"]
    meses = {hoy.month: hoy.year}
    luego = hoy + dt.timedelta(days=9)
    meses[luego.month] = luego.year
    for mes, anio in meses.items():
        urls.append(f"https://www.laganzua.net/conciertos/coruna/{MESES_URL[mes - 1]}-{anio}")
    for mes, anio in meses.items():   # la agenda del mes, con charlas y conferencias (4-dic-2026)
        urls.append(f"https://www.elespanol.com/quincemil/servicios/agenda/mes/{mes}-{anio}")
    urls.append("https://planomato.com/es/a-coruna")
    urls.append("https://www.taquilla.com/espectaculos/humor-monologos/a-coruna")   # monólogos (14-nov-2026)
    return urls


def _texto_respuesta(j):
    partes = (((j.get("candidates") or [{}])[0].get("content") or {}).get("parts")) or []
    return "".join(p.get("text", "") for p in partes if not p.get("thought")).strip()


def _leidas(j):
    """Qué páginas pudo leer de verdad (metadatos de url_context): [(url, estado)]."""
    c = (j.get("candidates") or [{}])[0]
    meta = c.get("urlContextMetadata") or c.get("url_context_metadata") or {}
    salida = []
    for u in meta.get("urlMetadata") or meta.get("url_metadata") or []:
        salida.append((u.get("retrievedUrl") or u.get("retrieved_url") or "?",
                       (u.get("urlRetrievalStatus") or u.get("url_retrieval_status") or "?").replace("URL_RETRIEVAL_STATUS_", "")))
    return salida


def _json_de(texto):
    m = re.search(r"\{.*\}", texto or "", re.S)
    if not m:
        raise ValueError("la respuesta no trae JSON")
    return json.loads(m.group(0))


def _opciones(texto):
    """Las propuestas de la respuesta, en orden: {"opciones": [...]} o, si viene una sola, [esa]."""
    j = _json_de(texto)
    if isinstance(j, dict) and isinstance(j.get("opciones"), list):
        return [o for o in j["opciones"] if isinstance(o, dict)]
    return [j]


def _pregunta(hoy, criterios, historial, urls, pistas=None):
    fecha = util.fecha_larga(dt.datetime.combine(hoy, dt.time(8)))
    desde, hasta = hoy + dt.timedelta(days=2), hoy + dt.timedelta(days=9)
    ya = "\n".join(f"- {l}" for l in historial[-25:]) or "- (ninguno todavía)"
    agendas = "\n".join(urls)
    return f"""Hoy es {fecha} de {hoy.year}. Lee estas agendas de A Coruña y alrededores:
{agendas}

y elige SEIS cosas distintas que contarle hoy en su «Distinto Básico» (planes en pareja con Laura), ordenadas de la que más te convence a la que menos (se contarán las tres primeras que no se le hayan propuesto ya; por eso hacen falta seis), siguiendo estos criterios de Iago:

{criterios}

{_texto_pistas(pistas)}YA PROPUESTOS (no repitas ninguno: ni el mismo evento ni el mismo lugar de actividad en al menos una semana; si puedes, tampoco el mismo sitio de comida):
{ya}

QUÉ PUEDE SER CADA UNA («tipo»)
- "plan": algo que hacer en A Coruña ciudad hoy o en los próximos días (exposición, charla, concierto, espectáculo, actividad…). La primera, a ser posible, es un plan.
- "aviso": algo GRANDE con fecha ya confirmada que agotará entradas: en A Coruña ciudad; fuera de la ciudad, SOLO si es muy gordo (o, en Narón y Ferrol de viernes a domingo, algo importante de la gente que les encanta) (un divulgador o artista de los que le gustan, un concierto muy demandado), aunque sea dentro de meses; lo importante es cuándo salen las entradas.
- "novedad": un restaurante vegano nuevo o un plato vegano nuevo en una carta, SOLO si lo dice una de las páginas o una pista.
- No hace falta proponer dónde comer o cenar: eso ya lo tienen controlado.

CÓMO ELEGIR
- Varía de un día para otro: unos días algo con fecha entre el {util.fecha_larga(dt.datetime.combine(desde, dt.time(8)))} y el {util.fecha_larga(dt.datetime.combine(hasta, dt.time(8)))} para lo que convenga sacar entradas o reservar con unos días de antelación; otros, algo de esta misma semana o de hoy que se pueda hacer sin organizar casi nada.
- Usa SOLO lo que digan esas páginas para la fecha, la hora, el lugar, el precio y si hay que reservar. Si un dato no viene, pon null: no lo inventes. Antes algo sencillo y seguro que algo dudoso.

Responde SOLO con un objeto JSON, sin texto antes ni después: {{"opciones": [propuesta 1, propuesta 2, propuesta 3]}}, y cada propuesta con estas claves:
{{"tipo": "plan, aviso o novedad",
 "titulo": "nombre del plan, del evento o de la novedad",
 "que_es": "dos o tres frases: qué es, quién lo organiza y qué te encuentras",
 "por_que": "una frase: por qué les puede gustar a Iago y a Laura",
 "dia": "AAAA-MM-DD, o null si se puede hacer cualquier día de esta semana",
 "hora": "HH:MM, o null",
 "cuando": "cómo se diría en voz alta, p. ej. «el jueves dieciséis a las ocho y media de la tarde»",
 "lugar": "sitio y barrio o municipio",
 "precio": "precio para los dos, o «gratis»",
 "reserva": "si hay que reservar o sacar entradas: dónde y con cuánta antelación; si no, «no hace falta»",
 "visma": "true si puede ir la perra, false si no",
 "fuente": "URL donde se confirma"}}"""


def _texto_pistas(pistas):
    if not pistas:
        return ""
    lineas = "\n".join(f"- {h['fecha']} · {h['titulo']} · {h['enlace']}" for h in pistas)
    return ("PISTAS (noticias recientes que nombran a gente que les encanta junto a un sitio de Galicia, avisos de "
            "entradas ya confirmados por otra búsqueda y novedades veganas; pueden ser un evento con fecha o no serlo; "
            "ábrelas si te sirven y propón algo solo si es en A Coruña ciudad, o fuera si es muy gordo (en Narón y Ferrol de viernes a domingo, algo importante de la gente que les encanta), aún no ha pasado y lo confirmas):\n"
            + lineas + "\n\n")


def _de_divulgador(p, nombres):
    todo = util.sin_tildes(" ".join(str(p.get(k) or "") for k in ("titulo", "que_es", "por_que"))).lower()
    return any(util.sin_tildes(a).lower() in todo for alias in (nombres or []) for a in alias)


def _valido(p, hoy, historial, nombres=None):
    if not isinstance(p, dict) or not str(p.get("titulo") or "").strip() or not str(p.get("que_es") or "").strip():
        return "faltan el título o la descripción"
    todo = " ".join(str(v) for v in p.values() if isinstance(v, (str, int, float)))
    if PROHIBIDO.search(todo):
        return "tiene animales cautivos"
    if p.get("dia"):
        try:
            d = dt.date.fromisoformat(str(p["dia"])[:10])
        except ValueError:
            return f"fecha rara: {p['dia']}"
        margen = config.RADAR_DIAS if (_de_divulgador(p, nombres) or str(p.get("tipo")) == "aviso") else 14
        if not hoy <= d <= hoy + dt.timedelta(days=margen):
            return f"fecha fuera de plazo: {d}"
    if p.get("hora") and not re.match(r"^\d{1,2}:\d{2}$", str(p["hora"])):
        p["hora"] = None
    if _repetido(p, historial):
        return "repetido"
    return None


def _claves(texto):
    """Palabras con contenido de un texto (sin tildes ni palabras vacías)."""
    vacias = {"de", "del", "la", "el", "los", "las", "en", "y", "a", "con", "por", "para", "un", "una", "al",
              "coruna", "concierto", "festival", "sesion", "proyeccion", "edicion", "2026", "2027",
              "internacional", "internacionales", "exposicion", "teatro", "musica", "museo", "taller", "charla",
              "noche", "visita", "ruta", "mercado", "feria", "fiesta", "jornada", "jornadas", "ciclo", "cine",
              "presentacion", "espectaculo", "danza", "obra", "directo", "vivo", "gratis", "gratuita", "gratuito",
              "programa", "galicia", "gallego", "gallega", "cortos", "cortometrajes", "peliculas", "pelicula"}
    return {w for w in re.findall(r"[a-z0-9ñ]{3,}", util.sin_tildes(texto or "").lower()) if w not in vacias}


def _repetido(p, historial):
    """¿Es el mismo plan (o el mismo sitio de actividad) que alguno de los últimos días?"""
    import difflib
    titulo = util.sin_tildes(str(p.get("titulo") or "")).lower()
    lugar = _claves(p.get("lugar"))
    for k, linea in enumerate(reversed(historial[-21:])):
        partes = [x.strip() for x in linea.split(" · ")]
        if len(partes) < 2:
            continue
        viejo = util.sin_tildes(partes[1]).lower()
        if difflib.SequenceMatcher(None, titulo, viejo).ratio() >= 0.6:
            return True
        comunes = _claves(partes[1]) & _claves(titulo)
        if len(comunes) >= 2 or any(len(w) >= 8 for w in comunes):
            return True          # mismo evento con otro título (p. ej. el mismo festival)
        if k < 7 and len(partes) >= 4 and lugar and len(lugar & _claves(partes[3])) >= max(1, min(2, len(lugar))):
            return True          # mismo sitio de actividad en la última semana
    return False


def _en_lista(nombre, criterios):
    """¿Aparece ese sitio en la lista de los criterios? (sin tildes ni mayúsculas)"""
    n = util.sin_tildes(nombre or "").lower().strip()
    n = re.sub(r"^(restaurante|bar|cafeteria|taberna)\s+", "", n)
    return len(n) >= 4 and n[:20] in util.sin_tildes(criterios or "").lower()


class Descartadas(RuntimeError):
    """Todas las opciones de una respuesta se descartaron; `titulos` dice cuáles eran."""
    def __init__(self, texto, titulos):
        super().__init__(texto)
        self.titulos = titulos


def _vetadas(titulos):
    """Lo que se añade a la pregunta cuando un modelo ya ha propuesto planes repetidos."""
    if not titulos:
        return ""
    return ("\n\nOJO: estas propuestas ya salieron o se repiten con días anteriores; NO las propongas otra vez "
            "(ni el mismo evento con otro nombre): " + "; ".join(titulos[-9:]) + ".")


def _una(modelo, pregunta, hoy, criterios, historial, espera, nombres=None):
    """Una petición a un modelo: devuelve (plan, avisos) o lanza una excepción."""
    t0 = time.time()
    r = requests.post(URL.format(modelo=modelo), timeout=espera,
                      headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"},
                      json={"contents": [{"role": "user", "parts": [{"text": pregunta}]}],
                            "tools": [{"url_context": {}}],
                            "generationConfig": {"temperature": 0.8}})
    if r.status_code != 200:
        m = re.search(r'"message"\s*:\s*"([^"]{0,160})', r.text)
        raise RuntimeError(f"HTTP {r.status_code}: {m.group(1) if m else r.text[:160]}")
    j = r.json()
    plan, descartes, avisos, buenas = None, [], [], []
    for opcion in _opciones(_texto_respuesta(j))[:6]:   # pide seis: las repetidas se caen (6-dic-2026)
        motivo = _valido(opcion, hoy, historial, nombres)
        if not motivo and _claves(opcion.get("titulo", "")) not in [_claves(b.get("titulo", "")) for b in buenas]:
            buenas.append(opcion)
        elif motivo:
            descartes.append(motivo)
    if buenas:            # la primera es «el plan»; las otras (avisos, novedades, otro plan) van detrás (4-dic-2026)
        plan = buenas[0]
        plan["mas"] = buenas[1:3]
    if not plan:
        raise Descartadas(f"propuestas descartadas ({'; '.join(descartes) or 'ninguna'})",
                          [str(o.get("titulo") or "")[:80] for o in _opciones(_texto_respuesta(j))[:6] if o.get("titulo")])
    if descartes:
        avisos.append(f"Distinto Básico: antes de la elegida se descartaron {len(descartes)} ({'; '.join(descartes)})")
    comer = plan.get("comer") if isinstance(plan.get("comer"), dict) else None
    if comer and not _en_lista(comer.get("nombre", ""), criterios):
        avisos.append("Distinto Básico: el sitio de comer propuesto no estaba en la lista; se omite")
        plan["comer"] = None
    leidas = _leidas(j)
    plan["fuentes"] = [u for u, est in leidas if "SUCCESS" in est.upper()]
    if not plan["fuentes"]:
        # sin haber leído ninguna agenda, la fecha, la hora o el sitio pueden ser inventados
        # (el 21-oct-2026 gemini-3-flash-preview propuso sin abrir ninguna página)
        raise RuntimeError("no leyó ninguna agenda: la propuesta podría ser inventada")
    plan["modelo"] = modelo
    plan["lectura"] = ", ".join(f"{u.split('/')[2] if '//' in u else u}: {est.lower()}" for u, est in leidas)
    plan["segundos"] = round(time.time() - t0)
    util.log(f"Distinto Básico: {modelo} en {plan['segundos']}s · páginas: {plan['lectura']}")
    return plan, avisos


def proponer(hoy, criterios, historial, limite=None, nombres=None, pistas=None):
    """Devuelve (plan o None, avisos). El plan es un diccionario listo para el guionista.

    Cuando Gemini está saturado, una petición puede tardar cuatro minutos en contestar que no puede
    (el 20 y el 21-oct-2026). Por eso: si un modelo no ha contestado en ESPERA_RELEVO segundos, se
    lanza a la vez el siguiente de la lista y vale la primera propuesta buena que llegue; si uno
    falla, el siguiente sale enseguida. Hay dos vueltas a la lista y nada pasa de `limite`."""
    avisos = []
    if not criterios or not os.environ.get("GEMINI_API_KEY"):
        return None, ["Distinto Básico: faltan los criterios o la clave de Gemini"]
    pregunta = _pregunta(hoy, criterios, historial, fuentes_del_dia(hoy), pistas)
    limite = limite or (time.time() + 330)
    cola = queue.Queue()
    turno = list(config.MODELOS_PLANES) * 2          # la saturación suele ser pasajera: segunda vuelta
    en_marcha, proximo, vetadas = 0, 0.0, []

    def pedir(modelo, espera, extra):
        t0 = time.time()
        try:
            plan, av = _una(modelo, pregunta + extra, hoy, criterios, historial, espera, nombres)
            cola.put((modelo, plan, av, None, time.time() - t0))
        except Exception as e:
            cola.put((modelo, None, [], e, time.time() - t0))

    while True:
        ahora = time.time()
        queda = limite - ahora
        if turno and queda >= MINIMO and ahora >= proximo:
            modelo = turno.pop(0)
            threading.Thread(target=pedir, args=(modelo, max(5, min(ESPERA_PETICION, queda - 5)), _vetadas(vetadas)),
                             daemon=True).start()
            en_marcha += 1
            proximo = ahora + ESPERA_RELEVO
        if en_marcha == 0 and (not turno or queda < MINIMO):
            break
        if queda <= 0:
            break
        espera = min(5.0, queda)
        if turno:                                        # sin pasarse de la hora del relevo
            espera = min(espera, proximo - time.time())
        try:
            modelo, plan, av, error, seg = cola.get(timeout=max(0.2, espera))
        except queue.Empty:
            continue
        en_marcha -= 1
        if plan:
            return plan, avisos + av
        avisos.append(f"Distinto Básico · {modelo} ({seg:.0f} s): {str(error)[:200]}")
        util.log(avisos[-1])
        if isinstance(error, Descartadas):             # la próxima petición ya sabe qué no repetir
            vetadas += [t for t in error.titulos if t not in vetadas]
        espera = RESPIRO if ("HTTP 429" in str(error) or "HTTP 5" in str(error)) else 0
        proximo = min(proximo, time.time() + espera)     # tras un fallo, el siguiente casi enseguida
    avisos.append("Distinto Básico: se acabó el tiempo para buscar el plan" if time.time() >= limite - MINIMO
                  else "Distinto Básico: ningún modelo dio una propuesta válida")
    return None, avisos


def para_guardar(hoy, plan):
    """La propuesta tal cual, para poder recordarla otro día si ese día no sale ninguna."""
    return dict({k: v for k, v in plan.items() if k not in ("fuentes", "lectura", "recordatorio", "segundos")},
                propuesto=hoy.isoformat())


def recordatorio(hoy, guardadas):
    """Si hoy no sale plan nuevo: una propuesta de otro día que siga en pie (con fecha de hoy a dos
    semanas), la más próxima, y que no se haya recordado ya. Devuelve el plan o None."""
    candidatas = []
    for p in guardadas or []:
        try:
            dia = dt.date.fromisoformat(str(p.get("dia"))[:10])
            propuesto = dt.date.fromisoformat(str(p.get("propuesto"))[:10])
        except (TypeError, ValueError):
            continue
        if propuesto < hoy <= dia <= hoy + dt.timedelta(days=14) and not p.get("recordado"):
            candidatas.append((dia, p))
    if not candidatas:
        return None
    dia, p = min(candidatas, key=lambda x: x[0])
    plan = dict(p, recordatorio=True, modelo="recordatorio")
    cuando = "hoy" if dia == hoy else "mañana" if dia == hoy + dt.timedelta(days=1) else f"el {util.fecha_larga(dia)}"
    m = re.match(r"^(\d{1,2}):(\d{2})$", str(p.get("hora") or ""))
    plan["cuando"] = cuando + (f", a {util.hora_hablada(int(m.group(1)), int(m.group(2)))}" if m else "")
    return plan


def recordatorios(hoy, guardadas, n, excluir=()):
    """Hasta n propuestas de otros días que sigan en pie (las más próximas, sin recordar aún y que no estén ya
    en `excluir` por título), cada una marcada como recordatorio y con su «cuando» dicho respecto a hoy."""
    fuera = {frozenset(_claves(t)) for t in excluir}
    salida = []
    for _ in range(n):
        p = recordatorio(hoy, [g for g in (guardadas or [])
                               if frozenset(_claves(g.get("titulo", ""))) not in fuera and not g.get("recordado")])
        if not p:
            break
        salida.append(p)
        fuera.add(frozenset(_claves(p.get("titulo", ""))))
    return salida


def linea_historial(hoy, plan):
    comer = plan.get("comer") or {}
    return " · ".join(str(x) for x in (hoy.isoformat(), plan.get("titulo"), plan.get("cuando") or plan.get("dia") or "",
                                       plan.get("lugar") or "", f"comer: {comer['nombre']}" if comer.get("nombre") else "",
                                       plan.get("fuente") or "") if x)


def todas(plan):
    """El plan principal y lo que va detrás («mas»), cada uno sin la lista «mas»."""
    if not plan:
        return []
    return [{k: v for k, v in plan.items() if k != "mas"}] + [p for p in (plan.get("mas") or []) if isinstance(p, dict)]


def pistas_extra(token, hoy):
    """Más pistas para el Distinto Básico (sin cupo): los avisos de entradas de las dos últimas semanas
    (tarea «Avisos de entradas») y noticias de restaurantes o platos veganos nuevos en Coruña."""
    from . import config, dropbox
    from .noticias import _rss
    import urllib.parse
    out = []
    for n in range(14):
        d = hoy - dt.timedelta(days=n)
        try:
            datos = dropbox.descargar(token, config.DROPBOX_AVISO_ENTRADAS.format(fecha=d.isoformat()))
        except Exception:
            datos = None
        if not datos:
            continue
        t = datos.decode("utf-8-sig", "replace")
        detalle = t.split("## Detalle", 1)[-1].split("Avisados:", 1)[0]
        url = re.search(r"https?://\S+", detalle)
        out.append({"fecha": d.isoformat(), "titulo": "AVISO DE ENTRADAS: " + re.sub(r"\s+", " ", detalle).strip()[:700],
                    "enlace": url.group(0).rstrip(").,") if url else ""})
    try:
        q = "(vegano OR vegana OR veganos) (Coruña OR Santiago) (restaurante OR carta OR abre) when:30d"
        for it in _rss("https://news.google.com/rss/search?q=" + urllib.parse.quote(q) + "&hl=es&gl=ES&ceid=ES:es",
                       timeout=20)[:15]:
            t = util.sin_tildes(it["titulo"] + " " + it["descripcion"]).lower()
            if "vegan" in t and re.search(r"coru|santiago|compostela", t):
                out.append({"fecha": it["fecha"].date().isoformat() if it.get("fecha") else "",
                            "titulo": "NOVEDAD VEGANA: " + it["titulo"][:200], "enlace": it["enlace"]})
                if sum(1 for o in out if o["titulo"].startswith("NOVEDAD")) >= 4:
                    break
    except Exception:
        pass
    return out
