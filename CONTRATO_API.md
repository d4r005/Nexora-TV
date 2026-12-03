# Contrato de API

Lo que tu servidor tiene que exponer para que la app funcione. Todos los endpoints son `POST`
con `Content-Type: application/json` y responden:

```json
{ "code": 0, "data": { } }
```

`code` distinto de `0` (o de `200`) se trata como error. Los códigos listados en
`reauthCodes` de `config.json` invalidan la sesión y la app vuelve a pedir el alta sola.
`data` puede venir como objeto o como string JSON; la app acepta ambas.

---

## 1. Alta del dispositivo

`POST {base}{authPath}` → por defecto `/auth/device`

```json
{ "deviceId": "abc123", "appId": "com.tudominio.tuapp", "appVersion": "1.0.0",
  "model": "Roku Ultra", "os": "12.5.0.4176" }
```

Respuesta:

```json
{ "code": 0, "data": { "userId": "u_123", "userToken": "tok_abc", "portalCode": "principal" } }
```

La app guarda `userId`, `userToken`, `portalCode` y un `drmId` local en el registro del
dispositivo. No hay usuario ni contraseña: es un alta anónima por equipo, igual que en el
original, pero contra tu servidor.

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
`videoCodec` se usa para avisar si el Roku no puede reproducir el título.

---

## 5. Detalle de un título / episodios

`POST {base}/v4/getItemData`

```json
{ "contentId": "m_1", "start": 0, "end": 50, "rows": 10, "type": "0",
  "portalCode": "principal", "userId": "u_123", "userToken": "tok_abc" }
```

Para una serie, devuelve las temporadas y episodios en el mismo formato que espera
`BuildVodSeasons()` (`episodeList` con `seasonNum`, `episodeNum`, `contentId`, `name`).

---

## 6. Reproducir VOD

`POST {base}/v10/startPlayVOD` (y `/v10/startPlayVOD` con `episodeNumberList` para episodios)

```json
{ "contentId": "m_1", "columnId": 2, "episodeNumberList": [1], "startTime": 0, "type": "1",
  "portalCode": "principal", "userId": "u_123", "userToken": "tok_abc" }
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

Con eso la app arma `liveUrl` (`https://{{host}}/live/{{code}}.m3u8`), lo pasa por
`ManifestProxy` en `127.0.0.1:8888` y lo entrega al reproductor.

---

## 8. Búsqueda

`POST {base}/searchResourceOrPerson`

```json
{ "keyword": "matrix", "pageNum": 1, "pageSize": 48,
  "portalCode": "principal", "userId": "u_123", "userToken": "tok_abc" }
```

Misma forma que `filterByContent` (`recommendList[].assetList[]`).

---

## Notas de implementación

- **CORS no aplica**: Roku hace las peticiones nativas, no desde un navegador.
- **TLS**: la app ya carga `common:/certs/ca-bundle.crt`; usa un certificado válido.
- **Cabeceras de stream**: `streamHeaders` en `config.json` se envían al CDN de video
  (`Content-Auth` y `Content-License` los agrega la app automáticamente).
- **Idempotencia del alta**: si el mismo `deviceId` vuelve a pedir alta, conviene devolver
  el mismo `userId` en lugar de crear cuentas nuevas.
