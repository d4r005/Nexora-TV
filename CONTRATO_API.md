# Contrato de API

Lo que tu servidor tiene que exponer para que la app funcione. Hay una implementación de
referencia en [`server/`](server/README.md) que cumple todo esto y sirve para probar la app hoy
mismo: `python3 server/server.py --port 8099`. Todos los endpoints son `POST`
con `Content-Type: application/json` y responden:

```json
{ "code": 0, "data": { } }
```

`code` distinto de `0` (o de `200`) se trata como error. Los códigos listados en
`reauthCodes` de `config.json` invalidan la sesión y la app vuelve a pedir el alta sola.
`data` puede venir como objeto o como string JSON; la app acepta ambas.

---

## 1. Alta del dispositivo (obligatorio)

`POST {base}{authPath}` → por defecto `/auth/device`

```json
{ "deviceId": "abc123", "appId": "com.tudominio.tuapp", "appVersion": "1.0.0",
  "model": "Roku Ultra", "os": "12.5.0.4176" }
```

Respuesta:

```json
{ "code": 0, "data": { "userId": "u_123", "userToken": "tok_abc", "portalCode": "principal" } }
```

La app guarda `userId`, `userToken` y `portalCode` en el almacenamiento local del aparato.
No hay usuario ni contraseña: es un alta anónima por equipo. `deviceId` es el `ANDROID_ID`
del dispositivo, así que el mismo equipo conserva su identidad si se reinstala.

---

## 2. Categorías

`POST {base}/v3/getColumnContents`

```json
{ "columnId": 1, "portalCode": "principal", "userId": "u_123", "userToken": "tok_abc",
  "pageNum": 1, "pageSize": 100 }
```

Respuesta (se acepta `childColumnList` o `list`):

```json
{ "code": 0, "data": { "childColumnList": [
  { "columnId": 11, "name": "Deportes", "adult": false }
] } }
```

Campos que la UI lee de cada categoría: `columnId` o `id`, `name`, `adult` / `isAdult` / `rating`.

---

## 3. Canales en vivo de una categoría

`POST {base}/v6/getLiveData`

```json
{ "columnId": 11, "portalCode": "principal", "userId": "u_123", "userToken": "tok_abc",
  "pageNum": 1, "pageSize": 3000 }
```

Respuesta (se acepta `channelList`, `liveList` o `list`):

```json
{ "code": 0, "data": { "channelList": [
  { "id": "c_1", "channelCode": "espn", "name": "ESPN",
    "showIconUrl": "https://cdn.../espn.png",
    "isLock": false, "restricted": "0",
    "playCode": "espn_hd" }
] } }
```

Mínimo por canal: identificador (`id` o `channelCode`), `name`, imagen (`showIconUrl`,
`posterUrl`, `poster`, `image` o `posterList[].fileUrl`) y `playCode` para pedir el stream.

---

## 4. Catálogo VOD (películas, series, infantil, anime)

`POST {base}/v3/filterByContent`

```json
{ "columnId": 2, "pageNum": 1, "pageSize": 48, "tags": "Acción",
  "portalCode": "principal", "userId": "u_123", "userToken": "tok_abc" }
```

Respuesta:

```json
{ "code": 0, "data": { "recommendList": [
  { "assetList": [
    { "contentId": "m_1", "name": "Título", "posterUrl": "https://cdn.../p.jpg",
      "year": "2024", "score": "7.8", "videoCodec": "hevc",
      "isLock": false, "restricted": "0" }
  ] }
] } }
```

La app aplana todos los `assetList` de todos los `recommendList` en un solo grid.
`videoCodec` se muestra como etiqueta en la tarjeta.

El campo `tags` distingue las secciones: la app envía `movie`, `series`, `kids` o `anime`
según la pestaña. Si tu backend no filtra por `tags`, devuelve todo y la app lo muestra igual.

---

## 5. Detalle de un título / episodios

`POST {base}/v4/getItemData`

```json
{ "contentId": "m_1", "start": 0, "end": 50, "rows": 10, "type": "0",
  "portalCode": "principal", "userId": "u_123", "userToken": "tok_abc" }
```

Para una serie, devuelve las temporadas y episodios en `episodeList`:

```json
{ "code": 0, "data": {
  "contentId": "s_1", "name": "Estacion Nexora", "posterUrl": "https://cdn.../s1.jpg",
  "episodeList": [
    { "seasonNum": 1, "episodeNum": 1, "contentId": "s_1_e1_1", "name": "Capitulo 1", "duration": 2400 }
  ]
} }
```

La app agrupa por `seasonNum`, muestra el selector de temporada y reproduce el episodio elegido con
`episodeNumberList` (ver punto 6). Si no hay `episodeList` la ficha se muestra como película.

---

## 6. Reproducir VOD

`POST {base}/v10/startPlayVOD` para películas y para episodios (con `seriesContentId` y
`episodeNumberList`).

```json
{ "contentId": "m_1", "columnId": 2, "episodeNumberList": [], "startTime": 0, "type": "1",
  "portalCode": "principal", "userId": "u_123", "userToken": "tok_abc" }
```

Para un episodio, `contentId` es el del episodio y se agrega la serie y el número:

```json
{ "contentId": "s_1_e1_2", "seriesContentId": "s_1", "episodeNumberList": [2], "columnId": 2,
  "startTime": 0, "type": "1", "portalCode": "principal", "userId": "u_123", "userToken": "tok_abc" }
```

Respuesta:

```json
{ "code": 0, "data": {
  "mediaCode": "m_1_hd",
  "duration": 5400,
  "subtitleList": [ { "lang": "es", "url": "https://cdn.../sub.srt" } ],
  "cdn_list": [ { "tag": "vod", "cdn_type": "4", "main_addr": "https://cdn1.tudominio.com",
                  "url_list": [ { "url": "https://cdn1.tudominio.com/auth/token" } ] } ]
} }
```

---

## 7. Reproducir TV en vivo

`POST {base}/v4/startPlayLive`

```json
{ "playCode": "espn_hd", "portalCode": "principal", "userId": "u_123", "userToken": "tok_abc" }
```

Respuesta:

```json
{ "code": 0, "data": {
  "playCode": "espn_hd",
  "license": "lic_xyz",
  "cdn_list": [ { "tag": "live", "cdn_type": "4", "main_addr": "https://edge1.tudominio.com",
                  "url_list": [ { "url": "https://edge1.tudominio.com/auth/token" } ] } ]
} }
```

Con eso la app arma la URL con la plantilla `liveUrl` de `config.json`
(`{{origin}}/live/{{code}}.m3u8`) y la entrega a ExoPlayer, que ya maneja HLS de forma nativa (no
hace falta el proxy local que usaba Roku). `Content-Auth` y `Content-License` se envían como
cabeceras al CDN.

Marcadores disponibles en las plantillas:

| Marcador | Valor |
|---|---|
| `{{origin}}` | `main_addr` completo, con su esquema (`http://` o `https://`). Si el CDN no manda esquema se asume `https`. |
| `{{host}}` | Solo el host de `main_addr`, sin esquema. |
| `{{code}}` | `playCode` / `mediaCode` del título o canal. |

Usa `{{origin}}` si quieres que un backend de pruebas por HTTP funcione sin recompilar.

---

## 8. Búsqueda

`POST {base}/searchResourceOrPerson`

```json
{ "keyword": "matrix", "pageNum": 1, "pageSize": 48,
  "portalCode": "principal", "userId": "u_123", "userToken": "tok_abc" }
```

Misma forma que `filterByContent` (`recommendList[].assetList[]`).

---

## 9. Paginación del catálogo (obligatoria si hay más de una página)

`filterByContent` recibe `pageNum` y `pageSize`. La app pide la página 1 y sigue pidiendo mientras
la respuesta traiga `pageSize` elementos. Si tu backend devuelve menos de `pageSize`, la app asume
que no hay más y deja de pedir.

```json
{ "columnId": 2, "pageNum": 2, "pageSize": 48, "tags": "movie",
  "portalCode": "principal", "userId": "u_123", "userToken": "tok_abc" }
```

Opcional: incluir `total` en `data` no es necesario, la app se guía por el tamaño de la página.

---

## 10. Guía de programación (EPG, opcional)

`POST {base}/getEpg`

```json
{ "channelCode": "dep1", "portalCode": "principal", "userId": "u_123", "userToken": "tok_abc" }
```

Respuesta:

```json
{ "code": 0, "data": {
  "channelCode": "dep1",
  "programList": [
    { "name": "Prime time", "description": "Resumen del dia",
      "startTime": 1796319000, "endTime": 1796320800 }
  ]
} }
```

`startTime` y `endTime` aceptan epoch en segundos o en milisegundos. La app ordena por hora de
inicio, marca el programa en curso como `AHORA` y muestra la lista en la ficha del canal. Si tu
servidor no tiene EPG, borra la operación `epg` de `config.json` y la sección no aparece.

---

## 11. Listas M3U (opcional, y del lado del servidor)

La app **no** descarga ni parsea listas M3U: solo habla los endpoints de arriba. Si tu
contenido en vivo viene de listas M3U/M3U8, el que las traduce es el backend, y el APK
no cambia.

La implementación de referencia ya lo hace (`server/m3u.py`, ver
[`server/README.md`](server/README.md#listas-m3u-como-fuente-de-tv-en-vivo)):

```bash
python3 server/server.py --port 8099 --m3u ./lista.m3u
```

Correspondencia que conviene respetar si lo implementas por tu cuenta:

| M3U | Contrato |
|---|---|
| `group-title` | categoría en `getColumnContents` (`columnId` estable por nombre) |
| nombre del `#EXTINF` / `tvg-name` | `name` |
| `tvg-logo` | `showIconUrl` |
| canal | `playCode` estable, usado por `startPlayLive` y `/live/<code>.m3u8` |

Si el canal necesita `Referer` o `User-Agent` para abrir, el `302` no alcanza: hay que
servir la playlist y los segmentos por el backend con esas cabeceras. La app sigue igual,
porque ExoPlayer resuelve las rutas relativas contra la URL que le diste.

La guía XMLTV (`x-tvg-url`) tampoco es parte del contrato, pero si la tienes el
servidor de referencia ya la usa: `--epg guia.xml` (o el `x-tvg-url` de la lista) y
`getEpg` devuelve la programación real. Si no hay guía, devuelve `programList` vacío y
la app simplemente no muestra programación. Ver
[`server/README.md`](server/README.md#guía-de-programación-xmltv).

## 12. Origen del VOD (películas y series)

Igual que con la TV en vivo, la app no sabe de dónde sale el catálogo: solo llama
`filterByContent`, `getItemData` y `startPlayVOD`. El servidor de referencia ya puede
alimentarlo desde dos fuentes:

```bash
python3 server/server.py --xtream host:8080 usuario clave   # panel con VOD
python3 server/server.py --vod-archive                      # Internet Archive
```

Un detalle que confunde: **una lista M3U no trae VOD**. Los grupos `Movies` o `Series`
de una lista son canales 24/7 que pasan cine, no un catálogo bajo demanda. Si tu
proveedor tiene películas y series, lo normal es que también tenga el API Xtream
Codes (`player_api.php`), y de ahí sí salen películas, series y episodios.

Lo que hay que respetar si lo implementas por tu cuenta:

- `contentId` estable y único para película, serie y episodio.
- En `getItemData` de una serie, `episodeList` con `seasonNum`, `episodeNum`,
  `contentId` y `duration` en segundos; si no hay `episodeList`, la app la trata como
  película.
- `startPlayVOD` recibe el `contentId` del episodio en `playVodEp` (con
  `seriesContentId` y `episodeNumberList`), así que cada episodio necesita su propio id.
- El `302` a un `.mp4` con soporte de `Range` es suficiente para que el reproductor
  haga seek; no hace falta empaquetar en HLS.

Ver [`server/README.md`](server/README.md#películas-y-series-vod).

## Notas de implementación

- **CORS no aplica**: Android hace las peticiones nativas, no desde un navegador.
- **TLS**: usa un certificado válido; si sirves por HTTP la app lo permite, pero no es recomendable.
- **Configuración por cliente**: la URL base se puede cambiar desde la app sin recompilar.
- **Cabeceras de stream**: `streamHeaders` en `config.json` se envían al CDN de video
  (`Content-Auth` y `Content-License` los agrega la app automáticamente).
- **Plantillas con valores crudos**: en `config.json`, `{{clave}}` inserta el valor escapado como
  string JSON y `{{#clave}}` lo inserta tal cual (para arreglos u objetos ya armados, como
  `episodeNumberList`).
- **Idempotencia del alta**: si el mismo `deviceId` vuelve a pedir alta, conviene devolver
  el mismo `userId` en lugar de crear cuentas nuevas.
