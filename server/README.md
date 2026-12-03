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
- **Guía**: si la lista declara `x-tvg-url`, el servidor baja esa guía XMLTV y la usa
  para `getEpg`. Ver [Guía de programación](#guía-de-programación-xmltv).
- **Lista caída**: si un refresco falla, se conserva el catálogo anterior y el error
  queda visible en `/health`.

El estado de las listas se ve en `GET /health`:

```json
{ "status": "ok", "m3u": { "enabled": true, "channels": 2420, "groups": 28,
  "tvg_urls": ["https://epg.ejemplo.com/guia.xml.gz"], "error": "",
  "sources": [{ "source": "./lista.m3u", "ok": true, "channels": 2420, "error": "" }] } }
```

Pruebas del cargador y de la guía:

```bash
python3 server/test_m3u.py
python3 server/test_xmltv.py
python3 server/test_vod.py
```

## Guía de programación (XMLTV)

`getEpg` responde con la programación real del canal si hay una guía XMLTV. La fuente
sale del `x-tvg-url` del encabezado de la lista M3U, o se fuerza con `--epg`:

```bash
# usa el x-tvg-url que declare la lista
python3 server/server.py --port 8099 --m3u ./lista.m3u

# guía propia (manda sobre el x-tvg-url), .xml o .xml.gz
python3 server/server.py --port 8099 --m3u ./lista.m3u --epg ./guia.xml

# varias guías y refresco cada hora
python3 server/server.py --port 8099 --m3u ./lista.m3u \
  --epg https://ejemplo.com/mx.xml --epg https://ejemplo.com/us.xml.gz --epg-ttl 3600
```

Cómo funciona:

- **Ventana acotada**: solo se guarda de 6 h atrás a 72 h adelante. Una guía de 37 MB
  queda en ~47 000 programas en vez de semanas enteras, y el parseo tarda ~1 s.
- **Emparejado de canales**: primero por `tvg-id` exacto, después ignorando el sufijo
  de calidad (`ADN40.mx@SD` = `adn40.mx`) y el prefijo de país (`MX - adn40`), y al
  final por nombre visible. Si el canal no está en la guía devuelve `programList: []`,
  nunca programas inventados.
- **Idioma**: si el programa trae `<title lang="en">` y `<title lang="es">`, se queda
  el español.
- **Formato de salida**: `name`, `description`, `startTime` y `endTime` en epoch de
  segundos, ordenados por hora de inicio, que es lo que la app ya pinta y marca como
  `AHORA`.
- **Sin guía**: si quitas `--epg` y la lista no trae `x-tvg-url`, `getEpg` devuelve
  lista vacía y la app no muestra la sección.

La guía se carga en segundo plano al arrancar, así que el servidor responde de
inmediato. Su estado se ve en `/health`:

```json
{ "epg": { "enabled": true, "channels": 174, "programs": 14199,
  "window": { "back_hours": 6, "ahead_hours": 72 }, "error": "" } }
```

Ojo: las guías gratuitas no cubren todos los canales. Con una guía de México y una
lista de México, la cobertura típica ronda el 12 % de los canales (los grandes), no el
100 %. Los canales sin guía simplemente no muestran programación.

Pruebas de la guía:

```bash
python3 server/test_xmltv.py
```

## Películas y series (VOD)

Ojo con una confusión común: las listas M3U **no** traen VOD. Los grupos llamados
`Movies` o `Series` son canales 24/7 que transmiten cine y series, no un catálogo
bajo demanda. El VOD vive en otro lado:

```bash
# panel IPTV con VOD (Xtream Codes): peliculas, series y episodios
python3 server/server.py --port 8099 --xtream host:8080 usuario clave

# peliculas de dominio publico de Internet Archive, sin credenciales
python3 server/server.py --port 8099 --vod-archive

# las dos fuentes a la vez, con TV en vivo y guia
python3 server/server.py --port 8099 --m3u ./lista.m3u \
  --xtream host:8080 usuario clave --vod-archive

# cada cuanto se refresca el catalogo (por defecto 600 s)
python3 server/server.py --port 8099 --xtream host:8080 usuario clave --vod-ttl 900
```

Qué da cada fuente:

| Fuente | Películas | Series | Episodios | Credenciales |
|---|---|---|---|---|
| Xtream Codes (`--xtream`) | sí | sí | sí, con temporadas | usuario y clave del panel |
| Internet Archive (`--vod-archive`) | sí, dominio público | no | no | ninguna |

**Xtream Codes** es el API (`player_api.php`) que expone cualquier panel IPTV que
tenga VOD. Se usan `get_vod_streams`, `get_series` y `get_series_info`, y los
streams salen de las rutas estándar del panel:

```
{host}/movie/{usuario}/{clave}/{stream_id}.{ext}
{host}/series/{usuario}/{clave}/{episode_id}.{ext}
```

Las credenciales se validan al primer uso (el panel solo manda `user_info` en la
llamada base) y quedan en el servidor, nunca en el APK.

**Internet Archive** es la opción legal sin credenciales: películas de dominio
público de la colección `feature_films` y dibujos de `classic_cartoons` para
Infantil. Se piden solo items con un archivo de video real y se elige el de
contenedor más compatible (mp4/mkv/webm antes que ogv), porque el reproductor de
Android no reproduce AVI ni MPEG2.

Cómo se traduce al contrato:

| Pestaña de la app | `columnId` | `tags` | Qué se sirve |
|---|---|---|---|
| Películas | 2 | `movie` | catálogo de películas |
| Series | 2 | `series` | series con `episodeList` por temporada |
| Infantil | 3 | `kids` | categorías infantiles / `classic_cartoons` |
| Anime | 4 | `anime` | categorías de anime (solo Xtream) |

Los ids son estables y llevan la fuente adentro: `m0.101` es la película 101 de la
primera fuente, `s0.55` la serie 55 y `e0.9001` su episodio. Así `getItemData`,
`startPlayVOD` y `/vod/<code>.m3u8` resuelven sin ambigüedad, y agregar una fuente
nueva no renombra lo que ya existía.

`/vod/<code>.m3u8` responde `302` al archivo real. Si algún día una fuente exige
cabeceras, el servidor reescribe la playlist y sirve los segmentos por `/hls`, igual
que con la TV en vivo.

Estado en `/health`:

```json
{ "vod": { "enabled": true, "sources": [
  { "kind": "xtream", "base": "http://host:8080", "movies": 1200, "series": 340, "error": "" },
  { "kind": "archive", "collections": {"movie": "feature_films", "kids": "classic_cartoons"}, "error": "" } ] } }
```

Pruebas del catálogo:

```bash
python3 server/test_vod.py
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
