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

- 5 categorías en vivo (Deportes, Noticias, Cine, Música, Infantil) y 10 canales.
- 14 títulos de catálogo repartidos en películas, series, infantil y anime, más un título marcado
  como adulto para probar el PIN.
- 2 series con temporadas y episodios (`s_1` con 6, `s_2` con 4).
- EPG de ejemplo con bloques de 30 minutos alrededor de la hora actual.
- Paginación real en `filterByContent` (respeta `pageNum` y `pageSize`).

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
| GET | `/live/<code>.m3u8` | Redirección al stream de demo |
| GET | `/vod/<code>.m3u8` | Redirección al stream de demo |

## Llevarlo a producción

Este servidor es una referencia, no un backend de producción: no valida tokens, no tiene base de
datos, no limita tasa y devuelve contenido de ejemplo en memoria. Para un despliegue real hay que
cambiar el catálogo por el tuyo, validar `userToken`, servir el contenido por tu CDN y usar HTTPS.
