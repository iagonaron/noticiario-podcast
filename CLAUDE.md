# Notas para Claude (este repositorio es público: aquí nada personal)

- El episodio diario lo arranca a las 7:16 de Madrid la tarea programada de Claude «Despertador
  del Noticiario Podcast» (Run workflow con `forzar` = `no`); las citas de GitHub son solo respaldo.
- Cupo gratuito de Gemini: se renueva a medianoche de California (9:00 en Madrid). Cada modelo de
  voz admite 10 peticiones al día y un episodio gasta 4. Cualquier prueba con voces reales hecha
  después de las 9:00 sale del cupo del episodio de la mañana siguiente: el 14-oct-2026 una voz
  salió entera del modelo «lite» por las pruebas del día anterior.
  - Prueba siempre con `prueba` = `si` (ya evita los modelos principales de voz y de texto) y, si no
    hace falta oír la voz de Gemini, con `modelos_voz` = `piper:local`.
  - Como mucho una prueba al día con el modelo de voz principal, y solo si hace falta de verdad.
  - Los modos del flujo «Diagnóstico» que generan voz (voz, vozlarga, cortes) también gastan cupo.
  - El texto también tiene cupo: «Preparar música» → `describir` y las pruebas completas usan
    gemini-3.6-flash (reserva del guion). El 16-oct quedó agotado tras describir 20 pistas: mejor
    pocas pistas, o antes de las 9:00.
- Voces: Lucía = Kore, Martín = Algieba (la eligió Iago el 15-oct-2026 entre voces graves; antes Puck).
- Pronunciación (17-oct-2026): las voces leían «Xunta» como «Yunta». `pronuncia.para_voz` les escribe la
  x gallega como «sh» (Xunta → Shunta, Arteixo → Arteisho, Sanxenxo → Sanshensho; lista fija + reglas que
  no tocan taxi, México, xilófono…); el guion escrito no cambia y `alinear.norma` cuenta «sh» = «x».
  Prueba de oído: Diagnóstico `pronuncia` (1 petición por voz) → Dropbox /Pruebas/Pronunciación/.
- Cortes: cada lote de voz se guarda tal cual en Dropbox (/Pruebas/Crudo del episodio, o «Crudo de la
  prueba»), con sus textos y cortes. Si Iago oye un corte mal hecho, el flujo «Diagnóstico» con
  `pruebas` = `recortar` (y `crudo` = esa carpeta) vuelve a cortar esos lotes sin gastar cupo y deja el
  detalle en /Pruebas/Recorte - informe.txt; `cortes_viejos` = `si` compara con la regla anterior.
- Pausas de Martín (17-oct-2026): Algieba deja a veces silencios de 8 a 18 s entre frases (diagnóstico
  `pausas`, sin cupo). Antes eso hacía rechazar el lote por «turno demasiado largo» y pedirlo otra vez:
  el 17-oct su voz gastó 6 peticiones y el episodio 8 de 10. Ahora las comprobaciones de duración
  (`alinear.cortes` y `voces._razonable`) no cuentan los silencios hondos (≥40 dB bajo la voz), que el
  montaje quita igual (`alinear._hablado`). Los lotes rechazados también se guardan en el crudo
  («rechazado»: motivo), para estudiarlos con `recortar` o `pausas`.
- Etiqueta de pausa leída (30-oct-2026): la voz decía a veces «long pause», «pause» o «pausa larga». Ahora
  `alinear.cortes` busca esas palabras fuera de lo que dice cada turno y recorta el trozo antes (o después) de
  ellas; solo si queda alguna dentro de una frase se pide otra vez el lote (`etiqueta_sin_quitar`). El resumen
  del lote dice «N palabras de la etiqueta de pausa recortadas».
- Bordes de cada frase (16-oct-2026): lo que suena antes de la primera palabra o después de la
  última sin ser del guion (sílaba suelta, respiración, etiqueta a medio leer), corto y separado por
  un silencio, se quita (`alinear._limpiar`). El resumen de cada lote dice cuántos «bordes limpiados».
- Deriva de voz: `huella.py` compara el timbre de cada frase con el resto de la misma voz; si varias
  seguidas se alejan, `voces._corregir_derivas` las rehace (1 petición, máx. 2 tramos por voz). El
  diagnóstico `timbre` aplica la misma regla al crudo guardado. Umbrales aún sin calibrar con un caso
  real localizado (el 16-oct Iago oyó un cambio de voz de Lucía que la huella no destacó).
- Local (16-oct-2026, tras perderse un terremoto que se notó en media Galicia): además de las locales del
  noticiario (sobre todo de Coruña), `noticias.galicia()` agrupa lo que cuentan los medios de Galicia en
  24 h (Google Noticias «Galicia when:1d» + sección Galicia de La Voz) y lo ordena por cuántos medios lo
  cuentan. El guionista elige 3 locales por importancia; si algo de Galicia lo cuentan 6 medios o más,
  va siempre y la primera (cuarta noticia). Candidatas de cada día: /Pruebas/Noticias candidatas.json.
  Diagnósticos: `galicia`, `fuentes_galicia`, `estado` (qué guarda el noticiario por dentro).
- Tiempo (21-oct-2026): el cielo sale de MeteoGalicia y la probabilidad por horas de Open-Meteo, que a veces
  no coinciden; si MeteoGalicia pone chubascos o lluvia en alguna hora, `tiempo.texto_breve` dice como poco
  «puede caer algo» (salió «…con algún episodio de chubascos… No va a llover»). Diagnóstico `tiempo` (sin cupo).
- Distinto Básico (21-oct-2026, tras quedarse el 20-oct sin momento): con Gemini saturado, 3.8 y 3.6 tardan
  hasta 4 min en decir 503. `planes.proponer` pide tres opciones por petición y se queda la primera válida;
  si un modelo no contesta en 100 s lanza también el siguiente (relevo, dos vueltas, límite 525 s desde el
  arranque); la siguiente petición sabe qué opciones salieron repetidas; se descarta lo propuesto sin leer
  ninguna agenda (3-flash-preview lo hacía). Si no hay plan nuevo, se recuerda uno de otro día que siga en pie
  (`planes.recordatorio`, desde /Distinto Básico - propuestas.json). Diagnósticos: `planes`, `planes_tiempos`
  (`modelos_texto`), `historia` (Diagnóstico y guion de otro día, desde el historial de Dropbox; `fecha`).
- Monólogos (14-nov-2026, lo pidió Iago): el Distinto Básico también busca humor/monólogos en Coruña (agenda de
  taquilla.com además de planomato). Sus gustos van en Dropbox /Distinto Básico - añadidos.txt, que `planes.leer_criterios`
  suma a /Distinto Básico.txt (el conector de Dropbox no puede sobrescribir: lo nuevo, mejor en «añadidos»).
  Para añadir una línea sin tocar el fichero a mano: Diagnóstico `anadir_criterio` con `texto` (sin cupo; el texto sale en el registro público).
- Divulgadores (4-dic-2026, lo pidió Iago): Dropbox /Distinto Básico - divulgadores.txt, más « 2.txt», « 3.txt»… si existen (una persona por línea, alias con «|»;
  «Temas: …»; SOLO en Dropbox) se suma a los criterios (`planes.leer_criterios`) y `planes.radar` busca en Google Noticias
  (120 días, sin cupo) noticias que los nombren junto a un sitio de Galicia (sin contar su propio nombre: «Santiago» Bilinkis); van al guionista del plan como «PISTAS».
  Un plan de esa gente (o un «aviso») vale con hasta `config.RADAR_DIAS` (180) días de margen (el resto, 14). También lee la agenda
  del MES de Quincemil (charlas y conferencias). Diagnóstico `radar` (sin cupo) → /Pruebas/Radar divulgadores.txt.
- Distinto Básico en 2-3 cosas (4-dic-2026, lo pidió Iago): ya no se monta el plan con la cena. Gemini da tres opciones con
  «tipo» (plan en Coruña ciudad · aviso de algo grande con fecha confirmada que agota entradas, hasta `RADAR_DIAS` = 180 días · novedad vegana);
  las válidas van todas: `plan` + `plan["mas"]` (`planes.todas`), y `guion.escribir_distinto` las cuenta en ~190 palabras,
  cada una acabada en «Recuerda: <cuando>.» (para que no se le olvide la fecha). Pistas extra sin cupo
  (`planes.pistas_extra`): avisos de entradas de las dos últimas semanas y noticias de restaurantes/platos veganos.
  Cada cosa se apunta en el historial (no se repite) y en propuestas.json (se puede recordar otro día).
  Siempre 2-3 (6-dic-2026: salió 1 porque 2 de 3 eran repetidas): se piden SEIS opciones y van las 3 primeras válidas; si aun
  así quedan menos de 3, se completa con propuestas de otros días que siguen en pie (`planes.recordatorios`, «ya_propuesto»),
  dichas juntas en un turno corto («lo que ya te contamos sigue en pie: X el jueves y Y el sábado»); si no hay ninguna,
  se cierra con «no hay más novedades que no conozcas; hasta el próximo día» (lo pidió Iago el 6-dic-2026).
- Avisos de entradas (4-dic-2026, lo pidió Iago: «que me entere con meses de antelación»): la tarea de Claude «Avisos de
  entradas» (lunes y jueves 6:21) busca si viene a Galicia alguien de /Distinto Básico - divulgadores*.txt o de
  /Avisos de entradas/a quién vigilar*.txt (o un concierto grande que agote entradas) en redes (Instagram), recintos, ticketeras y prensa local, no en YouTube (zona: Coruña ciudad; fuera, solo algo muy gordo; en Narón/Ferrol de viernes a domingo, algo importante de su gente, «de refilón»: iría con sus padres); si hay algo nuevo y confirmado, avisa al móvil y deja /Avisos de entradas/AAAA-MM-DD.md,
  y el pódcast de ese día dice su «## Para el pódcast» en lo rápido, justo después del recordatorio (`informe.aviso_entradas`).
- Informes escritos por Claude (`informe.py`), al final y EN LUGAR del Distinto Básico (que ese día ni se busca); turnos
  «Lucía: …» / «Martín: …» del apartado «## Para el pódcast»; si el fichero no está, día normal con Distinto Básico:
  · «Cómo van tus clases» (sábados): DESACTIVADO el 4-dic-2026 por protección de datos (lo pidió Iago): ni la tarea
    «Informe de clases del sábado» (apagada) ni el código (`informe.INFORMES` sin el sábado) leen datos de alumnos para el
    pódcast. No reactivar sin que él lo pida.
  · LUNES «Cómo va tu entreno» (bloque `entreno`, ≈ 5 min, 3-dic-2026): /Informe de entreno/AAAA-MM-DD.md, de la tarea
    «Informe de entreno del lunes» (5:41; últimos 7 días, con estudios científicos sin repetir: lista en Dropbox
    /Informe de entreno/estudios usados.md + «Estudios citados» de cada informe). Ese lunes, además, SIN temas de
    interés (salvo alertas sanitarias), para que el episodio siga en 12-13 min.
  Oírlo suelto: Diagnóstico `informe` (`fecha` = un lunes; gasta ~2-4 peticiones de voz) → /Pruebas/<nombre> (prueba).mp3.
- Recordatorio diario (12-nov-2026, lo pidió Iago): justo después de «Hoy es…», la voz B dice una frase de Dropbox
  /Recordatorio diario.txt (una por línea, # = comentario; rota por días; `main.recordatorio_del_dia`). El texto vive
  SOLO en Dropbox (es personal); si el fichero no está o no tiene frases, no se dice nada.
- Emojis (21-oct-2026): `util.sin_emojis` deja un espacio en su sitio y lee las flechas como «a».
- Horas (21-oct-2026, lo pidió Iago): en los títulos de la agenda, «9.3013.30» → «9:30 a 13:30» y
  «Ferrer1430» → «Ferrer 14:30» (`agenda._horas`; así los escribe él en el calendario), y la voz dice toda
  hora «13:30» con números, tal cual: «trece treinta», «catorce en punto» (`pronuncia.para_voz`), para no
  dudar de qué hora es. Las horas de los eventos siguen «a las nueve de la noche». Ver los títulos tal cual
  y cómo se leen: diagnóstico `agenda_caracteres` (a Dropbox /Pruebas, privado). Qué calendarios lee (nombre de
  cada dirección del secreto CALENDARIOS_ICS y sus eventos de hoy): diagnóstico `calendarios` (9-nov-2026: los 4 de Iago).
- Depor en Riazor (28-oct-2026): esos eventos del calendario (los apunta la tarea de los lunes) solo se dicen
  el mismo día, no en «Y mañana…» (`agenda.SOLO_EL_DIA`); a Iago solo le importan ese día, para aparcar: ese día
  se añade «Ojo con el coche: mejor no moverlo entre X y Y» (de 1 h 30 antes a 2 h 30 después; `agenda._aviso_aparcar`,
  que solo mira `agenda.PARTIDO_RIAZOR`).
- Avisos de grabación (5-nov-2026): los eventos «Decidir solicitud de grabación: …» y «Grabación sin respuesta del
  profesor: …» (los pone otra tarea el lunes de la semana anterior) también van en `SOLO_EL_DIA`: se dicen ese lunes,
  no el domingo. El resto de la agenda sigue diciéndose la víspera.
- Música: el flujo «Preparar música» (modos listar, describir, muestras, fondo) prepara candidatas;
  `muestras` monta un trozo de programa real con cada una en Dropbox /Pruebas/Músicas para elegir/.
  Antes de `fondo`, guarda una copia de /musica/fondo.mp3 (se sobrescribe).
- Desde esta sesión GraphQL no funciona: usa `gh api` (REST). Los registros de las ejecuciones no se
  pueden descargar; lo útil está en las anotaciones del trabajo
  (`gh api repos/iagonaron/noticiario-podcast/check-runs/<job_id>/annotations`) y en
  «Diagnóstico.txt» de la carpeta del pódcast en Dropbox.
- Gimnasio (28-oct-2026): bloque opcional «Gimnasio» después de la agenda (`gimnasio.py`, plantilla fija, sin IA)
  (en el pódcast SOLO «a tu hora / antes / más tarde, a las X»; la frase con el motivo, la gente y la bici, y la
  tabla, van a Dropbox /Gimnasio hoy.md para el correo de las 7:42 «Ocupación GYM y repositorios»; los días con HIIT —el siguiente al último
  entreno de su app, leída de Supabase con las claves de /Gimnasio.txt— también si tendrá la bici de spinning) y una tabla por franjas al final del guion escrito. Todo lo personal (la web de reservas, las horas de Iago,
  qué actividades le molestan) vive SOLO en Dropbox /Gimnasio.txt; sin ese fichero no hay bloque. La web marca
  plazas libres (personas = aforo − libres; aforo = lo más alto de ESA franja —mismo día de la semana y hora— en esta
  semana y las dos siguientes; el 29-oct mezclar días dio «5 personas» donde no había nadie).
  Días con todo el entreno abajo (29-oct-2026): «abajo por día: D2 1:00; D5 1:00» en /Gimnasio.txt alarga la franja
  protegida ese día del ciclo (`gimnasio.minutos_abajo`; el día sale de `dia_que_toca`, igual que el HIIT).
  Abajo libre del todo (30-oct-2026): se busca la hora más cercana sin NADIE apuntado a lo de «molestan abajo»
  (un entrenamiento personal de 1 ya cuenta), solo dentro de «libre del todo entre» (/Gimnasio.txt; él: de 10 a 12).
  Si no la hay: «hoy no hay una hora libre del todo…, porque hay X» y, desde el 3-nov-2026 (lo pidió Iago), plan partido
  (`gimnasio._plan_partido`): empezar en el hueco más largo con abajo libre (≥ «abajo mínimo», 0:30), lo de abajo ahí, luego
  máquinas de arriba y, SOLO los días de HIIT, al final la bici (dice si estará libre; el 5-nov, día de jalón, Iago pidió no mencionarla). Solo sin ese hueco: «mira las franjas y decide tú».
  En el correo, la hora recomendada va en **negrita** (solo en PARA_CORREO; la app y el pódcast, sin asteriscos).
  Los días de HIIT, ese hueco ideal también exige la bici de spinning libre al final. Fuera de eso, el spinning
  no cuenta para abajo. Desde el 30-oct la franja principal dura 1 h todos los días (el entreno entero abajo libre).
  Bici también en jalón (23-nov-2026, lo pidió Iago): los días de espalda acaba con ~5-7 min de bici de spinning, así que
  «dias con bici» (por defecto 2, 5 = jalón A/B; empuje con HIIT = «dias con hiit» 1, 4) también exige la bici libre al final
  (`gimnasio.toca_bici`); el pódcast dice «tendrás bici de spinning al final» (en empuje, «para el HIIT»).
  Diagnóstico `gimnasio` (sin cupo) → Dropbox /Pruebas/Gimnasio (prueba).md.
