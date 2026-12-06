# Vida RPG

Tus stats de vida como un videojuego. Cada área (ejercicio, alimentación, socialización, estudio, lectura y mente) es una rueda que sube de nivel conforme completas misiones diarias.

**[Descargar el APK para Android](https://github.com/Droxox/Vida-rpg/releases/latest)** · Código abierto (MIT)

## Qué hace

- **Ruedas por área:** el nivel N tiene 4×N segmentos de 25 XP. Nivel 1: 0/4, nivel 2: 0/8, nivel 3: 0/12, y así.
- **Misiones diarias** que cambian cada día: fuerza (empuje, piernas, tirón, core) y cardio, tres comidas según lo que tengas en casa, una misión social según tu contexto, meditación o control emocional, estudio y lectura.
- **XP según cómo te fue:** al terminar una misión eliges Bien (100 % del XP), Más o menos (50 %) o Mal (20 %), y puedes añadir una nota.
- **Actividad libre:** toca una rueda para registrar cualquier actividad (20 XP base).
- **Áreas propias:** el botón + agrega áreas nuevas; cada una recibe su misión diaria.
- **Progreso local:** todo se guarda en `datos_vida_rpg.json`, con historial de las últimas 10 actividades. No se envía nada a internet.

## Instalar en Android

1. Abre la página de [Releases](https://github.com/Droxox/Vida-rpg/releases) y descarga `vida-rpg.apk` de la versión más reciente.
2. Ábrelo y permite "instalar apps desconocidas" cuando Android lo pida.
3. Si Play Protect avisa, elige "Instalar de todos modos". El APK está firmado con clave de depuración, no con una de Play Store.

## Ejecutar en PC

    pip install "flet[all]"
    flet run

## Compilar el APK

En tu equipo (la primera vez descarga Flutter, JDK 17 y el Android SDK automáticamente):

    flet build apk --yes

Con GitHub Actions: al subir una etiqueta de versión se compila el APK y se publica en una Release.

    git tag v0.1.1
    git push origin v0.1.1

También puedes lanzarlo a mano desde Actions → Build APK → Run workflow; el APK queda como artifact `vida-rpg-apk`.

## Personalizar

Las rutinas, recetas y misiones sociales y de mente están al inicio de `main.py` (`FUERZA`, `CARDIO`, `RECETAS`, `SOCIAL`, `MENTE`). El XP por segmento y los multiplicadores de calidad están en `SEG_XP` y `CALIDAD`.

## Ideas pendientes

- Que un modelo local califique tu descripción en texto libre en vez de elegir Bien / Más o menos / Mal.
- Gráficas de progreso histórico.

## Licencia

MIT. Ver [LICENSE](LICENSE).
