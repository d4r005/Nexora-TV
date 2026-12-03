# Qué falta para que Nexora TV funcione

Estado al 3 de diciembre de 2026. Lo que ya está listo: la app compila (`./gradlew assembleDebug`
produce `app-debug.apk`), la marca está aplicada y la interfaz cubre TV, tablet y celular.

## 1. Un servidor que cumpla el contrato (bloqueante)

`app/src/main/assets/config.json` apunta a `https://api.tudominio.com/v1`, que es un marcador de
posición. La app lo detecta y abre la pantalla para escribir la dirección del servidor, pero sin
backend no hay catálogo, ni canales, ni reproducción.

El contrato de `CONTRATO_API.md` corresponde a un middleware de portal IPTV. Hay que servir, como
mínimo:

| Operación | Ruta por defecto | Uso |
|---|---|---|
| Alta de dispositivo | `POST /auth/device` | Sesión anónima por equipo |
| Columnas / categorías | `POST /v3/getColumnContents` | Menú de categorías |
| Canales en vivo | `POST /v6/getLiveData` | Grid de TV |
| Catálogo VOD | `POST /v3/filterByContent` | Películas, series, infantil, anime |
| Detalle | `POST /v4/getItemData` | Ficha y episodios |
| Reproducir VOD | `POST /v10/startPlayVOD` | URL del stream |
| Reproducir en vivo | `POST /v4/startPlayLive` | URL del stream |
| Búsqueda | `POST /searchResourceOrPerson` | Resultados |

Dos caminos:

1. **Apuntar a la API de tu proveedor de contenido**, si ya expone esas rutas.
2. **Montar un proxy propio** que traduzca tu catálogo a esas rutas. Es lo que hace viable usar
   cualquier fuente: la app solo entiende ese formato.

Datos que hay que ajustar en `config.json` con los reales del panel:

- `base`, `defaultPortal` (`principal` es de ejemplo).
- `columns`: `vivo`, `vodVod`, `animeVod`, `kidsVod` — los `columnId` verdaderos.
- `reauthCodes`: los códigos que invalidan sesión en tu servidor.
- `liveUrl` / `vodUrl` y `streamHeaders` según tu CDN.
- `adultCategories`: cómo marca tu panel el contenido para adultos.

## 2. Contenido y derechos

Falta el contenido en sí (streams HLS servidos por CDN) y la licencia para redistribuirlo. Es el
punto que más pesa al publicar: Google Play rechaza apps de streaming sin derechos sobre el
contenido, y las cadenas de TV en vivo suelen requerir acuerdo por territorio.

## 3. Firma del APK de release

`app/build.gradle.kts` no tiene `signingConfigs`: `./gradlew assembleRelease` genera un APK sin
firmar, que no se puede instalar ni subir. Falta:

```kotlin
// en android { }
signingConfigs {
    create("release") {
        storeFile = file(keystoreProperties["storeFile"] as String)
        storePassword = keystoreProperties["storePassword"] as String
        keyAlias = keystoreProperties["keyAlias"] as String
        keyPassword = keystoreProperties["keyPassword"] as String
    }
}
buildTypes { release { signingConfig = signingConfigs.getByName("release") } }
```

El keystore y `keystore.properties` van fuera del repo (agregar a `.gitignore`). Si se pierde el
keystore, no se pueden publicar actualizaciones de esa app.

## 4. Nivel de API para publicar en Google Play

El proyecto usa `compileSdk 34` / `targetSdk 34`. Desde el 31 de agosto de 2026 Google Play exige
`targetSdk 36` (Android 16) para apps nuevas y actualizaciones. Para subir hay que subir
`compileSdk`/`targetSdk` a 36, y eso arrastra AGP (8.5.2 hoy) y Gradle (8.7 hoy) a versiones
compatibles. Es un cambio de dependencias, no de lógica, pero hay que probarlo en aparato.

## 5. Funciones que todavía no están

- **Paginación del VOD**: hoy carga la primera página (`pageSize` 48).
- **Temporadas y episodios**: `getItemData` devuelve `episodeList`, pero `DetailScreen` no lo pinta
  ni hay selector de episodio. `playVodEp` está declarado en `config.json` y no se usa.
- **EPG**: sin guía de programación.
- **`getSlbInfo` y `getNextColumns`**: declarados en `config.json` pero el código no los llama. O se
  implementan, o se quitan para no confundir.

## 6. Verificación en aparatos

No hay tests ni integración continua, y sin backend no se puede recorrer la app de punta a punta.
Para dar por buena una versión hace falta:

- Un celular (vertical y horizontal) y una tablet.
- Una Android TV o un emulador con imagen de TV, para el D-pad, el foco y el rail.
- Un backend de pruebas con al menos una categoría en vivo y una de VOD.

## 7. Ajustes recomendados antes de publicar

- `android:usesCleartextTraffic="true"`: dejarlo solo si el CDN sirve HLS por HTTP. Con TLS, `false`.
- `isMinifyEnabled = false` y sin `shrinkResources`: activar R8 en release (el APK de depuración ronda
  los 21 MB).
- `versionCode` / `versionName`: subirlos en cada entrega.
- Play Store: icono 512x512 y banner de TV 1280x720 ya están en `store/`.
- `legacy-roku/`: el README lo menciona como archivado, pero no está en el repositorio.
