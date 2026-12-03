# Estado y pendientes

Actualizado el 3 de diciembre de 2026.

## Resuelto en esta pasada

| Tema | Estado |
|---|---|
| Backend | `server/` implementa todo `CONTRATO_API.md` con catálogo de demo y streams HLS públicos. |
| Paginación del VOD | El grid pide la siguiente página al acercarse al final. |
| Temporadas y episodios | La ficha agrupa por temporada y reproduce el episodio con `episodeNumberList`. |
| EPG | Opcional: si el backend expone `getEpg`, la ficha del canal muestra la programación y marca `AHORA`. |
| Operaciones muertas | Se quitaron `getSlbInfo` y `getNextColumns` de `config.json`; se agregó `epg`. |
| Firma de release | `signingConfigs` lee `keystore.properties`; `tools/generate_keystore.sh` crea la firma. |
| Release optimizado | R8 y reducción de recursos activos: ~3 MB frente a ~21 MB de debug. |
| targetSdk | 36 (Android 16), con AGP 8.13.2 y Gradle 8.13. Compila y empaqueta. |
| Edge-to-edge | `safeDrawingPadding` en la raíz: obligatorio desde `targetSdk 35`. |

Verificado en esta máquina: `assembleDebug` y `assembleRelease` (firmado con un keystore de prueba,
borrado después) terminan en verde, el APK declara `targetSdkVersion 36` y
`leanback-launchable-activity`, y todos los endpoints del servidor responden con la forma que espera
la app.

## Fuente M3U de TV en vivo (3 de diciembre de 2026)

La app no lee M3U; el servidor sí. `server/m3u.py` traduce listas M3U/M3U8 a las
categorías y canales del contrato, así que el APK no cambia.

| Tema | Estado |
|---|---|
| Lector de listas | `server/m3u.py`: `group-title` → categorías, `tvg-logo` → carátula, `playCode` estable por canal. |
| Arranque | `--m3u URL\|ruta` (repetible), `--m3u-ttl`, `--demo-live`. |
| Cabeceras | `#EXTVLCOPT` y `http-referrer`/`http-user-agent` del `#EXTINF`: el servidor reescribe la playlist y sirve los segmentos por `/hls`. |
| Duplicados y estabilidad | Canales repetidos entre listas se unen por URL; los ids no cambian al crecer la lista. |
| EPG | `server/xmltv.py`: parsea XMLTV (`--epg` o `x-tvg-url`), ventana de -6 h a +72 h, empareja por `tvg-id` ignorando `@SD` y el prefijo de país, prefiere títulos en español. |
| Pruebas | `server/test_m3u.py` (23 casos), `server/test_xmltv.py` (19 casos) y `tools/check_contract.py` ahora toma la primera categoría y el primer canal reales en vez de la columna 11 y `dep1`. |

Verificado con listas públicas reales: 2 420 canales en 28 categorías (mx + español,
178 duplicados descartados), contrato completo en verde y reproducción real de un canal
que exige `Referer` (master → variante → segmento MPEG-TS) a través del proxy.

Guía XMLTV verificada con una guía real de México (11 MB): 174 canales y 14 199
programas en ventana, parseo en 0.3 s, y 21 de 179 canales de la lista con programación
real (los que la guía cubre). Con una guía gzip de 37 MB: 1 217 canales, 46 746
programas, 1.2 s. Cobertura del 12 %: es lo que dan las guías gratuitas, no un fallo del
parser.

## Películas y series (3 de diciembre de 2026)

Las listas M3U no traen VOD: sus grupos `Movies` y `Series` son canales 24/7. El
catálogo bajo demanda se resuelve con otro origen, también del lado del servidor.

| Tema | Estado |
|---|---|
| Xtream Codes | `--xtream host usuario clave`: `get_vod_streams`, `get_series`, `get_series_info`. Películas, series y episodios con temporadas. |
| Internet Archive | `--vod-archive`: películas de dominio público (`feature_films`) y dibujos (`classic_cartoons`) para Infantil. Sin credenciales. |
| Ids | `m0.101` / `s0.55` / `e0.9001`: fuente incluida en el id, estables al agregar fuentes. |
| Reproducción | `/vod/<code>.m3u8` responde 302 al archivo real; sirve `Range`, así que el seek funciona. |
| Compatibilidad | Se elige mp4/mkv/webm antes que ogv, y se descartan AVI y MPEG2, que ExoPlayer no reproduce. |
| Series | Solo Xtream las tiene. Archive no, y el catálogo de demostración sigue cubriendo la pestaña cuando no hay fuentes. |
| Pruebas | `server/test_vod.py` (25 casos con panel Xtream y Archive simulados). `tools/check_contract.py` ahora resuelve ids reales de película y de serie. |

Verificado con datos reales: 48 películas de Archive con año y carátula, 8 de 8
resolviendo a un `.mp4` con `Range` (HTTP 206, cabecera `ftypisom`), Infantil con
dibujos, búsqueda por texto, y el flujo completo de Xtream (película, serie, episodio)
contra un panel simulado.

## Lo que sigue pendiente (y no se puede resolver desde el repo)

### 1. Apuntar a tu backend real

`config.json` sigue con la URL de ejemplo. Hay dos caminos:

1. **Servidor propio**: parte de `server/server.py`, cambia el catálogo por el tuyo, valida
   `userToken` y sirve el contenido por tu CDN. Después ajusta en `config.json`:
   `base`, `defaultPortal`, `columns` (`vivo`, `vodVod`, `animeVod`, `kidsVod`), `reauthCodes`,
   `liveUrl` / `vodUrl` y `streamHeaders`.
2. **API de tu proveedor**: si ya expone rutas tipo portal IPTV, apunta `base` ahí y ajusta los
   `columnId` reales. La app tolera variantes de nombres de campo, pero no un contrato distinto.

### 2. Contenido y derechos

Falta el contenido real y la licencia para redistribuirlo. Google Play rechaza apps de streaming sin
derechos, y la TV en vivo suele requerir acuerdo por territorio. Esto es una decisión tuya, no algo
que se resuelva con código.

### 3. Probar en aparatos

El build compila, pero nadie ha recorrido la app en un dispositivo. Antes de publicar:

- Celular vertical y horizontal, y tablet (barra inferior y rail).
- Android TV o emulador con imagen de TV: D-pad, foco, rail y reproductor.
- Un backend de pruebas con al menos una categoría en vivo y una de VOD.

### 4. Detalles de publicación

- `versionCode = 1` / `versionName = "1.0.0"`: subirlos en cada entrega.
- Generar el keystore definitivo y guardarlo fuera del repo. Si se pierde, no hay actualizaciones.
- Play Console: ficha, capturas, política de privacidad y declaración de contenido.
- `store/` ya tiene icono 512x512, banner de TV 1280x720 y feature graphic 1024x500.
- `usesCleartextTraffic="true"`: dejarlo solo si el CDN sirve HTTP. Con HTTPS, `false`.
- `legacy-roku/`: el README lo menciona como archivado, pero no está en el repositorio.
