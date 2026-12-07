# Vida RPG

Tus stats de vida como un videojuego. Cada área (ejercicio, alimentación, socialización, estudio, lectura y mente) es una rueda que sube de nivel conforme completas misiones diarias.

**[Descargar el APK para Android](https://github.com/Droxox/Vida-rpg/releases/latest)** · Versión 1.2.1 · Código abierto (MIT)

## Novedades de la 1.2.1

- Corregida la reproducción de sonidos en Android mediante `flet-audio`.

## Novedades de la 1.1.0

- **Deshacer:** el botón "Deshacer última acción" (se puede repetir) y el borrado de cualquier entrada desde el calendario. El XP se calcula siempre desde el historial, así que deshacer es exacto.
- **Todo editable:** áreas (nombre, emoji, color), actividades (área, XP, días, hora, grupo de rotación, contexto, pausa), recetas, recompensas y ajustes de XP.
- **Borrar:** misiones del día (con "Restaurar"), actividades, áreas, recompensas y entradas del historial.
- **Calendario:** vista mensual con el XP de cada día; toca un día para ver qué hiciste.
- **Recompensas:** después de cada tarea te ofrece una recompensa desbloqueada por nivel, como comer algo que te guste.
- Los datos de la 1.0.0 se migran solos.

## Qué hace

- **Ruedas por área:** el nivel N tiene 4×N segmentos de 25 XP (editable). Nivel 1: 0/4, nivel 2: 0/8, nivel 3: 0/12, y así.
- **Misiones diarias** generadas desde tu lista de actividades: fuerza y cardio que rotan cada día, tres comidas según lo que tengas en casa, una misión social según tu contexto, meditación o control emocional, estudio y lectura.
- **XP según cómo te fue:** al terminar una misión eliges Bien, Más o menos o Mal (100 %, 50 % y 20 % del XP, editable) y puedes añadir una nota.
- **Actividad libre:** toca una rueda para registrar cualquier actividad.
- **Progreso local:** todo se guarda en `datos_vida_rpg.json`. No se envía nada a internet.

## Instalar en Android

1. Abre [Releases](https://github.com/Droxox/Vida-rpg/releases) y descarga `vida-rpg.apk` de la versión más reciente.
2. Ábrelo y permite "instalar apps desconocidas" cuando Android lo pida.
3. Si Play Protect avisa, elige "Instalar de todos modos".

## Actualizar sin perder datos (firma fija)

Android solo instala una versión encima de otra si ambas llevan la misma firma. Por defecto cada build se firma con una clave nueva, así que crea una fija una sola vez (desde Termux, dentro del repo):

    pkg install openjdk-17
    keytool -genkeypair -keystore ~/upload.jks -keyalg RSA -keysize 2048 -validity 10000 -alias upload
    base64 -w0 ~/upload.jks | gh secret set ANDROID_KEYSTORE_B64
    gh secret set ANDROID_KEYSTORE_PASS

Usa la misma contraseña en `keytool` y en el último comando, y guarda una copia de `upload.jks`: si la pierdes, tendrás que desinstalar la app para actualizar.

## Ejecutar en PC

    pip install "flet[all]"
    flet run

## Compilar el APK

En tu equipo (la primera vez descarga Flutter, JDK 17 y el Android SDK automáticamente):

    flet build apk --yes

Con GitHub Actions: al subir una etiqueta de versión se compila el APK y se publica en una Release.

    git tag v1.2.1
    git push origin v1.2.1

También puedes lanzarlo a mano desde Actions → Build APK → Run workflow.

## Ideas pendientes

- Notificaciones a la hora programada (las horas ya se guardan en cada actividad).
- Que un modelo local califique tu descripción en texto libre.
- Gráficas de progreso histórico.

## Licencia

MIT. Ver [LICENSE](LICENSE).
