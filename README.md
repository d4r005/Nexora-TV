# TuApp para Roku

Cliente de streaming (TV en vivo + VOD) para Roku, listo para apuntar a **tu propio backend**.
Base: el código de UI, reproductor y navegación del repo `markbn15/XTVR`, con la capa de datos
reescrita para que no dependa de ningún portal de terceros.

## Qué se conservó del repo original

- Interfaz completa: rail de navegación, grid de canales, paneles de categorías, detalle de VOD,
  temporadas/episodios, búsqueda, historial, ajustes.
- Reproductor: OSD, avance/retroceso de 15 s, subtítulos SRT con caché, selección de audio,
  detección de códecs por hardware, recuperación ante errores de stream.
- `ManifestProxy`: servidor local que reescribe el `.m3u8` del vivo para estabilizar el buffer.
- Control parental con PIN de 4 dígitos (SHA-256 + sal, bloqueo por intentos).
- Detección de hardware (`roDeviceInfo`) para avisar cuando un título no es reproducible.
- Pantalla de diagnóstico (5 pulsaciones de la tecla `*`).

## Qué se eliminó (y por qué)

| Eliminado | Motivo |
|---|---|
| `rsc/4d91.dat` (blob 3DES) | Contenía el backend, una `key` y un `snSecret` de un servicio ajeno |
| Descifrado 3DES (`v4a01`–`v4a05`) | Ya no hay blob que descifrar |
| `snToken` / `active` | Era el alta anónima contra el portal de terceros |
| Identidad falsa (`com.android.msandroid`, `Pixel 3`, `Ranger/4.9.4`, MAC fija) | La app ya se identifica como lo que es: un cliente Roku |
| `q9()` y nombres ofuscados | El acceso a red ahora es legible (`Api_Config`, `Api_LoginTask`, `Api_Parse`) |
| `64be0.brs` | Código muerto |
| `app.zip` duplicado, `.gradle`, `gradlew`, `js-yaml (1)`, `usuarios.json` | Basura del repo original |

## Cómo se configura

Todo vive en **`config.json`** (en la raíz del paquete, sin cifrar y editable):

```json
{
  "base": "https://api.tudominio.com/v1",
  "appId": "com.tudominio.tuapp",
  "appVersion": "1.0.0",
  "authPath": "/auth/device",
  "liveUrl": "https://{{host}}/live/{{code}}.m3u8",
  "vodUrl": "https://{{host}}/vod/{{code}}.ts",
  "adultCategories": ["adultos", "xxx", "18+"],
  "columns": { "vivo": 1, "vodVod": 2, "animeVod": 3, "kidsVod": 4 },
  "ops": { "...": "una entrada por endpoint" }
}
```

`{{...}}` se rellena con `Api_Values()`: datos de sesión (`userId`, `userToken`, `portalCode`)
y datos reales del equipo (`model`, `device`, `osBuild`, `deviceId`).

## Cómo se prueba

1. Activa el modo desarrollador en el Roku (Ajustes → Sistema → Modo desarrollador).
2. Genera el ZIP con el `manifest` en la raíz:
   `cd xtvr-clean && zip -r ../tuapp-roku.zip . -x '.*'`
3. Súbelo en `http://<ip-del-roku>` → Development Application Installer.
4. Para depurar: `telnet <ip-del-roku> 8085` muestra `print` y errores en vivo.

## Estado

- [x] Arranque, alta de dispositivo y sesión persistente
- [x] Catálogo en vivo y VOD contra la API propia
- [x] Reproductor con proxy HLS, subtítulos y recuperación
- [x] Control parental y ajustes
- [ ] EPG / guía de programación (el original tampoco la tenía)
- [ ] Búsqueda de personas (la UI ya existe, falta endpoint)
- [ ] Multi-perfil

Ver `CONTRATO_API.md` para lo que debe exponer tu servidor.
