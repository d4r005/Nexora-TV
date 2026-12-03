# Servidor de referencia

Implementación mínima de [`CONTRATO_API.md`](../CONTRATO_API.md) para probar la app de punta a
punta: alta de dispositivo, categorías, TV en vivo, catálogo VOD con paginación, episodios,
búsqueda, EPG y reproducción.

Sin dependencias: solo la biblioteca estándar de Python 3.8 o superior.

```bash
python3 server/server.py --port 8099
```

En la app, en la pantalla inicial, escribe:

```
http://<ip-de-tu-equipo>:8099/v1
```

El teléfono o la TV tienen que estar en la misma red. La app acepta HTTP porque el manifest trae
`android:usesCleartextTraffic="true"`; si publicas, sirve el backend por HTTPS.

También se puede levantar con Docker:

```bash
docker build -t nexora-demo server/
docker run -p 8099:8099 nexora-demo
```

## Qué trae

- 5 categorías en vivo (Deportes, Noticias, Cine, Música, Infantil) y 10 canales, o
  las categorías y canales de tus listas M3U si arrancas con `--m3u`.
- 14 títulos de catálogo repartidos en películas, series, infantil y anime, más un título marcado
  como adulto para probar el PIN.
- 2 series con temporadas y episodios (`s_1` con 6, `s_2` con 4).
- EPG de ejemplo con bloques de 30 minutos alrededor de la hora actual.
- Paginación real en `filterByContent` (respeta `pageNum` y `pageSize`).

## Listas M3U como fuente de TV en vivo

La app no lee M3U: lee el contrato. El servidor sí puede alimentarse de listas
M3U/M3U8 y traducirlas a categorías y canales, así que **el APK no cambia ni se
recompila**.

```bash
# una lista, desde archivo local o desde URL
python3 server/server.py --port 8099 --m3u ./lista.m3u

# varias listas a la vez (se unen y se quitan duplicados por URL)
python3 server/server.py --port 8099 \
  --m3u https://ejemplo.com/mexico.m3u \
  --m3u https://ejemplo.com/deportes.m3u

# cada cuánto se vuelve a leer la lista (por defecto 1800 s)
python3 server/server.py --port 8099 --m3u ./lista.m3u --m3u-ttl 600

# conservar además los canales de demostración
python3 server/server.py --port 8099 --m3u ./lista.m3u --demo-live
```

Cómo se traduce:

| En la lista M3U | En el contrato |
|---|---|
| `group-title` (primer grupo si hay varios) | categoría (`columnId` estable por nombre) |
| `tvg-name` o el nombre del `#EXTINF` | `name` |
| `tvg-logo` | `showIconUrl` |
| `tvg-id` sin el sufijo `@SD` + huella de la URL | `playCode` / `channelCode` |
| URL del canal | destino de `/live/<code>.m3u8` |
| `#EXTVLCOPT:http-referrer` / `http-user-agent`, `http-referrer="..."` en el `#EXTINF`, o `url|User-Agent=...` | cabeceras con las que el servidor pide el stream |

Detalles que importan:

- **Códigos estables**: el `playCode` sale del nombre y de una huella de la URL, no
  del orden de la lista. Un canal no cambia de código cuando la lista crece, y dos
  canales con el mismo nombre en listas distintas no chocan.
- **Categorías estables**: el `columnId` se deriva del nombre del grupo, así que
  agregar categorías nuevas no renombra las que ya existían.
- **Duplicados**: dos listas con la misma URL de canal quedan en una sola entrada.
- **Adultos**: los grupos con `xxx`, `adult`, `18+`, `porno`, etc. se marcan
  `adult: true` y la app los bloquea con el PIN parental.
- **Cabeceras**: si el canal necesita `Referer` o `User-Agent`, el servidor
  reescribe la playlist HLS y sirve los segmentos por `/hls`, porque un `302` no
  puede cambiar las cabeceras que manda el reproductor. Si no necesita cabeceras,
  responde `302` directo al origen (menos carga para el servidor).
- **Guía**: `x-tvg-url` del encabezado se reporta en `/health`. El servidor todavía
  no parsea XMLTV, así que un canal de lista M3U devuelve `programList: []` en vez
  de programas inventados.
- **Lista caída**: si un refresco falla, se conserva el catálogo anterior y el error
  queda visible en `/health`.

El estado de las listas se ve en `GET /health`:

```json
{ "status": "ok", "m3u": { "enabled": true, "channels": 2420, "groups": 28,
  "tvg_urls": ["https://epg.ejemplo.com/guia.xml.gz"], "error": "",
  "sources": [{ "source": "./lista.m3u", "ok": true, "channels": 2420, "error": "" }] } }
```

Pruebas del cargador:

```bash
python3 server/test_m3u.py
```

## Streams de demostración

Los canales y títulos apuntan a playlists HLS públicas (Mux, Apple, Unified Streaming) mediante un
`302` desde `/live/<code>.m3u8` y `/vod/<code>.m3u8`. Son solo para probar el reproductor: no son
contenido de Nexora TV ni tienen relación con la app.

## Endpoints

| Método | Ruta | Uso |
|---|---|---|
| GET | `/health` | Estado del servidor |
| POST | `/v1/auth/device` | Alta anónima por equipo |
| POST | `/v1/v3/getColumnContents` | Categorías en vivo (`columnId: 1`) |
| POST | `/v1/v6/getLiveData` | Canales de una categoría |
| POST | `/v1/v3/filterByContent` | Catálogo VOD con `tags` y paginación |
| POST | `/v1/v4/getItemData` | Ficha y `episodeList` |
| POST | `/v1/v10/startPlayVOD` | Stream de película o episodio |
| POST | `/v1/v4/startPlayLive` | Stream de canal |
| POST | `/v1/searchResourceOrPerson` | Búsqueda |
| POST | `/v1/getEpg` | Guía de programación (extensión) |
| GET | `/live/<code>.m3u8` | Stream del canal: `302` al origen, o proxy si necesita cabeceras |
| GET | `/vod/<code>.m3u8` | Redirección al stream de demo |
| GET | `/hls?c=<code>&u=<url>` | Proxy de playlist y segmentos para canales con cabeceras |

## Llevarlo a producción

Este servidor es una referencia, no un backend de producción: no valida tokens, no tiene base de
datos, no limita tasa y devuelve contenido de ejemplo en memoria. Para un despliegue real hay que
cambiar el catálogo por el tuyo, validar `userToken`, servir el contenido por tu CDN y usar HTTPS.
