"""Vida RPG: tus stats de vida como un videojuego (Flet: corre en PC y se empaqueta como APK).

PC:       pip install "flet[all]"   y luego   flet run
Android:  flet build apk   (o usa el workflow de GitHub Actions incluido)

Licencia MIT: puedes usar, copiar, modificar y distribuir este software libremente,
conservando este aviso. Se entrega "tal cual", sin garantía de ningún tipo.
"""
import datetime as dt
import json
import math
import os
import random
from pathlib import Path

import flet as ft
import flet.canvas as cv

DB = Path(os.getenv("FLET_APP_STORAGE_DATA") or ".") / "datos_vida_rpg.json"
SEG_XP = 25  # XP por segmento. Nivel N = 4*N segmentos: 0/4, luego 0/8, 0/12...
CALIDAD = {"Bien": 1.0, "Más o menos": 0.5, "Mal": 0.2}  # multiplicador de XP
PALETA = ["#ff6b6b", "#4ade80", "#60a5fa", "#c084fc", "#fbbf24", "#22d3ee", "#f472b6", "#a3e635"]
BASE = {"Ejercicio": "💪", "Alimentación": "🥗", "Socialización": "🗣️",
        "Estudio": "📚", "Lectura": "📖", "Mente": "🧘"}
FONDO, PANEL, TEXTO = "#14122b", "#1f1b3d", "#f1ecff"

# ---------- contenido de las misiones (edítalo a tu gusto) ----------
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


# ---------- datos ----------
def nuevo():
    return {"stats": {n: {"icon": i, "color": PALETA[k % len(PALETA)], "xp": 0}
                      for k, (n, i) in enumerate(BASE.items())},
            "log": [], "done": [], "contexto": "Poco tiempo",
            "despensa": "huevo, arroz, frijol, pollo, tortilla, jitomate, aguacate, plátano, avena, cebolla"}


def cargar():
    try:
        return json.loads(DB.read_text("utf-8"))
    except Exception:
        return nuevo()


D = cargar()


def guardar():
    try:
        DB.write_text(json.dumps(D, ensure_ascii=False), "utf-8")
    except Exception:
        pass  # sin permiso de escritura: la app sigue, pero no guarda


def nivel(xp):
    """Devuelve (nivel, xp dentro del nivel). El nivel N cuesta 100*N XP."""
    n = 1
    while xp >= 100 * n:
        xp -= 100 * n
        n += 1
    return n, xp


# ---------- misiones del día (cambian solas cada fecha) ----------
def comidas(rnd):
    casa = {x.strip().lower() for x in D["despensa"].split(",") if x.strip()}
    pts = []
    for nombre, ing in RECETAS.items():
        faltan = [i for i in ing if not any(i in c or c in i for c in casa)]
        pts.append((len(faltan) / len(ing), rnd.random(), nombre, faltan))
    return sorted(pts)[:3]


def misiones():
    o = dt.date.today().toordinal()
    rnd = random.Random(o)
    fz, cd = FUERZA[o % 4], CARDIO[o % 7]
    ms = [("Ejercicio", f"Fuerza ({fz[0]}): {fz[1]}", 40), ("Ejercicio", f"Cardio: {cd}", 40)]
    for momento, (_, _, plato, falta) in zip(("Desayuno", "Comida", "Cena"), comidas(rnd)):
        extra = f" (te falta: {', '.join(falta)})" if falta else " (todo en casa ✅)"
        ms.append(("Alimentación", f"{momento}: {plato}{extra}", 20))
    ms += [("Socialización", rnd.choice(SOCIAL[D["contexto"]]), 25),
           ("Mente", rnd.choice(MENTE), 25),
           ("Estudio", "2 bloques de estudio profundo de 25 min, sin celular", 30),
           ("Lectura", "Lee 15 páginas y anota una idea clave", 20)]
    ms += [(n, f"Dedica 20 min a {n}", 20) for n in D["stats"] if n not in BASE]
    return ms


# ---------- anillo segmentado ----------
def anillo(s):
    n, xp = nivel(s["xp"])
    k = 4 * n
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
        f = max(0, min(1, (xp - i * SEG_XP) / SEG_XP))
        if f > 0.02:
            trazo(a0, a0 + (a1 - a0) * f, s["color"])
    formas += [cv.Text(x=75, y=62, value=s["icon"], style=ft.TextStyle(size=28), alignment=ft.Alignment(0, 0)),
               cv.Text(x=75, y=96, value=f"{int(xp // SEG_XP)}/{k}", alignment=ft.Alignment(0, 0),
                       style=ft.TextStyle(size=15, weight=ft.FontWeight.BOLD, color=TEXTO))]
    return cv.Canvas(shapes=formas, width=150, height=150)


# ---------- interfaz ----------
def main(page: ft.Page):
    page.title = "Vida RPG"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = FONDO
    page.padding = 12
    root = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=12)

    def registrar(stat, texto, calidad, base, mid=None):
        s = D["stats"][stat]
        antes = nivel(s["xp"])[0]
        xp = round(base * CALIDAD[calidad])
        s["xp"] += xp
        D["log"].append({"fecha": dt.date.today().isoformat(), "stat": stat,
                         "texto": texto, "calidad": calidad, "xp": xp})
        if mid:
            D["done"].append(mid)
        guardar()
        refresh()
        ahora = nivel(s["xp"])[0]
        aviso = f"+{xp} XP en {stat}" + (f" · 🎉 ¡Nivel {ahora}!" if ahora > antes else "")
        page.show_dialog(ft.SnackBar(ft.Text(aviso)))

    def calificar(stat, titulo, base, mid=None):
        nota = ft.TextField(label="Cuéntalo en una línea (opcional)")

        def elegir(q):
            def h(e):
                page.pop_dialog()
                extra = f" — {nota.value}" if nota.value else ""
                registrar(stat, titulo + extra, q, base, mid)
            return h

        page.show_dialog(ft.AlertDialog(
            title=ft.Text("¿Cómo te fue?"),
            content=ft.Column([ft.Text(f"{stat}: {titulo}", size=13), nota], tight=True),
            actions=[ft.Button(q, on_click=elegir(q)) for q in CALIDAD]
                    + [ft.TextButton("Cancelar", on_click=lambda e: page.pop_dialog())]))

    def agregar():
        nombre = ft.TextField(label="Nombre del área (ej. Finanzas)")

        def ok(e):
            n = (nombre.value or "").strip()
            if n and n not in D["stats"]:
                D["stats"][n] = {"icon": "⭐", "xp": 0, "color": PALETA[len(D["stats"]) % len(PALETA)]}
                page.pop_dialog()
                guardar()
                refresh()

        page.show_dialog(ft.AlertDialog(
            title=ft.Text("Nueva área"), content=nombre,
            actions=[ft.Button("Agregar", on_click=ok),
                     ft.TextButton("Cancelar", on_click=lambda e: page.pop_dialog())]))

    def ciclar_contexto(e):
        ks = list(SOCIAL)
        D["contexto"] = ks[(ks.index(D["contexto"]) + 1) % len(ks)]
        guardar()
        refresh()

    def regenerar(e):
        guardar()
        refresh()

    def vista():
        hoy = dt.date.today().isoformat()
        ms = misiones()
        hechas = sum(f"{hoy}|{s}|{t}" in D["done"] for s, t, _ in ms)
        xp_hoy = sum(x["xp"] for x in D["log"] if x["fecha"] == hoy)
        tarjetas = []
        for nombre, st in D["stats"].items():
            tarjetas.append(ft.Container(
                padding=10, border_radius=16, bgcolor=PANEL,
                on_click=lambda e, n=nombre: calificar(n, "Actividad libre", 20),
                content=ft.Column([anillo(st), ft.Text(nombre, weight=ft.FontWeight.BOLD),
                                   ft.Text(f"Nivel {nivel(st['xp'])[0]} · {st['xp']} XP", size=12)],
                                  horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2)))
        tarjetas.append(ft.IconButton(icon=ft.Icons.ADD, on_click=lambda e: agregar()))
        filas = []
        for stat, titulo, base in ms:
            mid = f"{hoy}|{stat}|{titulo}"
            hecha = mid in D["done"]
            filas.append(ft.Container(
                padding=10, border_radius=12, bgcolor=PANEL, opacity=0.4 if hecha else 1,
                content=ft.Row([
                    ft.Text(f"{D['stats'][stat]['icon']} {stat}: {titulo}", size=13, expand=True),
                    ft.Text(f"{base} XP", size=12),
                    ft.Button("✔" if hecha else "Hecho", disabled=hecha,
                              on_click=lambda e, s=stat, t=titulo, b=base, m=mid: calificar(s, t, b, m))])))
        historial = [ft.Text(f'{x["fecha"]} · {x["stat"]} · {x["texto"][:50]} · {x["calidad"]} · +{x["xp"]} XP', size=12)
                     for x in reversed(D["log"][-10:])]
        return ([ft.Text("Vida RPG", size=30, weight=ft.FontWeight.BOLD),
                 ft.Text(f"Hoy: +{xp_hoy} XP · Misiones {hechas}/{len(ms)}", size=15),
                 ft.ProgressBar(value=hechas / len(ms), color="#4ade80"),
                 ft.Text("Toca una rueda para registrar una actividad libre.", size=12),
                 ft.Row(tarjetas, wrap=True, alignment=ft.MainAxisAlignment.CENTER, spacing=10, run_spacing=10),
                 ft.Text("Misiones de hoy", size=20, weight=ft.FontWeight.BOLD)]
                + filas
                + [ft.Text("Despensa y contexto", size=20, weight=ft.FontWeight.BOLD),
                   ft.TextField(label="Lo que tengo en casa (separado por comas)", value=D["despensa"],
                                on_change=lambda e: D.__setitem__("despensa", e.control.value)),
                   ft.Button(f"Contexto social: {D['contexto']} (cambiar)", on_click=ciclar_contexto),
                   ft.Button("Regenerar misiones", on_click=regenerar),
                   ft.Text("Historial reciente", size=20, weight=ft.FontWeight.BOLD)]
                + historial)

    def refresh():
        root.controls = vista()
        page.update()

    page.add(ft.SafeArea(content=root, expand=True))
    refresh()


ft.run(main)
