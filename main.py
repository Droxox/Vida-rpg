"""Vida RPG v1.2.2: tus stats de vida como un videojuego (Flet: PC y Android).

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
import re
import subprocess
import urllib.request
import urllib.error
import uuid
from pathlib import Path

import flet as ft # type: ignore
import flet.canvas as cv # type: ignore

VERSION = "1.2.2"
DB = Path(os.getenv("FLET_APP_STORAGE_DATA") or ".") / "datos_vida_rpg.json"
CALIDADES = ["Bien", "Más o menos", "Mal"]
PALETA = ["#ff6b6b", "#4ade80", "#60a5fa", "#c084fc", "#fbbf24", "#22d3ee", "#f472b6", "#a3e635"]
BASE = {"Ejercicio": "💪", "Alimentación": "🥗", "Socialización": "🗣️", "Estudio": "📚", "Lectura": "📖", "Mente": "🧘"}
PALETAS_TEMA = {
    "light": {"fondo": "#f3f6f2", "panel": "#ffffff", "texto": "#17251d",
              "secundario": "#66756b", "rojo": "#b42318", "borde": "#e2e9e3",
              "nav_activo": "#e3eee7", "nav_texto": "#216b4d",
              "dia_seleccionado": "#dceae0", "dia_con_xp": "#c6e2d0",
              "semilla": "#28795b"},
    "dark": {"fondo": "#111814", "panel": "#1c2720", "texto": "#edf4ef",
             "secundario": "#a9b7ad", "rojo": "#ff9a90", "borde": "#35443a",
             "nav_activo": "#315b43", "nav_texto": "#e8f4eb",
             "dia_seleccionado": "#315b43", "dia_con_xp": "#264b37",
             "semilla": "#8ccd9f"},
}
FONDO, PANEL, TEXTO, ROJO = (PALETAS_TEMA["light"][k] for k in ("fondo", "panel", "texto", "rojo"))
SECUNDARIO, BORDE = PALETAS_TEMA["light"]["secundario"], PALETAS_TEMA["light"]["borde"]
NAV_ACTIVO, NAV_TEXTO = PALETAS_TEMA["light"]["nav_activo"], PALETAS_TEMA["light"]["nav_texto"]
DIA_SELECCIONADO, DIA_CON_XP = PALETAS_TEMA["light"]["dia_seleccionado"], PALETAS_TEMA["light"]["dia_con_xp"]
DIAS = "LMXJVSD"  # X = miércoles
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]

# ---------- datos ----------
def nid():
    return uuid.uuid4().hex[:8]


def hoy():
    return dt.date.today().isoformat()


def ahora():
    return dt.datetime.now().strftime("%H:%M")


def nuevo():
    return {"version": VERSION, "configurado": False,
            "stats": {n: {"icon": i, "color": PALETA[k]} for k, (n, i) in enumerate(BASE.items())},
            "log": [], "ocultas": [], "perfil": {
                "contexto": "", "nutricion": "", "metas": "", "modo": "manual",
                "tareas_manuales": "Ejercicio: Camina 20 minutos\nAlimentación: Prepara una comida equilibrada\n"
                                   "Mente: Dedica 10 minutos a descansar"},
            "ajustes": {"seg": 25, "xp_comida": 20, "xp_libre": 20,
                        "mult": {"Bien": 1.0, "Más o menos": 0.5, "Mal": 0.2}},
            "ajustes_app": {"sonido": True, "sonido_volumen": 0.5,
                             "notificaciones": True, "notificar_antes_min": 5, "tema": "light"},
            "nivel_global": {"xp": 0, "nivel": 1},
            "ia": {"proveedor": "NVIDIA NIM", "endpoint": "https://integrate.api.nvidia.com/v1/chat/completions",
                   "modelo": "nvidia/llama-3.1-nemotron-70b-instruct", "api_key": "",
                   "temperatura": 0.7, "historial": [], "pendientes": []},
            "planes": {}}


def migrar(d):
    """Convierte los datos anteriores al formato 1.2.2 sin perder XP ni historial."""
    n = nuevo()
    if d.get("stats"):
        n["stats"] = {k: {"icon": v.get("icon", "⭐"), "color": v.get("color", PALETA[0])} for k, v in d["stats"].items()}
    n["perfil"].update(d.get("perfil", {}))
    if not d.get("perfil"):
        n["perfil"].update(contexto=d.get("contexto", ""), modo="manual")
    n["ajustes_app"].update(d.get("ajustes_app", {}))
    n["nivel_global"].update(d.get("nivel_global", {}))
    n["ia"] = d.get("ia", n["ia"])
    n["ia"] = {**nuevo()["ia"], **n["ia"]}
    n["planes"] = d.get("planes", {})
    n["configurado"] = bool(d.get("configurado", False))
    n["log"] = [{"id": nid(), "fecha": e["fecha"], "hora": "", "area": e.get("stat", e.get("area", "")),
                 "texto": e["texto"], "calidad": e["calidad"], "xp": e["xp"], "mid": "", "tipo": "tarea"}
                for e in d.get("log", [])]
    return n


def cargar():
    try:
        d = json.loads(DB.read_text("utf-8"))
        n = migrar(d) if d.get("version") != VERSION else d
        if d.get("version") == VERSION:
            n.setdefault("configurado", False)
            n.setdefault("perfil", nuevo()["perfil"])
            n["perfil"] = {**nuevo()["perfil"], **n.get("perfil", {})}
            n.setdefault("ajustes_app", nuevo()["ajustes_app"])
            n["ajustes_app"] = {**nuevo()["ajustes_app"], **n.get("ajustes_app", {})}
            n.setdefault("nivel_global", nuevo()["nivel_global"])
            n.setdefault("ia", nuevo()["ia"])
            n["ia"] = {**nuevo()["ia"], **n.get("ia", {})}
            n.setdefault("planes", {})
        for clave in ("actividades", "despensa", "recetas", "premios", "contexto",
                  "semilla_rotacion",
                      "descripciones_diarias"):
            n.pop(clave, None)
        n.get("ajustes_app", {}).pop("fuente_diaria", None)
        return n
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, AttributeError):
        return nuevo()


D = cargar()
AUDIO_PLAYERS = {}
NOTIFICATIONS = None
CURRENT_PAGE = None


def aplicar_tema(page):
    global FONDO, PANEL, TEXTO, ROJO, SECUNDARIO, BORDE, NAV_ACTIVO, NAV_TEXTO
    global DIA_SELECCIONADO, DIA_CON_XP
    modo = "dark" if D.get("ajustes_app", {}).get("tema") == "dark" else "light"
    colores = PALETAS_TEMA[modo]
    FONDO, PANEL, TEXTO, ROJO = (colores[k] for k in ("fondo", "panel", "texto", "rojo"))
    SECUNDARIO, BORDE = colores["secundario"], colores["borde"]
    NAV_ACTIVO, NAV_TEXTO = colores["nav_activo"], colores["nav_texto"]
    DIA_SELECCIONADO, DIA_CON_XP = colores["dia_seleccionado"], colores["dia_con_xp"]
    page.theme_mode = ft.ThemeMode.DARK if modo == "dark" else ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=PALETAS_TEMA["light"]["semilla"])
    page.dark_theme = ft.Theme(color_scheme_seed=PALETAS_TEMA["dark"]["semilla"])
    page.bgcolor = FONDO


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
    if AUDIO_PLAYERS:
        player = AUDIO_PLAYERS[archivo]
        player.volume = float(ajustes.get("sonido_volumen", 0.5))
        player.update()
        if CURRENT_PAGE is not None:
            CURRENT_PAGE.run_task(player.play)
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


async def enviar_notificacion(titulo, mensaje):
    ajustes = D.get("ajustes_app", {})
    if not ajustes.get("notificaciones", True):
        return
    if NOTIFICATIONS is not None:
        try:
            await NOTIFICATIONS.show(99999, title=titulo, body=mensaje)
        except Exception:
            pass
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

    snapshot = {"stats": D["stats"], "perfil": D.get("perfil", {}),
                "log_reciente": D["log"][-30:], "nivel_global": nivel_global()}
    system = ('Responde solo con JSON válido: {"respuesta":"texto","acciones":[]} '
              'Usa el perfil para generar tareas realistas. Acciones permitidas: agregar_mision, agregar_area y plan_dia. '
              'Ejemplo agregar_mision: {"tipo":"agregar_mision","area":"Ejercicio",'
              '"titulo":"Camina 20 minutos","xp":20,"dias":"LMXJVSD","hora":"18:00"}. '
              'plan_dia usa {"tipo":"plan_dia","fecha":"AAAA-MM-DD","tareas":'
              '[{"area":"Ejercicio","titulo":"Camina 20 minutos","xp":20,"hora":"18:00"}]}.')
    payload = {"model": cfg.get("modelo", "nvidia/llama-3.1-nemotron-70b-instruct"),
               "temperature": float(cfg.get("temperatura", 0.7)),
               "messages": [{"role": "system", "content": system},
                            {"role": "user", "content": json.dumps({"estado": snapshot, "pedido": mensaje}, ensure_ascii=False)}]}
    try:
        req = urllib.request.Request(endpoint, data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json",
                     "Accept": "application/json", "User-Agent": "Vida-RPG/1.2.2"}, method="POST")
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
                        xp = tarea.get("xp", 20)
                        if titulo and area in D["stats"] \
                                and isinstance(xp, (int, float)) and 0 <= xp <= 500 \
                                and (not hora or re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", hora)):
                            limpias.append({"hora": hora, "titulo": titulo, "area": area,
                                            "xp": int(xp)})
                validas.append({"tipo": tipo, "fecha": fecha, "tareas": limpias})
    return validas


# ---------- misiones del día ----------
def misiones(f):
    """Lista de (área, título, xp, id, hora) para la fecha f."""
    iso = f.isoformat()
    plan = D.get("planes", {}).get(iso, [])
    if plan:
        return [(tarea["area"], tarea["titulo"], tarea.get("xp", 20),
                 f"{iso}|plan:{i}", tarea.get("hora", ""))
                for i, tarea in enumerate(plan) if tarea.get("area") in D["stats"]]

    tareas = []
    for linea in D.get("perfil", {}).get("tareas_manuales", "").splitlines():
        if not linea.strip():
            continue
        hora = ""
        programada = re.match(r"^([01]\d|2[0-3]):([0-5]\d)\s*\|\s*(.+)$", linea.strip())
        if programada:
            hora = f"{programada.group(1)}:{programada.group(2)}"
            linea = programada.group(3)
        area, separador, titulo = linea.partition(":")
        if not separador:
            area, titulo = "Mente", area
        area = area.strip()
        if area not in D["stats"]:
            area = "Alimentación" if any(p in area.lower() for p in ("comida", "nutri")) else "Mente"
        if titulo.strip():
            tareas.append((area, titulo.strip(), 20, f"{iso}|manual:{len(tareas)}", hora))
    return tareas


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
    return ft.Container(content=ft.Column(list(c), spacing=4), padding=12, border_radius=8,
                        bgcolor=PANEL, border=ft.Border.all(1, BORDE), **k)


NEG = ft.FontWeight.BOLD


def main(page: ft.Page):
    page.title = "Vida RPG"
    D["ajustes_app"].setdefault("tema", "light")
    aplicar_tema(page)
    page.padding = 12
    global NOTIFICATIONS, CURRENT_PAGE
    CURRENT_PAGE = page
    if page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.ANDROID_TV):
        try:
            import flet_audio as fta
            AUDIO_PLAYERS.clear()
            for nombre in ("click", "registrar", "guardar", "reset", "prueba"):
                player = fta.Audio(src=f"{nombre}.wav", release_mode=fta.ReleaseMode.STOP,
                                   volume=float(D["ajustes_app"].get("sonido_volumen", 0.5)))
                AUDIO_PLAYERS[f"{nombre}.wav"] = player
                page.services.append(player)
        except ImportError:
            pass
    try:
        import flet_notifications as ftn
        NOTIFICATIONS = ftn.Notifications()
    except ImportError:
        NOTIFICATIONS = None
    root = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=10)
    t0 = dt.date.today()
    ST = {"vista": "hoy", "mes": (t0.year, t0.month), "dia": hoy(), "fecha_plan_intentada": ""}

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

    def alternar_tema(_event=None):
        actual = D["ajustes_app"].get("tema", "light")
        D["ajustes_app"]["tema"] = "light" if actual == "dark" else "dark"
        guardar()
        aplicar_tema(page)
        refresh()

    def boton_tema():
        oscuro = D["ajustes_app"].get("tema") == "dark"
        return ft.IconButton(
            icon=ft.Icons.LIGHT_MODE if oscuro else ft.Icons.DARK_MODE,
            tooltip="Cambiar a tema claro" if oscuro else "Cambiar a tema oscuro",
            on_click=alternar_tema)

    def v_inicio():
        perfil = D.get("perfil", {})
        contexto = ft.TextField(label="Tu contexto actual", value=perfil.get("contexto", ""),
                                multiline=True, min_lines=2, max_lines=4)
        nutricion = ft.TextField(label="Plan nutricional y restricciones", value=perfil.get("nutricion", ""),
                                 multiline=True, min_lines=2, max_lines=4)
        metas = ft.TextField(label="Metas y prioridades", value=perfil.get("metas", ""),
                             multiline=True, min_lines=2, max_lines=4)
        usar_ia = ft.Switch(label="Generar misiones con IA", value=perfil.get("modo") == "ia")
        api_key = ft.TextField(label="API key (opcional)", value=D.get("ia", {}).get("api_key", ""),
                               password=True, can_reveal_password=True)
        tareas = ft.TextField(label="Tareas manuales (una por línea: Área: tarea; opcional HH:MM | Área: tarea)",
                              value=perfil.get("tareas_manuales", ""), multiline=True,
                              min_lines=3, max_lines=8)
        error = T("", 12, color=ROJO)

        def entrar(_event):
            if not contexto.value.strip() or not nutricion.value.strip() or not metas.value.strip():
                error.value = "Completa contexto, plan nutricional y metas para continuar."
                page.update()
                return
            if not tareas.value.strip():
                error.value = "Agrega al menos una tarea manual de respaldo."
                page.update()
                return
            ia_activa = usar_ia.value and bool(api_key.value.strip())
            D["perfil"] = {"contexto": contexto.value.strip(), "nutricion": nutricion.value.strip(),
                           "metas": metas.value.strip(), "modo": "ia" if ia_activa else "manual",
                           "tareas_manuales": tareas.value.strip()}
            D["ia"]["api_key"] = api_key.value.strip()
            D["planes"] = {} if not ia_activa else {
                fecha: plan for fecha, plan in D.get("planes", {}).items() if fecha != hoy()}
            D["configurado"] = True
            ST["fecha_plan_intentada"] = ""
            guardar()
            if usar_ia.value and not ia_activa:
                aviso("Sin API key se activó el modo manual. Puedes configurar IA después en Ajustes.")
            refresh()

        return [
            ft.Container(height=18),
            ft.Row([ft.Image(src="logo.svg", width=56, height=56),
                    ft.Column([T("Vida RPG", 28, weight=NEG, color=TEXTO),
                               T("Configura tu punto de partida", 14, color=SECUNDARIO)], spacing=0),
                    ft.Container(expand=True), boton_tema()],
                   vertical_alignment=ft.CrossAxisAlignment.CENTER),
            tarjeta(T("Tu plan", 19, weight=NEG),
                    T("La IA adapta tus misiones al contexto. También puedes dejarlo todo en manual.", 13)),
                        T("El perfil se envía al proveedor configurado solo al usar IA; el modo manual queda en el dispositivo.",
                            11, color=SECUNDARIO),
            contexto, nutricion, metas, usar_ia, api_key, tareas, error,
            B("Guardar y entrar", entrar, icon=ft.Icons.ARROW_FORWARD),
        ]

    def refresh():
        if not D.get("configurado"):
            root.controls = v_inicio()
            page.update()
            return
        nav = ft.Row([ft.Button(content=ft.Row([
            ft.Icon(icon), T(n, 12)], spacing=6),
            on_click=lambda _event, k=k: ir(k),
            style=ft.ButtonStyle(bgcolor=NAV_ACTIVO if ST["vista"] == k else PANEL,
                                 color=NAV_TEXTO, shape=ft.RoundedRectangleBorder(radius=8)))
                      for k, n, icon in (("hoy", "Hoy", ft.Icons.TODAY),
                                         ("cal", "Calendario", ft.Icons.CALENDAR_MONTH),
                                         ("ed", "Editar", ft.Icons.TUNE),
                                         ("chat", "Asistente", ft.Icons.AUTO_AWESOME),
                                         ("ajustes", "Ajustes", ft.Icons.SETTINGS))] + [boton_tema()],
                     wrap=True, spacing=6, run_spacing=6)
        global_data = nivel_global()
        header = ft.Row([
            ft.Image(src="logo.svg", width=48, height=48, fit=ft.BoxFit.CONTAIN),
            ft.Column([
                T("Vida RPG", 24, weight=NEG, color=TEXTO),
                T(f"Nivel {global_data['nivel']} · {global_data['xp_nivel']}/{global_data['xp_siguiente']} XP", 12,
                                    color=SECUNDARIO),
            ], spacing=0),
        ], vertical_alignment=ft.CrossAxisAlignment.CENTER)
        controls: list[ft.Control] = [header, nav, *VISTAS[ST["vista"]]()]
        root.controls = controls
        page.update()
        perfil = D.get("perfil", {})
        if perfil.get("modo") == "ia" and D.get("ia", {}).get("api_key") \
                and hoy() not in D.get("planes", {}) and not ST.get("generando_plan") \
                and ST.get("fecha_plan_intentada") != hoy():
            ST["generando_plan"] = True
            ST["fecha_plan_intentada"] = hoy()
            page.run_task(generar_plan_ia)
        if NOTIFICATIONS is not None and not ST.get("recordatorios_iniciados"):
            ST["recordatorios_iniciados"] = True
            page.run_task(preparar_recordatorios)

    def ir(k):
        ST["vista"] = k
        refresh()

    def configurar_perfil(_event=None):
        D["configurado"] = False
        guardar()
        refresh()

    async def programar_recordatorios():
        if NOTIFICATIONS is None or not D["ajustes_app"].get("notificaciones", True):
            return
        if page.platform not in (ft.PagePlatform.ANDROID, ft.PagePlatform.ANDROID_TV,
                                 ft.PagePlatform.IOS, ft.PagePlatform.MACOS, ft.PagePlatform.WINDOWS):
            return
        try:
            if not await NOTIFICATIONS.are_notifications_enabled():
                return
            await NOTIFICATIONS.cancel_all_pending()
            ahora_dt = dt.datetime.now()
            lead = dt.timedelta(minutes=D["ajustes_app"].get("notificar_antes_min", 5))
            numero = 0
            for desplazamiento in range(7):
                fecha = dt.date.today() + dt.timedelta(days=desplazamiento)
                for actividad in misiones(fecha):
                    if not actividad[4]:
                        continue
                    hh, mm = map(int, actividad[4].split(":"))
                    disparo = dt.datetime.combine(fecha, dt.time(hh, mm)) - lead
                    if disparo <= ahora_dt:
                        continue
                    numero += 1
                    await NOTIFICATIONS.schedule(numero, when=disparo, title="Vida RPG",
                                                 body=actividad[1])
        except Exception:
            pass

    async def preparar_recordatorios():
        if NOTIFICATIONS is None:
            return
        try:
            if not D["ajustes_app"].get("notificaciones", True):
                await NOTIFICATIONS.cancel_all_pending()
                return
            await NOTIFICATIONS.request_permissions()
        except Exception:
            return
        await programar_recordatorios()

    async def generar_plan_ia():
        try:
            solicitud = (f"Crea las tareas de hoy ({hoy()}) según mi contexto, nutrición, metas y progreso. "
                         "Incluye ejercicio, alimentación, bienestar y prioridades personales; devuelve una acción "
                         "plan_dia con 3 a 7 tareas y horas opcionales. Usa únicamente áreas existentes.")
            resultado = await asyncio.to_thread(llamar_ia, solicitud)
            acciones = validar_acciones(resultado.get("acciones", []))
            plan = next((a["tareas"] for a in acciones
                         if a["tipo"] == "plan_dia" and a["fecha"] == hoy()), None)
            if plan:
                D.setdefault("planes", {})[hoy()] = plan
                guardar()
                refresh()
                page.run_task(programar_recordatorios)
            elif resultado.get("respuesta"):
                aviso("No se pudo crear el plan con IA; se muestran tus tareas manuales.")
        finally:
            ST["generando_plan"] = False
            refresh()

    # ----- registrar y deshacer -----
    def anotar(area, texto, calidad, xp, mid="", tipo="tarea"):
        D["log"].append({"id": nid(), "fecha": hoy(), "hora": ahora(), "area": area, "texto": texto,
                         "calidad": calidad, "xp": xp, "mid": mid, "tipo": tipo})
        guardar()

    def registrar(area, texto, calidad, base, mid=""):
        generar_sonido("registrar")
        antes = nivel(xp_area(area))[0]
        xp = round(base * D["ajustes"]["mult"][calidad])
        anotar(area, texto, calidad, xp, mid)
        refresh()
        despues = nivel(xp_area(area))[0]
        msg = f"+{xp} XP en {area}" + (f" · 🎉 ¡Nivel {despues}!" if despues > antes else "")
        aviso(msg)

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
            filas.append(tarjeta(
                T(f"{D['stats'][area]['icon']} {area}: {titulo}" + (f"  ⏰ {hora}" if hora else "")),
                ft.Row([
                    T(f"{xp} XP", 12),
                    B("✔ Hecha" if hecha else "Hecho",
                      lambda _event, a=area, t=titulo, x=xp, m=mid: calificar(a, t, x, m),
                      disabled=hecha),
                    IB(ft.Icons.DELETE, lambda _event, m=mid: quitar(m), disabled=hecha),
                ]),
                opacity=0.45 if hecha else 1))
        nq = sum(1 for m in todas if m[3] in D["ocultas"])

        def regenerar(_event):
            hoy_iso = hoy()
            D["ocultas"] = [m for m in D["ocultas"] if not m.startswith(hoy_iso)]
            if D.get("perfil", {}).get("modo") == "ia":
                D.get("planes", {}).pop(hoy_iso, None)
                ST["fecha_plan_intentada"] = ""
            guardar()
            refresh()
            aviso("Misiones regeneradas")

        return ([T(f"Hoy: +{xp_hoy} XP · Misiones {hechas}/{len(ms)}", 15),
                 ft.ProgressBar(value=hechas / len(ms) if ms else 0, color="#4ade80"),
             B("Deshacer última acción", deshacer, disabled=not D["log"], icon=ft.Icons.UNDO),
                 ft.Row(ruedas, wrap=True, alignment=ft.MainAxisAlignment.CENTER, spacing=10, run_spacing=10),
             ft.Row([T("Misiones de hoy", 20, weight=NEG),
                 T("Toca una rueda para registrar actividad", 11, color=SECUNDARIO)],
                wrap=True, alignment=ft.MainAxisAlignment.SPACE_BETWEEN)] + filas
                + ([B(f"Restaurar {nq} misión(es) quitada(s)", restaurar)] if nq else [])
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
                    bgcolor=DIA_SELECCIONADO if f == ST["dia"] else DIA_CON_XP if x else PANEL,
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
                    for x in D["log"]:
                        if x["area"] == nombre:
                            x["area"] = o["nombre"]
                D["stats"][o["nombre"]].update(icon=o["icon"], color=o["color"])
            else:
                D["stats"][o["nombre"]] = {"icon": o["icon"], "color": o["color"]}
            guardar()
            refresh()

        form("Área", [("nombre", "Nombre", "s"), ("icon", "Emoji", "s"), ("color", "Color (#RRGGBB)", "s")],
             {"nombre": nombre or "", "icon": a["icon"], "color": a["color"]}, gd, validar)

    def del_area(n):
        def go():
            D["stats"].pop(n, None)
            guardar()
            refresh()
        confirmar(f"Se borra «{n}». Su historial queda en el calendario, pero su XP deja de contar.", go)

    def v_ed():
        c: list[ft.Control] = [T("Áreas", 20, weight=NEG)]
        for n, s in D["stats"].items():
            c.append(tarjeta(ft.Row([T(f"{s['icon']} {n} · nivel {nivel(xp_area(n))[0]}", expand=True),
                                     IB(ft.Icons.EDIT, lambda _event, n=n: ed_area(n)),
                                     IB(ft.Icons.DELETE, lambda _event, n=n: del_area(n))])))
        c += [B("+ Área", lambda _event: ed_area()),
              B("Configurar perfil y tareas manuales", configurar_perfil, icon=ft.Icons.PERSON)]
        aj = D["ajustes"]
        campos = [("seg", "XP por segmento de rueda", aj["seg"]),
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
            aj.update(seg=int(n["seg"]), xp_libre=int(n["xp_libre"]))
            aj["mult"] = {q: n[q] for q in CALIDADES}
            guardar()
            refresh()
            aviso("Ajustes guardados")

        return c + [T("Ajustes de XP", 20, weight=NEG), *tf.values(), B("Guardar ajustes", g_aj)]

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
                D.setdefault("planes", {}).setdefault(hoy(), []).append(
                    {"area": accion["area"], "titulo": accion["titulo"],
                     "xp": accion["xp"], "hora": accion["hora"]})
            elif tipo == "agregar_area":
                D["stats"][accion["nombre"]] = {"icon": accion["icono"], "color": accion["color"]}
            elif tipo == "plan_dia":
                D.setdefault("planes", {})[accion["fecha"]] = accion["tareas"]
        D["ia"]["pendientes"] = []
        guardar()
        refresh()
        page.run_task(programar_recordatorios)
        aviso("Cambios del asistente aplicados")

    def v_ajustes():
        app = D["ajustes_app"]
        sw_sonido = ft.Switch(label="Sonidos activados", value=bool(app["sonido"]))
        sw_notificaciones = ft.Switch(label="Notificaciones activadas", value=bool(app["notificaciones"]))
        volumen = ft.Slider(min=0, max=1, divisions=10, value=float(app["sonido_volumen"]),
                            label="Volumen {value}")
        antes = ft.TextField(label="Avisar minutos antes", value=str(app["notificar_antes_min"]))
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
                        "notificar_antes_min": lead})
            ia.update({"endpoint": ia_endpoint.value.strip(), "modelo": ia_modelo.value.strip(),
                       "api_key": ia_key.value.strip(),
                       "temperatura": float(ia_temp.value if ia_temp.value is not None else ia["temperatura"])} )
            guardar()
            generar_sonido("guardar")
            refresh()
            page.run_task(preparar_recordatorios)
            aviso("Ajustes guardados")

        def resetear(_event):
            def ejecutar():
                D["log"] = []
                D["ocultas"] = []
                D["nivel_global"] = {"xp": 0, "nivel": 1, "xp_nivel": 0, "xp_siguiente": 100}
                guardar()
                generar_sonido("reset")
                refresh()
                aviso("El progreso volvió a nivel cero")
            confirmar("Esto elimina todo el historial y devuelve XP, niveles y misiones completadas a cero.", ejecutar)

        def probar_sonido(_event):
            generar_sonido("prueba")

        async def probar_notificacion_async():
            try:
                if NOTIFICATIONS is not None:
                    permitida = await NOTIFICATIONS.request_permissions()
                    if not permitida:
                        aviso("Activa las notificaciones para Vida RPG en los ajustes del dispositivo.")
                        return
                await enviar_notificacion("Vida RPG", "La prueba de notificación funciona")
                await programar_recordatorios()
                aviso("Notificación enviada")
            except Exception:
                aviso("No fue posible mostrar la notificación en este dispositivo.")

        def probar_notificacion(_event):
            page.run_task(probar_notificacion_async)

        return [T("Ajustes", 20, weight=NEG),
                sw_sonido, volumen, B("Probar sonido", probar_sonido),
                sw_notificaciones, antes, B("Probar notificación", probar_notificacion),
            T("Asistente IA", 16, weight=NEG), ia_endpoint, ia_modelo, ia_key, ia_temp,
                B("Guardar ajustes", guardar_app),
                B("Editar perfil y plan", configurar_perfil, icon=ft.Icons.PERSON),
                T("Datos", 16, weight=NEG),
                B("Reiniciar todo a cero", resetear),
                T("Acerca de", 16, weight=NEG),
                T("Vida RPG v1.2.2 · Tu progreso se guarda localmente.", 12),
                T("Sonidos y notificaciones usan recursos del sistema cuando están disponibles.", 11)]

    VISTAS = {"hoy": v_hoy, "cal": v_cal, "ed": v_ed, "chat": v_chat, "ajustes": v_ajustes}
    page.add(ft.SafeArea(content=root, expand=True))
    refresh()


ft.run(main, assets_dir="assets")
