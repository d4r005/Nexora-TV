# Nexora TV

Cliente de streaming propio para **Android**: un solo APK que funciona en **Android TV, celular y tablet**,
con el diseño adaptándose a cada tamaño y orientación. El catálogo lo sirve tu backend; la app no trae
contenido ni credenciales de terceros.

## Requisitos

- Android Studio Hedgehog o superior (AGP 8.5.2, Gradle 8.7, JDK 17).
- `minSdk 23` (Android 6) / `targetSdk 34`.

## Compilar

```bash
# depuración
./gradlew assembleDebug
# APK firmado para distribuir
./gradlew assembleRelease
```

El APK de depuración queda en `app/build/outputs/apk/debug/app-debug.apk`.
Para TV se instala igual: `adb connect <ip-de-la-tv>:5555` y `adb install -r app-debug.apk`.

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

## Estructura

```
app/src/main/assets/config.json      configuracion del cliente (URL, rutas, columnas)
app/src/main/java/com/nexoratv/app/
  data/     AppConfig, ApiClient, Repository, Models, SessionStore
  ui/       AppRoot, AppViewModel, theme/ (colores + breakpoints), components/, screens/, player/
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
- [x] Layouts para TV, tablet y celular en ambas orientaciones
- [ ] Paginación incremental del VOD (hoy carga la primera página)
- [ ] Detalle con temporadas y episodios
- [ ] EPG

## Notas

- `android:usesCleartextTraffic="true"` está activo porque muchos servidores de streaming sirven HLS por
  HTTP. Si tu backend usa TLS, ponlo en `false` en el manifest.
- El código de Roku que sirvió de base para la interfaz quedó archivado en `legacy-roku/` por si quieres
  consultar la lógica original del proxy HLS y el manejo de subtítulos.

Ver `CONTRATO_API.md` para lo que debe exponer tu servidor.
