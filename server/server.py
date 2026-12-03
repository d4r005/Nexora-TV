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
import hashlib
import json
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

PORTAL = "principal"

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

    # --------------------------------------------------------------------- GET

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/health":
            self._json({"status": "ok", "portal": PORTAL})
            return
        if path.startswith("/live/") or path.startswith("/vod/"):
            code = path.rsplit("/", 1)[-1].replace(".m3u8", "").replace(".ts", "")
            if path.startswith("/live/"):
                channel = find_channel(code)
                target = channel["stream"] if channel else DEMO_HLS[0]
            else:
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
            if column_id == 1:
                children = [
                    {"columnId": cid, "name": name, "adult": False}
                    for cid, name in LIVE_COLUMNS
                ]
            else:
                children = []
            self.ok({"childColumnList": children})
            return

        # 3. Canales en vivo
        if path.endswith("/getLiveData"):
            column_id = as_int(body.get("columnId"), 11)
            self.ok({"channelList": channel_payload(column_id)})
            return

        # 4. Catalogo VOD (con paginacion real)
        if path.endswith("/filterByContent"):
            tag = (body.get("tags") or "").strip()
            page = max(1, as_int(body.get("pageNum"), 1))
            size = max(1, as_int(body.get("pageSize"), 48))
            items = [i for i in all_vod() if not tag or i[2] == tag]
            start = (page - 1) * size
            chunk = items[start:start + size]
            assets = [asset(i) for i in chunk]
            self.ok({"recommendList": [{"assetList": assets}], "total": len(items)})
            return

        # 5. Detalle y episodios
        if path.endswith("/getItemData"):
            content_id = body.get("contentId") or ""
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
            found = [i for i in all_vod() if term and term in i[1].lower()]
            self.ok({"recommendList": [{"assetList": [asset(i) for i in found]}]})
            return

        # 9. EPG (extension del contrato, opcional)
        if path.endswith("/getEpg"):
            code = body.get("channelCode") or body.get("playCode") or ""
            self.ok({"channelCode": code, "programList": epg_for(code)})
            return

        self._json({"code": 404, "message": "ruta desconocida: {}".format(path)}, 404)


def main():
    global PORT
    parser = argparse.ArgumentParser(description="Servidor de referencia de Nexora TV")
    parser.add_argument("--port", type=int, default=8099)
    parser.add_argument("--host", default="0.0.0.0")
    args = parser.parse_args()
    PORT = args.port
    server = ThreadingHTTPServer((args.host, PORT), Handler)
    print("Nexora TV demo escuchando en http://{}:{}/v1".format(args.host, PORT))
    print("Salud: http://{}:{}/health".format(args.host, PORT))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\ncerrado")


if __name__ == "__main__":
    main()
