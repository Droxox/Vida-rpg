# Vida RPG

Tus stats de vida como un videojuego. Cada área (ejercicio, alimentación, socialización, estudio, lectura y mente) es una rueda que sube de nivel conforme completas misiones diarias.

**[Descargar el APK para Android](https://github.com/Droxox/Vida-rpg/releases/latest)** · Versión 1.2.2 · Código abierto (MIT)

## Novedades de la 1.2.2

- **Configuración inicial:** define contexto, plan nutricional y metas antes de entrar.
- **Misiones personalizadas:** la IA genera el plan diario desde tu perfil; si no tienes API key, configura tus tareas manualmente en el mismo inicio.
- **Android:** audio y recordatorios locales con servicios nativos; las alarmas programadas pueden llegar aunque la app esté cerrada.
- **Correcciones Android:** reproducción de audio y notificaciones con servicios nativos de Flet.
- **Interfaz:** navegación minimalista con iconos y el logo incluido como icono de aplicación.
- Se conserva el historial y el XP local al actualizar desde versiones anteriores.

## Qué hace

- **Ruedas por área:** el nivel N tiene 4×N segmentos de 25 XP (editable). Nivel 1: 0/4, nivel 2: 0/8, nivel 3: 0/12, y así.
- **Misiones diarias** adaptadas a tus metas y nutrición por IA, o configuradas manualmente.
- **XP según cómo te fue:** al terminar una misión eliges Bien, Más o menos o Mal (100 %, 50 % y 20 % del XP, editable) y puedes añadir una nota.
- **Actividad libre:** toca una rueda para registrar cualquier actividad.
- **Progreso local:** el historial se guarda en `datos_vida_rpg.json`. El perfil solo se envía al proveedor configurado cuando activas el asistente IA.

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

    git tag v1.2.2
    git push origin v1.2.2

También puedes lanzarlo a mano desde Actions → Build APK → Run workflow.

## Ideas pendientes

- Que un modelo local califique tu descripción en texto libre.
- Gráficas de progreso histórico.

## Licencia

MIT. Ver [LICENSE](LICENSE).
