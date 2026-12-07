"""Vida RPG v1.2.1: tus stats de vida como un videojuego (Flet: PC y Android).

PC:       pip install "flet[all]"   y luego   flet run
Android:  flet build apk   (o usa el workflow de GitHub Actions incluido)

Licencia MIT: puedes usar, copiar, modificar y distribuir este software libremente,
conservando este aviso. Se entrega "tal cual", sin garantía de ningún tipo.
"""
# pylint: disable=unexpected-keyword-arg,too-many-function-args
import asyncio
import calendar
import datetime as dt
import json
import math
import os
import random
import re
import subprocess
import urllib.request
import urllib.error
import uuid
from pathlib import Path

import flet as ft # type: ignore
import flet.canvas as cv # type: ignore

VERSION = "1.2.1"
DB = Path(os.getenv("FLET_APP_STORAGE_DATA") or ".") / "datos_vida_rpg.json"
CALIDADES = ["Bien", "Más o menos", "Mal"]
PALETA = ["#ff6b6b", "#4ade80", "#60a5fa", "#c084fc", "#fbbf24", "#22d3ee", "#f472b6", "#a3e635"]
BASE = {"Ejercicio": "💪", "Alimentación": "🥗", "Socialización": "🗣️", "Estudio": "📚", "Lectura": "📖", "Mente": "🧘"}
FONDO, PANEL, TEXTO, ROJO = "#14122b", "#1f1b3d", "#f1ecff", "#ff6b6b"
DIAS = "LMXJVSD"  # X = miércoles
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]

# ---------- contenido inicial (todo se puede editar dentro de la app) ----------
FUERZA = [("Empuje", "Flexiones 4x12 · Fondos en silla 3x10 · Pike push-ups 3x8"),
          ("Piernas", "Sentadillas 4x15 · Zancadas 3x12 · Puente de glúteo 3x15"),
          ("Tirón", "Remo con mochila 4x12 · Superman 3x15 · Curl con mochila 3x12"),
          ("Core", "Plancha 3x40s · Bicho muerto 3x12 · Elevación de piernas 3x12")]
CARDIO = ["Intervalos: 8 x (30s fuerte / 90s suave)", "Zona 2: 30 min de trote o caminata rápida",
          "HIIT: burpees, jumping jacks y escaladores, 4 rondas", "Trote 20 min + 5 de enfriamiento",
          "Bici o caminata de 40 min", "Cuerda: 10 x 1 min", "Descanso activo: 20 min de movilidad"]
RECETAS = {"Huevos revueltos con frijol y tortilla": ["huevo", "frijol", "tortilla"],
           "Bowl de arroz, pollo y aguacate": ["arroz", "pollo", "aguacate"],
           "Avena con plátano": ["avena", "plátano"],
           "Tacos de pollo con jitomate": ["pollo", "tortilla", "jitomate"],
           "Omelette de jitomate y cebolla": ["huevo", "jitomate", "cebolla"],
           "Arroz con frijoles y huevo": ["arroz", "frijol", "huevo"],
           "Ensalada de atún": ["atún", "jitomate", "aguacate"],
           "Sopa de lentejas": ["lenteja", "zanahoria", "cebolla"]}
SOCIAL = {"Poco tiempo": ["Llamada de 5 min a alguien querido", "Pregunta a un compañero cómo le va en el semestre"],
          "Energía baja": ["Manda un audio a un amigo", "Reacciona y comenta 2 publicaciones de amigos"],
          "Quiero conocer gente": ["Inicia plática con alguien nuevo (clase, gimnasio)", "Propón un plan a alguien de tu grupo"],
          "Reconectar": ["Escribe a alguien con quien llevas meses sin hablar", "Agenda un café esta semana"]}
MENTE = ["Respiración 4-7-8: 4 ciclos", "10 min de meditación de atención plena",
         "Diario emocional: nombra 3 emociones de hoy y qué las disparó",
         "Escaneo corporal de 8 min", "Reencuadre: anota un pensamiento negativo y reformúlalo"]
PREMIOS = [("☕", "Un café o té que te guste", 1), ("🎵", "10 min de tu música favorita", 1),
           ("🍫", "Tu snack o dulce favorito", 2), ("📺", "Un capítulo de tu serie", 2),
           ("🎮", "30 min de videojuegos", 3), ("🍔", "Comer algo que te encante", 4),
           ("🛍️", "Comprarte algo pequeño", 5), ("🏖️", "Un día libre de culpa", 6)]


# ---------- datos ----------
def nid():
    return uuid.uuid4().hex[:8]


def hoy():
    return dt.date.today().isoformat()


def ahora():
    return dt.datetime.now().strftime("%H:%M")


def act(area, titulo, xp, rota="", contexto="", dias=DIAS, hora=""):
    return {"id": nid(), "area": area, "titulo": titulo, "xp": xp, "dias": dias, "hora": hora,
            "rota": rota, "contexto": contexto, "activa": True}


def nuevo():
    a = [act("Ejercicio", f"Fuerza ({n}): {t}", 40, "fuerza") for n, t in FUERZA]
    a += [act("Ejercicio", f"Cardio: {c}", 40, "cardio") for c in CARDIO]
    a += [act("Socialización", t, 25, "social", c) for c, ts in SOCIAL.items() for t in ts]
    a += [act("Mente", m, 25, "mente") for m in MENTE]
    a += [act("Estudio", "2 bloques de estudio profundo de 25 min, sin celular", 30),
          act("Lectura", "Lee 15 páginas y anota una idea clave", 20)]
    return {"version": VERSION,
            "stats": {n: {"icon": i, "color": PALETA[k]} for k, (n, i) in enumerate(BASE.items())},
            "actividades": a, "log": [], "ocultas": [], "contexto": "Poco tiempo",
            "despensa": "huevo, arroz, frijol, pollo, tortilla, jitomate, aguacate, plátano, avena, cebolla",
            "recetas": "\n".join(f"{n}: {', '.join(i)}" for n, i in RECETAS.items()),
            "premios": [{"id": nid(), "icono": i, "texto": t, "nivel": n, "area": "General"} for i, t, n in PREMIOS],
            "ajustes": {"seg": 25, "xp_comida": 20, "xp_libre": 20,
                        "mult": {"Bien": 1.0, "Más o menos": 0.5, "Mal": 0.2}},
            "ajustes_app": {"sonido": True, "sonido_volumen": 0.5,
                             "notificaciones": True, "notificar_antes_min": 5,
                             "fuente_diaria": ""},
            "nivel_global": {"xp": 0, "nivel": 1},
            "descripciones_diarias": {"fecha": "", "area": {}},
            "semilla_rotacion": {},
            "ia": {"proveedor": "NVIDIA NIM", "endpoint": "https://integrate.api.nvidia.com/v1/chat/completions",
                   "modelo": "nvidia/llama-3.1-nemotron-70b-instruct", "api_key": "",
                   "temperatura": 0.7, "historial": [], "pendientes": []},
            "planes": {}}


def migrar(d):
    """Convierte los datos de la v1.0.0 (o anteriores) al formato 1.2.0 sin perder XP ni historial."""
    n = nuevo()
    if d.get("stats"):
        n["stats"] = {k: {"icon": v.get("icon", "⭐"), "color": v.get("color", PALETA[0])} for k, v in d["stats"].items()}
    n["contexto"] = d.get("contexto", n["contexto"])
    n["despensa"] = d.get("despensa", n["despensa"])
    n["ajustes_app"].update(d.get("ajustes_app", {}))
    n["nivel_global"].update(d.get("nivel_global", {}))
    n["descripciones_diarias"] = d.get("descripciones_diarias", n["descripciones_diarias"])
    n["semilla_rotacion"] = d.get("semilla_rotacion", {})
    n["ia"] = d.get("ia", n["ia"])
    n["ia"] = {**nuevo()["ia"], **n["ia"]}
    n["planes"] = d.get("planes", {})
    n["log"] = [{"id": nid(), "fecha": e["fecha"], "hora": "", "area": e.get("stat", e.get("area", "")),
                 "texto": e["texto"], "calidad": e["calidad"], "xp": e["xp"], "mid": "", "tipo": "tarea"}
                for e in d.get("log", [])]
    for k in n["stats"]:
        if not any(a["area"] == k for a in n["actividades"]):
            n["actividades"].append(act(k, f"Dedica 20 min a {k}", 20))
    return n


def cargar():
    try:
        d = json.loads(DB.read_text("utf-8"))
        n = migrar(d) if d.get("version") != VERSION else d
        if d.get("version") == VERSION:
            n.setdefault("ajustes_app", nuevo()["ajustes_app"])
            n["ajustes_app"] = {**nuevo()["ajustes_app"], **n.get("ajustes_app", {})}
            n.setdefault("nivel_global", nuevo()["nivel_global"])
            n.setdefault("descripciones_diarias", nuevo()["descripciones_diarias"])
            n.setdefault("semilla_rotacion", {})
            n.setdefault("ia", nuevo()["ia"])
            n["ia"] = {**nuevo()["ia"], **n.get("ia", {})}
            n.setdefault("planes", {})
        return n
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, AttributeError):
        return nuevo()


D = cargar()
AUDIO_PLAYER = None


def guardar():
    try:
        DB.write_text(json.dumps(D, ensure_ascii=False), "utf-8")
    except OSError:
        pass  # sin permiso de escritura: la app sigue, pero no guarda


# ---------- niveles (el XP se calcula siempre desde el historial: deshacer es exacto) ----------
def seg():
    return max(1, D["ajustes"]["seg"])


def nivel(xp):
    """(nivel, xp dentro del nivel). El nivel N tiene 4*N segmentos."""
    n, c = 1, 4 * seg()
    while xp >= c * n:
        xp -= c * n
        n += 1
    return n, xp


def xp_area(a):
    return sum(e["xp"] for e in D["log"] if e["area"] == a)


def nivel_general():
    total = sum(e["xp"] for e in D["log"] if e["area"] in D["stats"])
    return nivel(total // max(1, len(D["stats"])))[0]


def nivel_de(area):
    if area == "General":
        return nivel_general()
    return nivel(xp_area(area))[0] if area in D["stats"] else 0


def premios_libres():
    return [p for p in D["premios"] if nivel_de(p["area"]) >= p["nivel"]]


def xp_total():
    return sum(e["xp"] for e in D["log"] if e["area"] in D["stats"])


def nivel_global():
    xp = xp_total()
    nivel_actual, xp_restante = 1, xp
    required = 100
    while xp_restante >= required:
        xp_restante -= required
        nivel_actual += 1
        required += 50
    D["nivel_global"] = {"xp": xp, "nivel": nivel_actual, "xp_nivel": xp_restante,
                          "xp_siguiente": required}
    return D["nivel_global"]


def generar_sonido(tipo="click"):
    ajustes = D.get("ajustes_app", {})
    if not ajustes.get("sonido", True):
        return
    archivo = {
        "registrar": "registrar.wav",
        "guardar": "guardar.wav",
        "reset": "reset.wav",
        "prueba": "prueba.wav",
    }.get(tipo, "click.wav")

    # En Android, los reproductores Linux (aplay/paplay) no existen.
    # Usar aquí el reproductor nativo inicializado por flet_audio.
    if AUDIO_PLAYER is not None:
        play_audio(archivo, float(ajustes.get("sonido_volumen", 0.5)))
        return

    ruta = str(Path("assets") / archivo)
    try:
        if os.name == "posix" and os.path.exists(ruta):
            for reproductor in ("aplay", "paplay"):
                if subprocess.run(["which", reproductor], capture_output=True,
                                  check=False).returncode == 0:
                    resultado = subprocess.run([reproductor, ruta], check=False,
                                               stdout=subprocess.DEVNULL,
                                               stderr=subprocess.DEVNULL, timeout=3)
                    if resultado.returncode == 0:
                        return
        print("\a", end="", flush=True)
    except (OSError, subprocess.SubprocessError):
        pass


def enviar_notificacion(titulo, mensaje):
    ajustes = D.get("ajustes_app", {})
    if not ajustes.get("notificaciones", True):
        return
    try:
        if os.name == "posix" and subprocess.run(["which", "notify-send"], capture_output=True,
                                                 check=False).returncode == 0:
            subprocess.run(["notify-send", titulo, mensaje], check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2)
    except (OSError, subprocess.SubprocessError):
        pass


def llamar_ia(mensaje):
    cfg = D.get("ia", {})
    api_key = cfg.get("api_key", "").strip()
    endpoint = cfg.get("endpoint", "").strip()
    if not api_key:
        return {"respuesta": "Falta la API key. Configúrala en Ajustes > Asistente IA.", "acciones": []}

    snapshot = {"stats": D["stats"], "actividades": D["actividades"],
                "contexto": D["contexto"], "despensa": D["despensa"],
                "log_reciente": D["log"][-30:], "nivel_global": nivel_global()}
    system = ('Responde solo con JSON válido: {"respuesta":"texto","acciones":[]} '
              'Acciones permitidas: agregar_mision, actualizar_contexto, agregar_area y plan_dia. '
              'Ejemplo agregar_mision: {"tipo":"agregar_mision","area":"Ejercicio",'
              '"titulo":"Camina 20 minutos","xp":20,"dias":"LMXJVSD","hora":"18:00"}.')
    payload = {"model": cfg.get("modelo", "nvidia/llama-3.1-nemotron-70b-instruct"),
               "temperature": float(cfg.get("temperatura", 0.7)),
               "messages": [{"role": "system", "content": system},
                            {"role": "user", "content": json.dumps({"estado": snapshot, "pedido": mensaje}, ensure_ascii=False)}]}
    try:
        req = urllib.request.Request(endpoint, data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json",
                     "Accept": "application/json", "User-Agent": "Vida-RPG/1.2"}, method="POST")
        with urllib.request.urlopen(req, timeout=30) as respuesta:
            contenido = json.loads(respuesta.read().decode("utf-8"))
        texto = contenido["choices"][0]["message"]["content"]
        inicio, fin = texto.find("{"), texto.rfind("}")
        if inicio >= 0 and fin > inicio:
            texto = texto[inicio:fin + 1]
        resultado = json.loads(texto)
        resultado.setdefault("respuesta", "Respuesta recibida")
        resultado.setdefault("acciones", [])
        return resultado
    except (OSError, urllib.error.URLError, json.JSONDecodeError, KeyError, TimeoutError) as error:
        return {"respuesta": f"No pude conectar con la IA: {error}", "acciones": []}


def validar_acciones(acciones):
    validas = []
    if not isinstance(acciones, list):
        return validas
    for accion in acciones:
        if not isinstance(accion, dict):
            continue
        tipo = accion.get("tipo")
        if tipo == "agregar_mision":
            area = accion.get("area", "")
            titulo = str(accion.get("titulo", "")).strip()[:300]
            xp = accion.get("xp", 20)
            dias = str(accion.get("dias", DIAS)).upper()
            hora = str(accion.get("hora", ""))
            if area in D["stats"] and titulo and isinstance(xp, (int, float)) and 0 <= xp <= 500 \
                    and dias and all(ch in DIAS for ch in dias) \
                    and (not hora or re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", hora)):
                validas.append({"tipo": tipo, "area": area, "titulo": titulo,
                                "xp": int(xp), "dias": dias, "hora": hora})
        elif tipo == "actualizar_contexto":
            contexto = str(accion.get("contexto", "")).strip()[:100]
            if contexto:
                validas.append({"tipo": tipo, "contexto": contexto})
        elif tipo == "agregar_area":
            nombre = str(accion.get("nombre", "")).strip()[:50]
            icono = str(accion.get("icono", "⭐")).strip()[:10]
            color = str(accion.get("color", "#60a5fa"))
            if nombre and nombre != "General" and nombre not in D["stats"] \
                    and re.fullmatch(r"#[0-9a-fA-F]{6}", color):
                validas.append({"tipo": tipo, "nombre": nombre, "icono": icono, "color": color})
        elif tipo == "plan_dia":
            fecha = str(accion.get("fecha", ""))
            tareas = accion.get("tareas", [])
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha) and isinstance(tareas, list):
                limpias = []
                for tarea in tareas[:30]:
                    if isinstance(tarea, dict):
                        hora = str(tarea.get("hora", ""))
                        titulo = str(tarea.get("titulo", "")).strip()[:300]
                        area = str(tarea.get("area", "")).strip()
                        if titulo and (not hora or re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", hora)):
                            limpias.append({"hora": hora, "titulo": titulo, "area": area})
                validas.append({"tipo": tipo, "fecha": fecha, "tareas": limpias})
    return validas


def descripcion_desde_fuente(_area):
    fuente = D.get("ajustes_app", {}).get("fuente_diaria", "")
    if not fuente:
        return ""
    try:
        solicitud = urllib.request.Request(fuente, headers={"User-Agent": "Vida-RPG/1.2"})
        with urllib.request.urlopen(solicitud, timeout=3) as respuesta:
            contenido = respuesta.read().decode("utf-8")[:12000]
        return contenido[:300]
    except (OSError, urllib.error.URLError, UnicodeDecodeError):
        return ""


# ---------- misiones del día ----------
def recetas():
    r = []
    for ln in D["recetas"].splitlines():
        if ":" in ln:
            n, i = ln.split(":", 1)
            ing = [x.strip().lower() for x in i.split(",") if x.strip()]
            if n.strip() and ing:
                r.append((n.strip(), ing))
    return r


def misiones(f):
    """Lista de (área, título, xp, id, hora) para la fecha f."""
    o, d = f.toordinal(), DIAS[f.weekday()]
    if f.isoformat() not in D.setdefault("semilla_rotacion", {}):
        D["semilla_rotacion"][f.isoformat()] = random.randrange(1, 1_000_000)
    iso = f.isoformat()
    ok = [a for a in D["actividades"] if a["activa"] and d in a["dias"].upper() and a["area"] in D["stats"]
          and a["contexto"] in ("", D["contexto"])]
    grupos, ms = {}, []
    for a in ok:
        if a["rota"]:
            grupos.setdefault((a["area"], a["rota"]), []).append(a)
        else:
            ms.append(a)
    ms += [g[o % len(g)] for g in grupos.values()]
    rng_fecha = random.Random(D["semilla_rotacion"][f.isoformat()])
    ms += [rng_fecha.choice(g) for g in grupos.values()]
    out = [(a["area"], a["titulo"], a["xp"], f"{iso}|{a['id']}", a["hora"]) for a in ms]
    if "Alimentación" in D["stats"]:
        rnd = random.Random(o)
        casa = {x.strip().lower() for x in D["despensa"].split(",") if x.strip()}
        pts = []
        for nombre, ing in recetas():
            faltan = [i for i in ing if not any(i in c or c in i for c in casa)]
            pts.append((len(faltan) / len(ing), rnd.random(), nombre, faltan))
        for momento, (_, _, plato, falta) in zip(("Desayuno", "Comida", "Cena"), sorted(pts)):
            extra = f" (te falta: {', '.join(falta)})" if falta else " (todo en casa ✅)"
            out.append(("Alimentación", f"{momento}: {plato}{extra}", D["ajustes"]["xp_comida"],
                        f"{iso}|comida:{momento}", ""))
    return out


# ---------- anillo segmentado ----------
def anillo(s, xp_value):
    n, xp = nivel(xp_value)
    k, sg = 4 * n, seg()
    span = 360 / k
    gap = min(5, span * 0.25)
    formas = []

    def trazo(a0, a1, color):
        formas.append(cv.Arc(
            x=10, y=10, width=130, height=130, use_center=False,
            start_angle=math.radians(a0 - 90), sweep_angle=math.radians(a1 - a0),
            paint=ft.Paint(color=color, stroke_width=12, style=ft.PaintingStyle.STROKE,
                           stroke_cap=ft.StrokeCap.ROUND)))

    for i in range(k):
        a0, a1 = i * span + gap / 2, (i + 1) * span - gap / 2
        trazo(a0, a1, ft.Colors.with_opacity(0.15, "white"))
        f = max(0, min(1, (xp - i * sg) / sg))
        if f > 0.02:
            trazo(a0, a0 + (a1 - a0) * f, s["color"])
    formas += [cv.Text(x=75, y=62, value=s["icon"], style=ft.TextStyle(size=28), alignment=ft.Alignment(0, 0)),
               cv.Text(x=75, y=96, value=f"{int(xp // sg)}/{k}", alignment=ft.Alignment(0, 0),
                       style=ft.TextStyle(size=15, weight=ft.FontWeight.BOLD, color=TEXTO))]
    return cv.Canvas(shapes=formas, width=150, height=150)


# ---------- pequeños atajos de interfaz ----------
def T(t, size=13, **k):
    return ft.Text(t, size=size, **k)


def B(t, fn, **k):
    def with_sound(_event):
        generar_sonido("click")
        if fn:
            fn(_event)
    return ft.Button(t, on_click=with_sound, **k)


def IB(icon, fn, **k):
    return ft.IconButton(icon=icon, on_click=fn, **k)


def tarjeta(*c, **k):
    return ft.Container(content=ft.Column(list(c), spacing=4), padding=10, border_radius=12, bgcolor=PANEL, **k)


NEG = ft.FontWeight.BOLD


def main(page: ft.Page):
    page.title = "Vida RPG"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = FONDO
    page.padding = 12
    root = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=10)
    t0 = dt.date.today()
    ST = {"vista": "hoy", "mes": (t0.year, t0.month), "dia": hoy()}

    def aviso(t):
        page.show_dialog(ft.SnackBar(ft.Text(t)))

    def cerrar(_event=None):
        page.pop_dialog()

    def confirmar(texto, fn):
        page.show_dialog(ft.AlertDialog(
            title=ft.Text("¿Seguro?"), content=ft.Text(texto),
            actions=[B("Sí", lambda _event: (cerrar(), fn())), ft.TextButton("Cancelar", on_click=cerrar)]))

    def form(titulo, campos, val, guardar_fn, validar):
        """Formulario genérico. campos: (clave, etiqueta, tipo) con tipo s=texto, i=entero, f=decimal, b=sí/no."""
        tf = {k: (ft.Switch(label=et, value=bool(val.get(k))) if t == "b"
                  else ft.TextField(label=et, value=str(val.get(k, "")))) for k, et, t in campos}
        err = ft.Text("", color=ROJO, size=12)

        def ok(_event):
            def parse_field(key, kind):
                field = tf[key]
                if kind == "b":
                    return isinstance(field, ft.Switch) and field.value
                if not isinstance(field, ft.TextField):
                    raise TypeError("Tipo de campo inesperado")
                if kind == "i":
                    return int(field.value)
                if kind == "f":
                    return float(field.value.replace(",", "."))
                return field.value.strip()

            try:
                o = {k: parse_field(k, kind) for k, _, kind in campos}
            except ValueError:
                err.value = "Revisa los campos numéricos"
                page.update()
                return
            msg = validar(o)
            if msg:
                err.value = msg
                page.update()
                return
            cerrar()
            guardar_fn(o)

        form_controls: list[ft.Control] = [*tf.values(), err]
        form_actions: list[ft.Control] = [B("Guardar", ok), ft.TextButton("Cancelar", on_click=cerrar)]
        page.show_dialog(ft.AlertDialog(
            title=ft.Text(titulo), content=ft.Column(form_controls, tight=True, scroll=ft.ScrollMode.AUTO),
            actions=form_actions))

    def refresh():
        nav = ft.Row([B(("▸ " if ST["vista"] == k else "") + n, lambda _event, k=k: ir(k))
                      for k, n in (("hoy", "Hoy"), ("cal", "Calendario"), ("premios", "Premios"),
                                   ("ed", "Editar"), ("chat", "Chat IA"), ("ajustes", "Ajustes"))],
                     wrap=True, spacing=6, run_spacing=6)
        global_data = nivel_global()
        header = ft.Row([
            ft.Image(src="logo.svg", width=52, height=52, fit=ft.BoxFit.CONTAIN),
            ft.Column([
                T("Vida RPG", 28, weight=NEG),
                T(f"Nivel global {global_data['nivel']} · {global_data['xp_nivel']}/{global_data['xp_siguiente']} XP", 11),
            ], spacing=0),
        ], vertical_alignment=ft.CrossAxisAlignment.CENTER)
        controls: list[ft.Control] = [header, nav, *VISTAS[ST["vista"]]()]
        root.controls = controls
        page.update()

    def ir(k):
        ST["vista"] = k
        refresh()

    async def comprobar_recordatorios():
        while True:
            if D["ajustes_app"].get("notificaciones", True):
                ahora_dt = dt.datetime.now()
                for actividad in misiones(dt.date.today()):
                    hora = actividad[4]
                    if hora:
                        try:
                            hh, mm = map(int, hora.split(":"))
                            objetivo = ahora_dt.replace(hour=hh, minute=mm, second=0, microsecond=0)
                            antes = dt.timedelta(minutes=D["ajustes_app"].get("notificar_antes_min", 5))
                            if objetivo - antes <= ahora_dt < objetivo:
                                enviar_notificacion("Vida RPG", actividad[1])
                        except ValueError:
                            pass
            await asyncio.sleep(60)

    # ----- registrar, premios y deshacer -----
    def anotar(area, texto, calidad, xp, mid="", tipo="tarea"):
        D["log"].append({"id": nid(), "fecha": hoy(), "hora": ahora(), "area": area, "texto": texto,
                         "calidad": calidad, "xp": xp, "mid": mid, "tipo": tipo})
        guardar()

    def tomar(p):
        anotar("", f"{p['icono']} {p['texto']}", "", 0, tipo="premio")
        refresh()
        aviso("¡Disfrútalo! 🎁")

    def registrar(area, texto, calidad, base, mid=""):
        generar_sonido("registrar")
        antes = nivel(xp_area(area))[0]
        xp = round(base * D["ajustes"]["mult"][calidad])
        anotar(area, texto, calidad, xp, mid)
        refresh()
        despues = nivel(xp_area(area))[0]
        msg = f"+{xp} XP en {area}" + (f" · 🎉 ¡Nivel {despues}!" if despues > antes else "")
        libres = premios_libres()
        if not libres:
            aviso(msg)
            return
        p = random.choice(libres)
        page.show_dialog(ft.AlertDialog(
            title=ft.Text(msg), content=ft.Text(f"🎁 Recompensa posible: {p['icono']} {p['texto']}"),
            actions=[B("La tomo", lambda _event: (cerrar(), tomar(p))), ft.TextButton("Luego", on_click=cerrar)]))

    def calificar(area, titulo, xp, mid=""):
        nota = ft.TextField(label="Cuéntalo en una línea (opcional)" if mid else "¿Qué hiciste?")

        def elegir(q):
            def h(_event):
                cerrar()
                n = nota.value.strip()
                texto = (titulo + (" — " + n if n else "")) if mid else (n or titulo)
                registrar(area, texto, q, xp, mid)
            return h

        page.show_dialog(ft.AlertDialog(
            title=ft.Text("¿Cómo te fue?"), content=ft.Column([T(f"{area}: {titulo}"), nota], tight=True),
            actions=[
                *[B(q, elegir(q)) for q in CALIDADES],
                ft.TextButton("Cancelar", on_click=cerrar),
            ]))

    def deshacer(_event):
        if D["log"]:
            u = D["log"].pop()
            guardar()
            refresh()
            aviso(f"Deshecho: {u['texto'][:40]} (−{u['xp']} XP)")

    def quitar(mid):
        D["ocultas"].append(mid)
        guardar()
        refresh()
        aviso("Misión quitada de hoy")

    def restaurar(_event):
        D["ocultas"] = [m for m in D["ocultas"] if not m.startswith(hoy())]
        guardar()
        refresh()

    def borrar_log(i):
        def go():
            D["log"] = [e for e in D["log"] if e["id"] != i]
            guardar()
            refresh()
        confirmar("Se elimina esta entrada y su XP.", go)

    # ----- vista: Hoy -----
    def v_hoy():
        iso = hoy()

        def descripcion(area):
            hoy_iso = hoy()
            cache = D["descripciones_diarias"]
            if cache.get("fecha") != hoy_iso:
                cache["fecha"] = hoy_iso
                cache["area"] = {}
            if area not in cache["area"]:
                cache["area"][area] = descripcion_desde_fuente(area)
                guardar()
            return cache["area"][area]

        todas = misiones(dt.date.today())
        ms = [m for m in todas if m[3] not in D["ocultas"]]
        hechas = sum(any(e["mid"] == m[3] for e in D["log"]) for m in ms)
        xp_hoy = sum(e["xp"] for e in D["log"] if e["fecha"] == iso)
        ruedas: list[ft.Control] = [ft.Container(
            padding=10, border_radius=16, bgcolor=PANEL,
            on_click=lambda _event, n=n: calificar(n, "Actividad libre", D["ajustes"]["xp_libre"]),
            content=ft.Column([anillo(s, xp_area(n)), T(n, 14, weight=NEG),
                               T(f"Nivel {nivel(xp_area(n))[0]} · {xp_area(n)} XP", 12)],
                              horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2))
            for n, s in D["stats"].items()]
        filas: list[ft.Control] = []
        for area, titulo, xp, mid, hora in ms:
            hecha = any(e["mid"] == mid for e in D["log"])
            descripcion_extra = descripcion(area)
            filas.append(tarjeta(
                T(f"{D['stats'][area]['icon']} {area}: {titulo}" + (f"  ⏰ {hora}" if hora else "")),
                *([T(descripcion_extra, 11)] if descripcion_extra else []),
                ft.Row([
                    T(f"{xp} XP", 12),
                    B("✔ Hecha" if hecha else "Hecho",
                      lambda _event, a=area, t=titulo, x=xp, m=mid: calificar(a, t, x, m),
                      disabled=hecha),
                    IB(ft.Icons.DELETE, lambda _event, m=mid: quitar(m), disabled=hecha),
                ]),
                opacity=0.45 if hecha else 1))
        nq = sum(1 for m in todas if m[3] in D["ocultas"])
        ctxs = sorted({a["contexto"] for a in D["actividades"] if a["contexto"]})

        def ciclar(_event):
            D["contexto"] = ctxs[(ctxs.index(D["contexto"]) + 1) % len(ctxs)] if D["contexto"] in ctxs else ctxs[0]
            guardar()
            refresh()

        def regenerar(_event):
            hoy_iso = hoy()
            D["ocultas"] = [m for m in D["ocultas"] if not m.startswith(hoy_iso)]
            D.setdefault("semilla_rotacion", {})[hoy_iso] = random.randrange(1, 1_000_000)
            guardar()
            refresh()
            aviso("Misiones regeneradas")

        return ([T(f"Hoy: +{xp_hoy} XP · Misiones {hechas}/{len(ms)}", 15),
                 ft.ProgressBar(value=hechas / len(ms) if ms else 0, color="#4ade80"),
                 B("↩ Deshacer última acción", deshacer, disabled=not D["log"]),
                 T("Toca una rueda para registrar una actividad libre.", 12),
                 ft.Row(ruedas, wrap=True, alignment=ft.MainAxisAlignment.CENTER, spacing=10, run_spacing=10),
                 T("Misiones de hoy", 20, weight=NEG)] + filas
                + ([B(f"Restaurar {nq} misión(es) quitada(s)", restaurar)] if nq else [])
                + [T("Despensa y contexto", 20, weight=NEG),
                   ft.TextField(label="Lo que tengo en casa (separado por comas)", value=D["despensa"],
                                on_change=lambda e: D.__setitem__("despensa", e.control.value))]
                + ([B(f"Contexto social: {D['contexto']} (cambiar)", ciclar)] if ctxs else [])
                + [B("Regenerar misiones", regenerar)])

    # ----- vista: Calendario -----
    def v_cal():
        y, m = ST["mes"]
        xp_d = {}
        for e in D["log"]:
            xp_d[e["fecha"]] = xp_d.get(e["fecha"], 0) + e["xp"]

        def mover(d):
            mm = m + d
            ST["mes"] = (y + (mm - 1) // 12, (mm - 1) % 12 + 1)
            refresh()

        def elegir(f):
            ST["dia"] = f
            refresh()

        filas: list[ft.Control] = [ft.Row([
            B("◀", lambda _event: mover(-1)),
            T(f"{MESES[m - 1].capitalize()} {y}", 16, weight=NEG),
            B("▶", lambda _event: mover(1)),
        ], alignment=ft.MainAxisAlignment.CENTER),
                 ft.Row([ft.Container(T(d, 12, text_align=ft.TextAlign.CENTER), width=42) for d in DIAS],
                        alignment=ft.MainAxisAlignment.CENTER, spacing=3)]
        for sem in calendar.monthcalendar(y, m):
            cs: list[ft.Control] = []
            for d in sem:
                if not d:
                    cs.append(ft.Container(width=42, height=50))
                    continue
                f = dt.date(y, m, d).isoformat()
                x = xp_d.get(f, 0)
                cs.append(ft.Container(
                    width=42, height=50, border_radius=8,
                    bgcolor="#3a3470" if f == ST["dia"] else "#2f5d46" if x else PANEL,
                    on_click=lambda _event, f=f: elegir(f),
                    content=ft.Column([T(str(d), 12), T(f"+{x}" if x else "", 10)], spacing=0,
                                      alignment=ft.MainAxisAlignment.CENTER,
                                      horizontal_alignment=ft.CrossAxisAlignment.CENTER)))
            filas.append(ft.Row(cs, alignment=ft.MainAxisAlignment.CENTER, spacing=3))
        dia = [e for e in D["log"] if e["fecha"] == ST["dia"]]
        filas.append(T(f"{ST['dia']} · +{sum(e['xp'] for e in dia)} XP", 16, weight=NEG))
        if not dia:
            filas.append(T("Sin actividad ese día.", 12))
        for e in dia:
            det = "🎁 Recompensa" if e["tipo"] == "premio" else f"{e['area']} · {e['calidad']} · +{e['xp']} XP"
            filas.append(tarjeta(T(f"{e['hora']} {e['texto']}".strip()),
                                 ft.Row([T(det, 12), IB(ft.Icons.DELETE, lambda _event, i=e["id"]: borrar_log(i))])))
        return filas

    # ----- vista: Premios -----
    def ed_premio(p=None):
        val = p or {"icono": "🎁", "texto": "", "nivel": 1, "area": "General"}

        def validar(o):
            if not o["texto"]:
                return "Pon un texto"
            if o["nivel"] < 1:
                return "El nivel mínimo es 1"
            if o["area"] != "General" and o["area"] not in D["stats"]:
                return "Área: General, " + ", ".join(D["stats"])
            return ""

        def gd(o):
            if p:
                p.update(o)
            else:
                D["premios"].append({"id": nid(), **o})
            guardar()
            refresh()

        form("Recompensa", [("icono", "Emoji", "s"), ("texto", "Recompensa", "s"), ("nivel", "Nivel requerido", "i"),
                            ("area", "Área (o General)", "s")], val, gd, validar)

    def del_premio(p):
        def go():
            D["premios"].remove(p)
            guardar()
            refresh()
        confirmar(f"Se borra «{p['texto']}».", go)

    def v_premios():
        c: list[ft.Control] = [T("Recompensas", 20, weight=NEG),
             T(f"Nivel general: {nivel_general()} (promedio de tus áreas). Tras cada tarea te ofrezco una recompensa "
               "desbloqueada.", 12)]
        for p in sorted(D["premios"], key=lambda x: x["nivel"]):
            ok = nivel_de(p["area"]) >= p["nivel"]
            c.append(tarjeta(
                T(f"{p['icono'] if ok else '🔒'} {p['texto']}"),
                T(f"Nivel {p['nivel']} en {p['area']}" +
                  ("" if ok else f" (vas en {nivel_de(p['area'])})", 11),
                ft.Row([
                    B("Tomar", lambda _event, p=p: tomar(p), disabled=not ok),
                    IB(ft.Icons.EDIT, lambda _event, p=p: ed_premio(p)),
                    IB(ft.Icons.DELETE, lambda _event, p=p: del_premio(p)),
                ])))
        return c + [B("+ Recompensa", lambda _event: ed_premio())]

    # ----- vista: Editar -----
    def ed_area(nombre=None):
        a = D["stats"].get(nombre) or {"icon": "⭐", "color": PALETA[len(D["stats"]) % len(PALETA)]}

        def validar(o):
            if not o["nombre"] or o["nombre"] == "General":
                return "Pon un nombre válido"
            if o["nombre"] != nombre and o["nombre"] in D["stats"]:
                return "Ya existe esa área"
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", o["color"]):
                return "Color en formato #RRGGBB"
            return ""

        def gd(o):
            if nombre:
                if o["nombre"] != nombre:
                    D["stats"] = {(o["nombre"] if k == nombre else k): v for k, v in D["stats"].items()}
                    for lst in (D["actividades"], D["log"], D["premios"]):
                        for x in lst:
                            if x["area"] == nombre:
                                x["area"] = o["nombre"]
                D["stats"][o["nombre"]].update(icon=o["icon"], color=o["color"])
            else:
                D["stats"][o["nombre"]] = {"icon": o["icon"], "color": o["color"]}
                D["actividades"].append(act(o["nombre"], f"Dedica 20 min a {o['nombre']}", 20))
            guardar()
            refresh()

        form("Área", [("nombre", "Nombre", "s"), ("icon", "Emoji", "s"), ("color", "Color (#RRGGBB)", "s")],
             {"nombre": nombre or "", "icon": a["icon"], "color": a["color"]}, gd, validar)

    def del_area(n):
        def go():
            D["stats"].pop(n, None)
            D["actividades"] = [a for a in D["actividades"] if a["area"] != n]
            for p in D["premios"]:
                if p["area"] == n:
                    p["area"] = "General"
            guardar()
            refresh()
        confirmar(f"Se borra «{n}» y sus actividades. Su historial queda en el calendario, pero su XP deja de contar.", go)

    def ed_act(a=None):
        val = a or act(next(iter(D["stats"]), ""), "", 20)

        def validar(o):
            if o["area"] not in D["stats"]:
                return "Área válida: " + ", ".join(D["stats"])
            if not o["titulo"]:
                return "Pon un título"
            if o["xp"] < 0:
                return "El XP no puede ser negativo"
            if not o["dias"] or any(ch not in DIAS for ch in o["dias"].upper()):
                return "Días: letras de LMXJVSD (X = miércoles)"
            if o["hora"] and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", o["hora"]):
                return "Hora en formato HH:MM (ej. 07:30)"
            return ""

        def gd(o):
            o["dias"] = o["dias"].upper()
            if a:
                a.update(o)
            else:
                D["actividades"].append({"id": nid(), **o})
            guardar()
            refresh()

        form("Actividad", [("area", "Área", "s"), ("titulo", "Título", "s"), ("xp", "XP base", "i"),
                           ("dias", "Días (LMXJVSD; X = miércoles)", "s"), ("hora", "Hora HH:MM (opcional)", "s"),
                           ("rota", "Grupo de rotación (opcional)", "s"), ("contexto", "Solo en este contexto (opcional)", "s"),
                           ("activa", "Activa", "b")], val, gd, validar)

    def del_act(a):
        def go():
            D["actividades"].remove(a)
            guardar()
            refresh()
        confirmar(f"Se borra «{a['titulo']}» para siempre. Para solo pausarla, desactívala al editarla.", go)

    def v_ed():
        c: list[ft.Control] = [T("Áreas", 20, weight=NEG)]
        for n, s in D["stats"].items():
            c.append(tarjeta(ft.Row([T(f"{s['icon']} {n} · nivel {nivel(xp_area(n))[0]}", expand=True),
                                     IB(ft.Icons.EDIT, lambda _event, n=n: ed_area(n)),
                                     IB(ft.Icons.DELETE, lambda _event, n=n: del_area(n))])))
        c += [B("+ Área", lambda _event: ed_area()), T("Actividades: todas las misiones y su XP", 20, weight=NEG)]
        for a in D["actividades"]:
            sub = [a["area"], f"{a['xp']} XP", a["dias"]] + ([f"⏰ {a['hora']}"] if a["hora"] else []) \
                + ([f"grupo {a['rota']}"] if a["rota"] else []) + ([a["contexto"]] if a["contexto"] else []) \
                + ([] if a["activa"] else ["(pausada)"])
            c.append(tarjeta(T(a["titulo"]), T(" · ".join(sub), 11),
                             ft.Row([IB(ft.Icons.EDIT, lambda _event, a=a: ed_act(a)),
                                     IB(ft.Icons.DELETE, lambda _event, a=a: del_act(a))])))
        c.append(B("+ Actividad", lambda _event: ed_act()))
        rt = ft.TextField(label="Recetas (una por línea: Nombre: ingrediente, ingrediente)", value=D["recetas"],
                          multiline=True, min_lines=4)

        def g_rec(_event):
            D["recetas"] = rt.value
            guardar()
            refresh()
            aviso("Recetas guardadas")

        aj = D["ajustes"]
        campos = [("seg", "XP por segmento de rueda", aj["seg"]), ("xp_comida", "XP por comida", aj["xp_comida"]),
                  ("xp_libre", "XP de actividad libre", aj["xp_libre"])] \
            + [(q, f"Multiplicador de XP «{q}»", aj["mult"][q]) for q in CALIDADES]
        tf = {k: ft.TextField(label=et, value=str(v)) for k, et, v in campos}

        def g_aj(_event):
            try:
                n = {k: float(v.value.replace(",", ".")) for k, v in tf.items()}
            except ValueError:
                aviso("Revisa los números")
                return
            if n["seg"] < 1 or any(x < 0 for x in n.values()):
                aviso("El XP por segmento debe ser ≥ 1 y no puede haber negativos")
                return
            aj.update(seg=int(n["seg"]), xp_comida=int(n["xp_comida"]), xp_libre=int(n["xp_libre"]))
            aj["mult"] = {q: n[q] for q in CALIDADES}
            guardar()
            refresh()
            aviso("Ajustes guardados")

        return c + [T("Recetas", 20, weight=NEG), rt, B("Guardar recetas", g_rec),
                    T("Ajustes de XP", 20, weight=NEG), *tf.values(), B("Guardar ajustes", g_aj)]

    def v_chat():
        cfg = D["ia"]
        entrada = ft.TextField(label="Pregunta o pide un plan", multiline=True,
                               min_lines=2, max_lines=5,
                               hint_text="Ej.: Hazme una rutina para esta semana")

        def enviar(_event):
            mensaje = entrada.value.strip()
            if not mensaje:
                return
            cfg["historial"].append({"rol": "usuario", "texto": mensaje})
            resultado = llamar_ia(mensaje)
            cfg["historial"].append({"rol": "asistente", "texto": resultado["respuesta"]})
            cfg["pendientes"] = validar_acciones(resultado.get("acciones", []))
            entrada.value = ""
            generar_sonido("registrar")
            guardar()
            refresh()

        c: list[ft.Control] = [T("Asistente IA", 20, weight=NEG), entrada,
                               B("Enviar", enviar),
                               T("Configuración: Ajustes → Asistente IA", 11)]
        for mensaje in cfg.get("historial", [])[-30:]:
            etiqueta = "Tú" if mensaje["rol"] == "usuario" else "Asistente"
            c.append(tarjeta(T(f"{etiqueta}: {mensaje['texto']}" , 13)))
        pendientes = validar_acciones(cfg.get("pendientes", []))
        if pendientes:
            c.append(T("Cambios propuestos", 16, weight=NEG))
            for accion in pendientes:
                c.append(tarjeta(T(json.dumps(accion, ensure_ascii=False), 12)))
            c.append(B("Aplicar cambios", aplicar_acciones))
            c.append(B("Descartar cambios", lambda _event: (cfg.__setitem__("pendientes", []), guardar(), refresh())))
        return c

    def aplicar_acciones(_event):
        pendientes = validar_acciones(D["ia"].get("pendientes", []))
        for accion in pendientes:
            tipo = accion["tipo"]
            if tipo == "agregar_mision":
                D["actividades"].append(act(accion["area"], accion["titulo"], accion["xp"],
                                            dias=accion["dias"], hora=accion["hora"]))
            elif tipo == "actualizar_contexto":
                D["contexto"] = accion["contexto"]
            elif tipo == "agregar_area":
                D["stats"][accion["nombre"]] = {"icon": accion["icono"], "color": accion["color"]}
            elif tipo == "plan_dia":
                D.setdefault("planes", {})[accion["fecha"]] = accion["tareas"]
        D["ia"]["pendientes"] = []
        guardar()
        refresh()
        aviso("Cambios del asistente aplicados")

    def v_ajustes():
        app = D["ajustes_app"]
        sw_sonido = ft.Switch(label="Sonidos activados", value=bool(app["sonido"]))
        sw_notificaciones = ft.Switch(label="Notificaciones activadas", value=bool(app["notificaciones"]))
        volumen = ft.Slider(min=0, max=1, divisions=10, value=float(app["sonido_volumen"]),
                            label="Volumen {value}")
        antes = ft.TextField(label="Avisar minutos antes", value=str(app["notificar_antes_min"]))
        fuente = ft.TextField(label="URL de fuente diaria (texto plano o JSON)",
                              value=app["fuente_diaria"])
        ia = D["ia"]
        ia_endpoint = ft.TextField(label="Endpoint IA compatible con OpenAI",
                                   value=ia["endpoint"])
        ia_modelo = ft.TextField(label="Modelo", value=ia["modelo"])
        ia_key = ft.TextField(label="API key", value=ia["api_key"], password=True,
                              can_reveal_password=True)
        ia_temp = ft.Slider(min=0, max=1.5, divisions=15,
                            value=float(ia["temperatura"]), label="Temperatura {value}")

        def guardar_app(_event):
            try:
                lead = int(antes.value)
                if lead < 0:
                    raise ValueError
            except ValueError:
                aviso("Los minutos antes deben ser un entero positivo")
                return
            app.update({"sonido": sw_sonido.value,
                        "sonido_volumen": float(volumen.value if volumen.value is not None else app["sonido_volumen"]),
                        "notificaciones": sw_notificaciones.value,
                        "notificar_antes_min": lead,
                        "fuente_diaria": fuente.value.strip()})
            ia.update({"endpoint": ia_endpoint.value.strip(), "modelo": ia_modelo.value.strip(),
                       "api_key": ia_key.value.strip(),
                       "temperatura": float(ia_temp.value if ia_temp.value is not None else ia["temperatura"])} )
            guardar()
            generar_sonido("guardar")
            refresh()
            aviso("Ajustes guardados")

        def resetear(_event):
            def ejecutar():
                D["log"] = []
                D["ocultas"] = []
                D["nivel_global"] = {"xp": 0, "nivel": 1, "xp_nivel": 0, "xp_siguiente": 100}
                guardar()
                generar_sonido("reset")
                refresh()
                aviso("Todas las actividades volvieron a nivel cero")
            confirmar("Esto elimina todo el historial y devuelve XP, niveles y misiones completadas a cero.", ejecutar)

        def probar_sonido(_event):
            generar_sonido("prueba")

        def probar_notificacion(_event):
            enviar_notificacion("Vida RPG", "La prueba de notificación funciona")
            aviso("Notificación enviada")

        return [T("Ajustes", 20, weight=NEG),
                sw_sonido, volumen, B("Probar sonido", probar_sonido),
                sw_notificaciones, antes, B("Probar notificación", probar_notificacion),
                T("Fuente diaria", 16, weight=NEG), fuente,
                T("IA (beta)", 16, weight=NEG), ia_endpoint, ia_modelo, ia_key, ia_temp,
                B("Guardar ajustes", guardar_app),
                T("Datos", 16, weight=NEG),
                B("Reiniciar todo a cero", resetear),
                T("Acerca de", 16, weight=NEG),
                T("Vida RPG v1.2.1 · Tu progreso local, sin cuentas ni servidores externos.", 12),
                T("Sonidos y notificaciones usan recursos del sistema cuando están disponibles.", 11)]

    VISTAS = {"hoy": v_hoy, "cal": v_cal, "premios": v_premios,
              "ed": v_ed, "chat": v_chat, "ajustes": v_ajustes}
    page.add(ft.SafeArea(content=root, expand=True))
    refresh()
    page.run_task(comprobar_recordatorios)

    if page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.ANDROID_TV):
        import importlib
        try:
            fa = importlib.import_module("flet_audio")
            global AUDIO_PLAYER
            AUDIO_PLAYER = fa.Audio(src="assets/click.wav", autoplay=False,
                                    volume=float(D["ajustes_app"]["sonido_volumen"]))
            page.overlay.append(AUDIO_PLAYER)
        except ImportError:
            pass


def play_audio(archivo, volumen=1.0):
    global AUDIO_PLAYER
    if AUDIO_PLAYER is not None:
        try:
            AUDIO_PLAYER.src = f"assets/{archivo}"
            AUDIO_PLAYER.volume = volumen
            AUDIO_PLAYER.update()
            import asyncio
            asyncio.create_task(AUDIO_PLAYER.play())
            return
        except (AttributeError, RuntimeError):
            pass


ft.run(main, assets_dir="assets")
