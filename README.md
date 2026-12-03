# Nexora TV

Cliente de streaming propio para **Android**: un solo APK que funciona en **Android TV, celular y tablet**,
con el diseño adaptándose a cada tamaño y orientación. El catálogo lo sirve tu backend; la app no trae
contenido ni credenciales de terceros.

## Requisitos

- Android Studio Narwhal o superior (AGP 8.13.2, Gradle 8.13, JDK 17).
- `minSdk 23` (Android 6) / `targetSdk 36` (obligatorio en Google Play desde agosto de 2026).

## Compilar

```bash
# depuración
./gradlew assembleDebug
# APK firmado para distribuir
./gradlew assembleRelease
```

El APK de depuración queda en `app/build/outputs/apk/debug/app-debug.apk`.
Para TV se instala igual: `adb connect <ip-de-la-tv>:5555` y `adb install -r app-debug.apk`.

## Servidor de pruebas

El repo trae un backend de referencia que cumple `CONTRATO_API.md`, sin dependencias:

```bash
python3 server/server.py --port 8099
```

En la app, pantalla inicial: `http://<ip-de-tu-equipo>:8099/v1`. Trae categorías, canales, catálogo
paginado, series con episodios, EPG y streams HLS públicos de demostración. Ver
[`server/README.md`](server/README.md).

## Apuntar al servidor

Hay dos formas, y la segunda manda:

1. **`app/src/main/assets/config.json`** trae la URL por defecto (`base`), las rutas de cada operación,
   los IDs de columna, el tamaño de página y las categorías marcadas como adultas.
2. **Pantalla inicial**: si la URL por defecto no responde, la app pide la dirección del servidor y la
   guarda en el aparato. Se puede cambiar después en **Ajustes → Servidor**. No hace falta recompilar.

Si dejas la URL de ejemplo (`api.tudominio.com`) la app lo detecta y te lo dice en pantalla en lugar de
quedarse cargando para siempre.

## Diseño por dispositivo

| Dispositivo | Navegación | Columnas de grid | Orientación |
|---|---|---|---|
| Android TV | rail lateral + D-pad | 6 | siempre horizontal |
| Tablet horizontal | rail lateral | 5 | libre |
| Tablet vertical | rail lateral | 4 | libre |
| Celular horizontal | rail lateral | 4 | libre |
| Celular vertical | barra inferior | 2 | libre |

El reproductor siempre abre en horizontal y mantiene la pantalla encendida.


## Marca

El logo y la paleta salen del arte de Nexora TV (`store/` guarda las piezas para publicar).

| Uso | Recurso |
|---|---|
| Icono de launcher (cuadrado, redondo y adaptativo) | `res/mipmap-*/ic_launcher*.png`, `res/drawable-nodpi/ic_launcher_foreground.png` |
| Banner de Android TV (320x180) | `res/drawable-nodpi/tv_banner.png` |
| Pantalla de arranque | `res/drawable/launch_screen.xml` |
| Logo completo dentro de la app | `res/drawable-nodpi/logo_nexora.png` |
| Solo la marca (rail y carga) | `res/drawable-nodpi/logo_mark.png` |
| Play Store | `store/icon_512.png`, `store/tv_banner_1280x720.png`, `store/feature_graphic_1024x500.png` |

Paleta (definida en `ui/theme/Theme.kt` y `res/values/colors.xml`):

| Color | Hex |
|---|---|
| Magenta | `#DF2CFB` |
| Violeta | `#9910FA` |
| Indigo | `#4C08E7` |
| Azul | `#076FFB` |
| Cian | `#0FCCFB` |
| Fondo | `#03031C` |
| Acento (rellenos y foco) | `#8B1CFA` |

`BrandGradient` (magenta -> violeta -> azul -> cian) se usa en botones, chips activos,
bordes de foco y la linea del rail.

## Estructura

```
app/src/main/assets/config.json      configuracion del cliente (URL, rutas, columnas)
app/src/main/java/com/nexoratv/app/
  data/     AppConfig, ApiClient, Repository, Models, SessionStore
  ui/       AppRoot, AppViewModel, theme/ (colores + breakpoints), components/, screens/, player/
app/src/main/res/drawable-nodpi/      logo, marca, icono adaptativo y banner de TV
server/                               backend de referencia que cumple el contrato
store/                                icono y banners listos para Play Store
tools/make_brand_assets.py            regenera los recursos de marca desde el logo original
tools/generate_keystore.sh            crea la firma de release
```

- `data/ApiClient` arma cada petición a partir de la plantilla de `config.json` y la firma con los datos
  reales del equipo (`Build.MODEL`, `Build.VERSION`, `ANDROID_ID`).
- `data/Repository` traduce las respuestas a `Category`, `LiveChannel`, `VodItem`, tolerando nombres
  alternativos de campo.
- `ui/theme/Layout.kt` decide si es TV, tablet o celular y cuántas columnas usar.
- `SessionStore` guarda la sesión, la URL sobrescrita y el PIN parental (SHA-256 con sal).

## Estado

- [x] Alta de dispositivo y sesión persistente
- [x] TV en vivo con categorías y grid
- [x] Catálogo VOD (películas, series, infantil, anime)
- [x] Búsqueda
- [x] Reproductor HLS con Media3/ExoPlayer y cabeceras de autenticación
- [x] Control parental con PIN
- [x] Marca aplicada: icono, banner de TV, arranque, logo en la UI y paleta del logo
- [x] Layouts para TV, tablet y celular en ambas orientaciones
- [ ] Paginación incremental del VOD (hoy carga la primera página)
- [ ] Detalle con temporadas y episodios
- [ ] EPG

## Notas

- `android:usesCleartextTraffic="true"` está activo porque muchos servidores de streaming sirven HLS por
  HTTP y porque el servidor de pruebas es local. Si tu backend usa TLS, ponlo en `false` en el manifest.
- La interfaz respeta los insets del sistema (`safeDrawingPadding`), necesario desde `targetSdk 35`.
- El código de Roku que sirvió de base para la interfaz se menciona como archivado en `legacy-roku/`, pero
  esa carpeta no está en el repositorio.

Ver `CONTRATO_API.md` para lo que debe exponer tu servidor.
