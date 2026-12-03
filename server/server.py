#!/usr/bin/env python3
"""
Servidor de referencia para Nexora TV.

Implementa CONTRATO_API.md sin dependencias externas (solo la biblioteca estandar
de Python 3.8+), con un catalogo de demostracion y streams HLS publicos. Sirve
para probar la app de punta a punta: alta de dispositivo, categorias, canales en
vivo, catalogo VOD, episodios, busqueda, EPG y reproduccion.

Uso:
    python3 server/server.py --port 8099
    # en la app, pantalla inicial: http://<ip-de-tu-pc>:8099/v1

Los streams de demostracion son publicos y NO son contenido de Nexora TV.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import time
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urljoin, urlparse

import m3u
import vod
import xmltv

PORTAL = "principal"

# Listas M3U cargadas con --m3u. Si hay alguna, manda sobre los canales demo.
LIBRARY = m3u.Library([])

# Guia XMLTV (opcional): sale de --epg o del x-tvg-url de la lista.
GUIDE = xmltv.Guide([])

# Catalogo VOD (peliculas y series): --xtream y/o --vod-archive.
CATALOG = vod.Library([])

# Hosts a los que el proxy de HLS puede pedir, por canal. Se llena al leer cada
# playlist y evita que el endpoint sirva de proxy abierto.
PROXY_HOSTS = {}
MAX_PROXY_HOSTS = 64
PROXY_LIMIT = 4 * 1024 * 1024
DEMO_LIVE = True
DEFAULT_UA = "NexoraTV-M3U/1.0"
_URI_ATTR_RE = re.compile(r'URI="([^"]+)"')

# --------------------------------------------------------------------- streams
# Playlists HLS publicas, usadas solo como relleno para la demo.
DEMO_HLS = [
    "https://test-streams.mux.dev/x36xhzz/x36xhzz.m3u8",
    "https://devstreaming-cdn.apple.com/videos/streaming/examples/img_bipbop_adv_example_ts/master.m3u8",
    "https://demo.unified-streaming.com/k8s/features/stable/video/tears-of-steel/tears-of-steel.ism/.m3u8",
    "https://test-streams.mux.dev/pts_shift/master.m3u8",
    "https://bitdash-a.akamaihd.net/content/sintel/hls/playlist.m3u8",
]

POSTER = "https://picsum.photos/seed/{}/300/450"
ICON = "https://picsum.photos/seed/{}/320/180"

# ---------------------------------------------------------------------- catalogo

LIVE_COLUMNS = [
    (11, "Deportes"),
    (12, "Noticias"),
    (13, "Cine"),
    (14, "Musica"),
    (15, "Infantil"),
]

LIVE_CHANNELS = [
    # (columnId, channelCode, nombre, stream idx)
    (11, "dep1", "Nexora Deportes", 0),
    (11, "dep2", "Nexora Futbol", 1),
    (11, "dep3", "Nexora Motor", 2),
    (12, "news1", "Nexora 24", 3),
    (12, "news2", "Nexora Noticias", 4),
    (13, "cine1", "Nexora Cine", 0),
    (13, "cine2", "Nexora Clasicos", 1),
    (14, "mus1", "Nexora Music", 2),
    (15, "kids1", "Nexora Kids", 3),
    (15, "kids2", "Nexora Junior", 4),
]

VOD = [
    # contentId, nombre, tags, anio, codec, columnId, adulto
    ("m_1", "El Ultimo Horizonte", "movie", "2024", "hevc", 2, False),
    ("m_2", "Noche en la Ciudad", "movie", "2023", "h264", 2, False),
    ("m_3", "Ruta al Sur", "movie", "2022", "hevc", 2, False),
    ("m_4", "Silencio de Mar", "movie", "2021", "h264", 2, False),
    ("m_5", "Sombras del Norte", "movie", "2020", "hevc", 2, False),
    ("m_6", "La Casa de Cristal", "movie", "2019", "h264", 2, False),
    ("s_1", "Estacion Nexora", "series", "2025", "hevc", 2, False),
    ("s_2", "Distrito 44", "series", "2024", "h264", 2, False),
    ("k_1", "Aventuras de Pipa", "kids", "2024", "h264", 4, False),
    ("k_2", "El Taller de Nina", "kids", "2023", "h264", 4, False),
    ("k_3", "Dino Amigos", "kids", "2022", "h264", 4, False),
    ("a_1", "Kaze no Sen", "anime", "2025", "hevc", 3, False),
    ("a_2", "Ryu Academy", "anime", "2024", "hevc", 3, False),
    ("a_3", "Hoshi Densetsu", "anime", "2023", "h264", 3, False),
]

SERIES_EPISODES = {
    "s_1": [
        (1, 1, "Capitulo 1: La llegada"),
        (1, 2, "Capitulo 2: Senales"),
        (1, 3, "Capitulo 3: El tunel"),
        (2, 1, "Capitulo 4: Regreso"),
        (2, 2, "Capitulo 5: La estacion"),
        (2, 3, "Capitulo 6: Amanecer"),
    ],
    "s_2": [
        (1, 1, "Distrito 44: Piloto"),
        (1, 2, "Distrito 44: Ronda nocturna"),
        (2, 1, "Distrito 44: Sospechas"),
        (2, 2, "Distrito 44: Cierre"),
    ],
}

ADULT_ITEMS = [
    ("x_1", "Contenido para adultos (demo)", "movie", "2024", "h264", 2, True),
]


def all_vod():
    return VOD + ADULT_ITEMS


def poster(seed):
    return POSTER.format(seed)


def icon(seed):
    return ICON.format(seed)


def asset(item):
    content_id, name, tag, year, codec, column_id, adult = item
    return {
        "contentId": content_id,
        "name": name,
        "posterUrl": poster(content_id),
        "year": year,
        "score": "7.8",
        "videoCodec": codec,
        "isLock": adult,
        "restricted": "1" if adult else "0",
        "tag": tag,
    }


def channel_payload(column_id):
    out = []
    for col, code, name, stream_idx in LIVE_CHANNELS:
        if col != column_id:
            continue
        out.append(
            {
                "id": code,
                "channelCode": code,
                "name": name,
                "showIconUrl": icon(code),
                "isLock": False,
                "restricted": "0",
                "playCode": code,
                "stream": DEMO_HLS[stream_idx % len(DEMO_HLS)],
            }
        )
    return out


def entry_payload(entry, code):
    """Canal de una lista M3U con la forma que espera CONTRATO_API.md."""
    return {
        "id": code,
        "channelCode": code,
        "name": entry.name,
        "showIconUrl": entry.logo,
        "isLock": False,
        "restricted": "0",
        "playCode": code,
        "stream": entry.url,
    }


def _b64(value):
    return base64.urlsafe_b64encode(value.encode("utf-8")).decode("ascii").rstrip("=")


def _unb64(value):
    pad = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + pad).decode("utf-8")


def _allow_host(code, url):
    """Registra el host de una URL como permitido para ese canal."""
    host = (urlparse(url).hostname or "").lower()
    if not host:
        return
    hosts = PROXY_HOSTS.setdefault(code, set())
    if len(hosts) < MAX_PROXY_HOSTS:
        hosts.add(host)


def _proxy_url(code, absolute):
    _allow_host(code, absolute)
    return "/hls?c={}&u={}".format(code, _b64(absolute))


def _rewrite_playlist(text, base_url, code):
    """Reescribe una playlist HLS para que hijos y llaves pasen por el proxy."""
    out = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            out.append("")
            continue
        if stripped.startswith("#"):
            out.append(
                _URI_ATTR_RE.sub(
                    lambda m: 'URI="{}"'.format(_proxy_url(code, urljoin(base_url, m.group(1)))),
                    stripped,
                )
            )
        else:
            out.append(_proxy_url(code, urljoin(base_url, stripped)))
    return ("\n".join(out) + "\n").encode("utf-8")


def epg_for(code):
    """Guia de ejemplo: bloques de 30 minutos alrededor de ahora."""
    now = int(time.time())
    base = now - (now % 1800)
    names = ["Prime time", "Reporte", "Maraton", "Especial", "Noche de cine", "Repeticion"]
    programs = []
    for i in range(6):
        programs.append(
            {
                "name": "{} {}".format(names[i % len(names)], i + 1),
                "description": "Programa de ejemplo para {}.".format(code),
                "startTime": base + (i - 1) * 1800,
                "endTime": base + i * 1800,
            }
        )
    return programs


# ------------------------------------------------------------------- utilidades


def user_for(device_id):
    digest = hashlib.sha1((device_id or "anon").encode("utf-8")).hexdigest()
    return "u_" + digest[:10], "tok_" + digest[:24]


def as_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def find_channel(code):
    for col, ch_code, name, stream_idx in LIVE_CHANNELS:
        if ch_code == code:
            return {
                "channelCode": ch_code,
                "name": name,
                "columnId": col,
                "stream": DEMO_HLS[stream_idx % len(DEMO_HLS)],
            }
    return None


def find_vod(content_id):
    for item in all_vod():
        if item[0] == content_id:
            return item
    return None


class Handler(BaseHTTPRequestHandler):
    server_version = "NexoraDemo/1.0"

    # ---------------------------------------------------------------- respuestas

    def _json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def ok(self, data):
        self._json({"code": 0, "data": data})

    def err(self, code, message):
        self._json({"code": code, "message": message})

    def log_message(self, fmt, *args):
        print("[{}] {}".format(self.address_string(), fmt % args))

    # ------------------------------------------------------------------ entrada

    def _body(self):
        length = as_int(self.headers.get("Content-Length"), 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            parsed = json.loads(raw.decode("utf-8"))
            return parsed if isinstance(parsed, dict) else {}
        except (ValueError, UnicodeDecodeError):
            return {}

    def origin(self):
        """Esquema + host con el que el cliente nos esta llamando."""
        proto = self.headers.get("X-Forwarded-Proto") or "http"
        host = self.headers.get("Host") or "localhost:{}".format(PORT)
        return "{}://{}".format(proto, host)

    # --------------------------------------------------------------- streams

    def serve_channel(self, entry, code):
        """Stream de un canal de lista M3U.

        Sin cabeceras especiales: 302 al origen (lo mas rapido y sin gastar
        ancho de banda del servidor). Con Referer/User-Agent: proxy, porque un
        302 no puede cambiar las cabeceras que manda el reproductor.
        """
        if not entry.headers:
            self.send_response(302)
            self.send_header("Location", entry.url)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        PROXY_HOSTS.setdefault(code, set())
        _allow_host(code, entry.url)
        self.stream_through(code, entry.url, entry.headers)

    def serve_proxy(self, query):
        params = parse_qs(query)
        code = (params.get("c") or [""])[0]
        raw = (params.get("u") or [""])[0]
        entry = LIBRARY.find(code) if LIBRARY.enabled else None
        if entry is None or not raw:
            self._json({"code": 404, "message": "canal desconocido"}, 404)
            return
        try:
            target = _unb64(raw)
        except Exception:  # noqa: BLE001
            self._json({"code": 400, "message": "url invalida"}, 400)
            return
        host = (urlparse(target).hostname or "").lower()
        if (urlparse(target).scheme not in ("http", "https")) or host not in PROXY_HOSTS.get(code, set()):
            self._json({"code": 403, "message": "host no permitido para este canal"}, 403)
            return
        self.stream_through(code, target, entry.headers)

    def stream_through(self, code, target, extra_headers):
        headers = {"User-Agent": DEFAULT_UA, "Accept": "*/*", "Accept-Encoding": "identity"}
        headers.update(extra_headers)
        ranged = self.headers.get("Range")
        if ranged:
            headers["Range"] = ranged
        request = urllib.request.Request(target, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                body = response.read(PROXY_LIMIT + 1)
                status = response.status
                final_url = response.geturl()
                content_type = response.headers.get("Content-Type", "")
        except Exception as exc:  # noqa: BLE001
            self._json({"code": 502, "message": "no se pudo abrir el stream: {}".format(exc)}, 502)
            return

        if len(body) > PROXY_LIMIT:
            self._json({"code": 502, "message": "respuesta demasiado grande"}, 502)
            return

        _allow_host(code, final_url)
        head = body[:2048].decode("utf-8", "replace")
        is_playlist = "#EXTM3U" in head or "mpegurl" in content_type.lower()

        if is_playlist:
            body = _rewrite_playlist(body.decode("utf-8", "replace"), final_url, code)
            content_type = "application/vnd.apple.mpegurl"

        self.send_response(status)
        self.send_header("Content-Type", content_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    # --------------------------------------------------------------------- GET

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/health":
            payload = {"status": "ok", "portal": PORTAL}
            if LIBRARY.enabled:
                payload["m3u"] = LIBRARY.status()
            if GUIDE.enabled:
                payload["epg"] = GUIDE.status()
            if CATALOG.enabled:
                payload["vod"] = CATALOG.status()
            self._json(payload)
            return
        if path == "/hls":
            self.serve_proxy(urlparse(self.path).query)
            return
        if path.startswith("/live/") or path.startswith("/vod/"):
            code = path.rsplit("/", 1)[-1].replace(".m3u8", "").replace(".ts", "")
            if path.startswith("/live/"):
                entry = LIBRARY.find(code) if LIBRARY.enabled else None
                if entry is not None:
                    self.serve_channel(entry, code)
                    return
                channel = find_channel(code)
                target = channel["stream"] if channel else DEMO_HLS[0]
            else:
                resolved = CATALOG.stream(code) if CATALOG.enabled else None
                if resolved is not None:
                    target, headers = resolved
                    if headers:
                        PROXY_HOSTS.setdefault(code, set())
                        _allow_host(code, target)
                        self.stream_through(code, target, headers)
                    else:
                        self.send_response(302)
                        self.send_header("Location", target)
                        self.send_header("Content-Length", "0")
                        self.end_headers()
                    return
                item = find_vod(code) or find_vod(code.split("_e")[0])
                idx = int(hashlib.sha1(code.encode()).hexdigest()[:6], 16) % len(DEMO_HLS)
                target = DEMO_HLS[idx] if item else DEMO_HLS[1]
            # Redireccion al stream publico: ExoPlayer sigue el 302 sin problema.
            self.send_response(302)
            self.send_header("Location", target)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self._json({"code": 404, "message": "ruta desconocida: {}".format(path)}, 404)

    # -------------------------------------------------------------------- POST

    def do_POST(self):
        path = urlparse(self.path).path
        body = self._body()
        portal = body.get("portalCode") or PORTAL

        # 1. Alta del dispositivo
        if path.endswith("/auth/device"):
            device_id = body.get("deviceId") or "anon"
            user_id, token = user_for(device_id)
            self.ok({"userId": user_id, "userToken": token, "portalCode": portal})
            return

        # 2. Categorias
        if path.endswith("/getColumnContents"):
            column_id = as_int(body.get("columnId"), 1)
            children = []
            if column_id == 1:
                if LIBRARY.enabled:
                    children.extend(LIBRARY.column_list())
                if DEMO_LIVE:
                    children.extend(
                        {"columnId": cid, "name": name, "adult": False}
                        for cid, name in LIVE_COLUMNS
                    )
            self.ok({"childColumnList": children})
            return

        # 3. Canales en vivo
        if path.endswith("/getLiveData"):
            column_id = as_int(body.get("columnId"), 11)
            channels = []
            if LIBRARY.enabled:
                for entry in LIBRARY.channel_list(column_id):
                    channels.append(entry_payload(entry, m3u.channel_code(entry)))
            if DEMO_LIVE:
                channels.extend(channel_payload(column_id))
            self.ok({"channelList": channels})
            return

        # 4. Catalogo VOD (con paginacion real)
        if path.endswith("/filterByContent"):
            tag = (body.get("tags") or "").strip()
            page = max(1, as_int(body.get("pageNum"), 1))
            size = max(1, as_int(body.get("pageSize"), 48))
            if CATALOG.enabled:
                assets = CATALOG.filter(as_int(body.get("columnId"), 2), tag, page, size)
                self.ok({"recommendList": [{"assetList": assets}], "total": len(assets)})
                return
            items = [i for i in all_vod() if not tag or i[2] == tag]
            start = (page - 1) * size
            chunk = items[start:start + size]
            assets = [asset(i) for i in chunk]
            self.ok({"recommendList": [{"assetList": assets}], "total": len(items)})
            return

        # 5. Detalle y episodios
        if path.endswith("/getItemData"):
            content_id = body.get("contentId") or ""
            if CATALOG.enabled:
                ficha = CATALOG.item(content_id)
                if ficha is not None:
                    self.ok(ficha)
                    return
            item = find_vod(content_id)
            if item is None:
                self.err(404, "contenido no encontrado")
                return
            episodes = []
            for season, number, name in SERIES_EPISODES.get(content_id, []):
                episodes.append(
                    {
                        "seasonNum": season,
                        "episodeNum": number,
                        "contentId": "{}_e{}_{}".format(content_id, season, number),
                        "name": name,
                        "duration": 2400,
                    }
                )
            data = asset(item)
            data["description"] = "Sinopsis de demostracion para {}.".format(item[1])
            data["episodeList"] = episodes
            self.ok(data)
            return

        # 6. Reproducir VOD (pelicula o episodio)
        if path.endswith("/startPlayVOD"):
            content_id = body.get("contentId") or ""
            series_id = body.get("seriesContentId") or ""
            if CATALOG.enabled and content_id:
                try:
                    resolved = CATALOG.stream(content_id)
                except vod.VodError as exc:
                    self.err(502, "la fuente VOD fallo: {}".format(exc))
                    return
                if resolved is not None:
                    self.ok(
                        {
                            "mediaCode": content_id,
                            "duration": 0,
                            "subtitleList": [],
                            "cdn_list": [
                                {
                                    "tag": "vod",
                                    "cdn_type": "4",
                                    "main_addr": self.origin(),
                                    "url_list": [{"url": "vod-{}".format(content_id)}],
                                }
                            ],
                        }
                    )
                    return
            item = find_vod(series_id or content_id)
            if item is None:
                self.err(404, "contenido no encontrado")
                return
            media_code = series_id or content_id
            self.ok(
                {
                    "mediaCode": media_code,
                    "duration": 2400,
                    "subtitleList": [],
                    "cdn_list": [
                        {
                            "tag": "vod",
                            "cdn_type": "4",
                            "main_addr": self.origin(),
                            "url_list": [{"url": "demo-token-{}".format(media_code)}],
                        }
                    ],
                }
            )
            return

        # 7. Reproducir TV en vivo
        if path.endswith("/startPlayLive"):
            code = body.get("playCode") or body.get("channelCode") or ""
            entry = LIBRARY.find(code) if LIBRARY.enabled else None
            if entry is not None:
                self.ok(
                    {
                        "playCode": code,
                        "license": "",
                        "cdn_list": [
                            {
                                "tag": "live",
                                "cdn_type": "4",
                                "main_addr": self.origin(),
                                "url_list": [{"url": "m3u-{}".format(code)}],
                            }
                        ],
                    }
                )
                return
            channel = find_channel(code)
            if channel is None:
                self.err(404, "canal no encontrado")
                return
            self.ok(
                {
                    "playCode": code,
                    "license": "demo-license",
                    "cdn_list": [
                        {
                            "tag": "live",
                            "cdn_type": "4",
                            "main_addr": self.origin(),
                            "url_list": [{"url": "demo-token-{}".format(code)}],
                        }
                    ],
                }
            )
            return

        # 8. Busqueda
        if path.endswith("/searchResourceOrPerson"):
            term = (body.get("value") or body.get("keyword") or "").strip().lower()
            page = max(1, as_int(body.get("pageNum"), 1))
            size = max(1, as_int(body.get("pageSize"), 25))
            if CATALOG.enabled:
                self.ok({"recommendList": [{"assetList": CATALOG.search(term, page, size)}]})
                return
            found = [i for i in all_vod() if term and term in i[1].lower()]
            self.ok({"recommendList": [{"assetList": [asset(i) for i in found]}]})
            return

        # 9. EPG (extension del contrato, opcional)
        if path.endswith("/getEpg"):
            code = body.get("channelCode") or body.get("playCode") or ""
            # Canal de lista M3U: guia real si la hay; si no, vacio. Inventar
            # programas seria peor que no mostrar nada.
            if LIBRARY.enabled:
                entry = LIBRARY.find(code)
                if entry is not None:
                    self.ok({"channelCode": code, "programList": GUIDE.programs_for(entry)})
                    return
            self.ok({"channelCode": code, "programList": epg_for(code)})
            return

        self._json({"code": 404, "message": "ruta desconocida: {}".format(path)}, 404)


def main():
    global PORT
    parser = argparse.ArgumentParser(description="Servidor de referencia de Nexora TV")
    parser.add_argument("--port", type=int, default=8099)
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument(
        "--m3u",
        action="append",
        default=[],
        metavar="URL|RUTA",
        help="lista M3U/M3U8 de TV en vivo (repetible). Sustituye a los canales demo.",
    )
    parser.add_argument(
        "--m3u-ttl",
        type=int,
        default=m3u.DEFAULT_TTL,
        metavar="SEGUNDOS",
        help="cada cuanto se vuelve a leer la lista (por defecto 1800)",
    )
    parser.add_argument(
        "--epg",
        action="append",
        default=[],
        metavar="URL|RUTA",
        help="guia XMLTV (repetible). Si no se pasa, se usa el x-tvg-url de la lista.",
    )
    parser.add_argument(
        "--epg-ttl",
        type=int,
        default=xmltv.DEFAULT_TTL,
        metavar="SEGUNDOS",
        help="cada cuanto se vuelve a leer la guia (por defecto 3600)",
    )
    parser.add_argument(
        "--xtream",
        nargs=3,
        action="append",
        default=[],
        metavar=("HOST", "USUARIO", "CLAVE"),
        help="panel IPTV con VOD (Xtream Codes): host usuario clave. Repetible.",
    )
    parser.add_argument(
        "--vod-archive",
        action="store_true",
        help="agregar peliculas de dominio publico de Internet Archive",
    )
    parser.add_argument(
        "--vod-ttl",
        type=int,
        default=vod.DEFAULT_TTL,
        metavar="SEGUNDOS",
        help="cada cuanto se refresca el catalogo VOD (por defecto 600)",
    )
    parser.add_argument(
        "--demo-live",
        action="store_true",
        help="mantener tambien los canales de demostracion",
    )
    args = parser.parse_args()
    PORT = args.port

    global LIBRARY, GUIDE, CATALOG, DEMO_LIVE
    DEMO_LIVE = bool(args.demo_live) or not args.m3u

    sources = []
    for host, user, password in args.xtream:
        sources.append(vod.XtreamSource(host, user, password, ttl=args.vod_ttl))
    if args.vod_archive:
        sources.append(vod.ArchiveSource(ttl=args.vod_ttl))
    if sources:
        CATALOG = vod.Library(sources)
    if args.m3u:
        LIBRARY = m3u.Library(args.m3u, ttl=args.m3u_ttl)
        LIBRARY.ensure()
        state = LIBRARY.status()
        print(
            "Listas M3U: {} canales en {} categorias ({} fuentes)".format(
                state["channels"], state["groups"], len(args.m3u)
            ),
            flush=True,
        )
        for item in state["sources"]:
            print("  {} -> {}".format(
                item["source"],
                "{} canales".format(item["channels"]) if item["ok"] else item["error"],
            ), flush=True)

        guides = list(args.epg) or list(state["tvg_urls"])
        if guides:
            GUIDE = xmltv.Guide(guides, ttl=args.epg_ttl)
            # La guia puede pesar decenas de MB: se carga en segundo plano para
            # no retrasar el arranque, y el primer getEpg la espera.
            threading.Thread(target=GUIDE.ensure, daemon=True).start()
            print(
                "Guia XMLTV: {} fuente(s) cargando en segundo plano".format(len(guides)),
                flush=True,
            )
            for guide_url in guides:
                print("  {}".format(guide_url), flush=True)
    server = ThreadingHTTPServer((args.host, PORT), Handler)
    if CATALOG.enabled:
        print(
            "Catalogo VOD: {}".format(
                ", ".join(source.status()["kind"] for source in CATALOG.sources)
            ),
            flush=True,
        )
    print("Nexora TV demo escuchando en http://{}:{}/v1".format(args.host, PORT), flush=True)
    print("Salud: http://{}:{}/health".format(args.host, PORT), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\ncerrado")


if __name__ == "__main__":
    main()
