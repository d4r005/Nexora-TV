#!/usr/bin/env python3
"""
Catalogo VOD (peliculas y series) para el servidor de referencia.

La app pide peliculas y series con el mismo contrato que la TV en vivo:
`filterByContent` para el grid, `getItemData` para la ficha y los episodios,
`startPlayVOD` para reproducir. Este modulo traduce fuentes reales a esa forma.

Fuentes soportadas:

- **Xtream Codes** (`player_api.php`): el API que expone cualquier panel IPTV con
  VOD. Da peliculas, series y episodios con temporadas.
- **Internet Archive**: peliculas de dominio publico. Legal y sin credenciales,
  util para probar sin proveedor. No tiene series.

Solo biblioteca estandar de Python 3.8+.
"""
from __future__ import annotations

import json
import re
import threading
import time
import urllib.parse
import urllib.request

DEFAULT_TTL = 600
FETCH_TIMEOUT = 25
MAX_ITEMS = 500
USER_AGENT = "NexoraTV-VOD/1.0"

# Prefijos de id: la primera letra dice que es y el numero, de que fuente sale.
KIND_MOVIE = "m"
KIND_SERIES = "s"
KIND_EPISODE = "e"

_KIDS_WORDS = ("infantil", "kids", "ninos", "niños", "family", "familiar", "cartoon")
_ANIME_WORDS = ("anime", "manga", "otaku")


class VodError(Exception):
    """La fuente VOD no respondio o respondio algo que no se puede usar."""


def _s(value):
    return "" if value is None else str(value).strip()


def _i(value, default=0):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def _json(url, timeout=FETCH_TIMEOUT):
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
    except Exception as exc:  # noqa: BLE001
        raise VodError("no se pudo consultar {}: {}".format(url.split("?")[0], exc)) from exc
    try:
        return json.loads(raw.decode("utf-8", "replace"))
    except ValueError as exc:
        raise VodError("respuesta no es JSON: {}".format(exc)) from exc


def _matches(text, words):
    value = _s(text).lower()
    return any(word in value for word in words)


def _duration_seconds(value):
    """Acepta 2400, "2400" o "00:40:00"."""
    text = _s(value)
    if not text:
        return 0
    if ":" in text:
        total = 0
        for part in text.split(":"):
            total = total * 60 + _i(part)
        return total
    return _i(text)


# --------------------------------------------------------------------- Xtream


class XtreamSource:
    """Panel IPTV con VOD (Xtream Codes)."""

    kind = "xtream"

    def __init__(self, base, username, password, ttl=DEFAULT_TTL, timeout=FETCH_TIMEOUT, fetch=None):
        raw = _s(base).rstrip("/")
        if raw.endswith("/player_api.php"):
            raw = raw[: -len("/player_api.php")]
        if not raw.startswith(("http://", "https://")):
            raw = "http://" + raw
        self.base = raw
        self.username = _s(username)
        self.password = _s(password)
        self.ttl = max(60, int(ttl))
        self.timeout = timeout
        self._fetch = fetch or _json
        self._clock = time.time
        self._lock = threading.Lock()
        self._cache = {}
        self._episodes = {}
        self._logged = 0.0
        self.error = ""

    # ------------------------------------------------------------ transporte

    def _api(self, **params):
        query = {"username": self.username, "password": self.password}
        query.update({k: v for k, v in params.items() if v is not None})
        url = "{}/player_api.php?{}".format(self.base, urllib.parse.urlencode(query))
        data = self._fetch(url, timeout=self.timeout)
        if isinstance(data, dict) and data.get("user_info") is not None:
            info = data.get("user_info") or {}
            if _s(info.get("auth")) == "0":
                raise VodError("el panel rechazo las credenciales")
        return data

    def _ensure_login(self):
        """Comprueba las credenciales una vez por TTL.

        El panel solo manda `user_info` en la llamada base, asi que revisar cada
        accion no alcanza: hay que preguntar por el usuario.
        """
        with self._lock:
            if self._logged and (self._clock() - self._logged) < self.ttl:
                return
        data = self._fetch(
            "{}/player_api.php?{}".format(
                self.base,
                urllib.parse.urlencode({"username": self.username, "password": self.password}),
            ),
            timeout=self.timeout,
        )
        info = (data or {}).get("user_info") if isinstance(data, dict) else None
        if not isinstance(info, dict):
            raise VodError("el panel no devolvio user_info")
        if _s(info.get("auth")) == "0" or _s(info.get("status")).lower() == "disabled":
            raise VodError("el panel rechazo las credenciales")
        with self._lock:
            self._logged = self._clock()

    def _cached(self, key, producer):
        with self._lock:
            hit = self._cache.get(key)
            if hit and (self._clock() - hit[0]) < self.ttl:
                return hit[1]
        value = producer()
        with self._lock:
            self._cache[key] = (self._clock(), value)
        return value

    # ------------------------------------------------------------- catalogo

    def movies(self):
        self._ensure_login()
        def load():
            data = self._api(action="get_vod_streams")
            rows = data if isinstance(data, list) else []
            out = []
            for row in rows:
                if not isinstance(row, dict):
                    continue
                native = _s(row.get("stream_id"))
                name = _s(row.get("name"))
                if not native or not name:
                    continue
                out.append(
                    {
                        "native": native,
                        "name": name,
                        "poster": _s(row.get("stream_icon")),
                        "category": _s(row.get("category_name")),
                        "category_id": _s(row.get("category_id")),
                        "score": _s(row.get("rating")),
                        "ext": _s(row.get("container_extension")) or "mp4",
                        "direct": _s(row.get("direct_source")),
                    }
                )
            return out

        return self._cached("movies", load)

    def series(self):
        self._ensure_login()
        def load():
            data = self._api(action="get_series")
            rows = data if isinstance(data, list) else []
            out = []
            for row in rows:
                if not isinstance(row, dict):
                    continue
                native = _s(row.get("series_id"))
                name = _s(row.get("name"))
                if not native or not name:
                    continue
                released = _s(row.get("releaseDate"))
                out.append(
                    {
                        "native": native,
                        "name": name,
                        "poster": _s(row.get("cover")),
                        "category": _s(row.get("category_name")),
                        "category_id": _s(row.get("category_id")),
                        "year": released[:4] if re.match(r"^\d{4}", released) else "",
                        "score": _s(row.get("rating")),
                    }
                )
            return out

        return self._cached("series", load)

    def series_episodes(self, native_id):
        self._ensure_login()
        """Episodios de una serie, ya normalizados y cacheados."""

        def load():
            data = self._api(action="get_series_info", series_id=native_id)
            episodes = data.get("episodes") if isinstance(data, dict) else None
            out = []
            if isinstance(episodes, dict):
                for season_key, rows in episodes.items():
                    season = _i(season_key, 1) or 1
                    for row in rows or []:
                        if not isinstance(row, dict):
                            continue
                        native = _s(row.get("id"))
                        if not native:
                            continue
                        info = row.get("info") if isinstance(row.get("info"), dict) else {}
                        ext = _s(row.get("container_extension")) or _s(info.get("container_extension")) or "mp4"
                        self._episodes[native] = ext
                        out.append(
                            {
                                "native": native,
                                "season": season,
                                "number": _i(row.get("episode_num"), 1) or 1,
                                "name": _s(row.get("title")) or "Episodio {}".format(_i(row.get("episode_num"), 1)),
                                "duration": _duration_seconds(info.get("duration")),
                                "ext": ext,
                            }
                        )
            out.sort(key=lambda e: (e["season"], e["number"]))
            return out

        return self._cached("episodes:{}".format(native_id), load)

    def episode_ext(self, native_id):
        return self._episodes.get(native_id) or "mp4"

    # --------------------------------------------------------------- streams

    def movie_url(self, item):
        if item.get("direct"):
            return item["direct"]
        return "{}/movie/{}/{}/{}.{}".format(
            self.base,
            urllib.parse.quote(self.username),
            urllib.parse.quote(self.password),
            item["native"],
            item["ext"] or "mp4",
        )

    def episode_url(self, native_id, ext=None):
        return "{}/series/{}/{}/{}.{}".format(
            self.base,
            urllib.parse.quote(self.username),
            urllib.parse.quote(self.password),
            native_id,
            ext or self.episode_ext(native_id),
        )

    def status(self):
        return {
            "kind": self.kind,
            "base": self.base,
            "movies": len(self._cache.get("movies", (0, []))[1]),
            "series": len(self._cache.get("series", (0, []))[1]),
            "error": self.error,
        }


# ------------------------------------------------------------------- Archive


class ArchiveSource:
    """Peliculas de dominio publico de Internet Archive (sin credenciales)."""

    kind = "archive"
    SEARCH = "https://archive.org/advancedsearch.php"
    METADATA = "https://archive.org/metadata/{}"
    DOWNLOAD = "https://archive.org/download/{}/{}"
    IMAGE = "https://archive.org/services/img/{}"
    COLLECTIONS = {"movie": "feature_films", "kids": "classic_cartoons"}
    # Solo items con un archivo de video de verdad: hay entradas que solo traen
    # el torrent y la miniatura, y esas no se pueden reproducir.
    FORMAT_FILTER = 'format:(MPEG4 OR "h.264" OR "h.264 IA" OR Matroska OR "Ogg Video")'
    # ExoPlayer reproduce estos contenedores; AVI, MPEG2 y FLV no. Se ordena por
    # compatibilidad y luego por tamano.
    _CONTAINER_RANK = {".mp4": 3, ".m4v": 3, ".mkv": 2, ".mov": 2, ".webm": 2, ".ogv": 1, ".ts": 1}

    def __init__(self, ttl=DEFAULT_TTL, timeout=FETCH_TIMEOUT, fetch=None):
        self.ttl = max(60, int(ttl))
        self.timeout = timeout
        self._fetch = fetch or _json
        self._clock = time.time
        self._lock = threading.Lock()
        self._lists = {}
        self._files = {}
        self.error = ""

    def _collection(self, tag):
        return self.COLLECTIONS.get(tag)

    def list(self, tag, limit=MAX_ITEMS):
        collection = self._collection(tag)
        if not collection:
            return []
        key = (tag, min(limit, MAX_ITEMS))
        with self._lock:
            hit = self._lists.get(key)
            if hit and (self._clock() - hit[0]) < self.ttl:
                return hit[1]

        query = "collection:{} AND mediatype:movies AND {}".format(collection, self.FORMAT_FILTER)
        url = "{}?{}".format(
            self.SEARCH,
            urllib.parse.urlencode(
                [
                    ("q", query),
                    ("fl[]", "identifier"),
                    ("fl[]", "title"),
                    ("fl[]", "year"),
                    ("fl[]", "date"),
                    ("rows", str(min(limit, MAX_ITEMS))),
                    ("page", "1"),
                    ("output", "json"),
                    ("sort[]", "downloads desc"),
                ]
            ),
        )
        data = self._fetch(url, timeout=self.timeout)
        docs = (((data or {}).get("response") or {}).get("docs")) or []
        items = []
        for doc in docs:
            identifier = _s(doc.get("identifier"))
            title = _s(doc.get("title"))
            if not identifier or not title:
                continue
            year = _s(doc.get("year"))
            if not re.match(r"^\d{4}$", year):
                year = _s(doc.get("date"))[:4]
            items.append(
                {
                    "native": identifier,
                    "name": title,
                    "poster": self.IMAGE.format(identifier),
                    "year": year if re.match(r"^\d{4}$", year) else "",
                }
            )
        with self._lock:
            self._lists[key] = (self._clock(), items)
        return items

    def movie_url(self, identifier):
        """Resuelve el archivo de video principal del item (una sola vez)."""
        with self._lock:
            hit = self._files.get(identifier)
            if hit and (self._clock() - hit[0]) < self.ttl:
                return hit[1]

        data = self._fetch(self.METADATA.format(identifier), timeout=self.timeout)
        files = (data or {}).get("files") or []
        best = None
        for entry in files:
            if not isinstance(entry, dict):
                continue
            name = _s(entry.get("name"))
            if not name:
                continue
            lowered = name.lower()
            rank = 0
            for suffix, value in self._CONTAINER_RANK.items():
                if lowered.endswith(suffix):
                    rank = value
                    break
            if not rank:
                continue
            size = _i(entry.get("size"))
            score = (rank, size)
            if best is None or score > best[0]:
                best = (score, name)
        url = ""
        if best is not None:
            url = self.DOWNLOAD.format(identifier, urllib.parse.quote(best[1]))
        with self._lock:
            self._files[identifier] = (self._clock(), url)
        return url

    def status(self):
        return {
            "kind": self.kind,
            "collections": dict(self.COLLECTIONS),
            "cached": len(self._lists),
            "error": self.error,
        }


# ------------------------------------------------------------------- Library


class Library:
    """Junta las fuentes y las presenta con la forma del contrato."""

    def __init__(self, sources, clock=time.time):
        self.sources = [s for s in sources if s is not None]
        self._clock = clock

    @property
    def enabled(self):
        return bool(self.sources)

    # ------------------------------------------------------------ traduccion

    def _asset(self, index, kind, row):
        asset = {
            "contentId": "{}{}.{}".format(kind, index, row["native"]),
            "name": row.get("name") or row["native"],
            "posterUrl": row.get("poster", ""),
            "isLock": False,
            "restricted": "0",
        }
        if row.get("year"):
            asset["year"] = row["year"]
        if row.get("score"):
            asset["score"] = row["score"]
        return asset

    def _rows(self, source, tag):
        """Filas de una fuente para una pestaña (peliculas, series, infantil)."""
        if isinstance(source, ArchiveSource):
            return source.list(tag, MAX_ITEMS) if tag in ("movie", "kids") else []
        if tag == "series":
            return source.series()
        movies = source.movies()
        if tag == "kids":
            return [m for m in movies if _matches(m.get("category"), _KIDS_WORDS)]
        if tag == "anime":
            return [m for m in movies if _matches(m.get("category"), _ANIME_WORDS)]
        return movies

    # ---------------------------------------------------------------- lectura

    def filter(self, column_id, tag, page=1, size=48):
        """Grid del catalogo. Devuelve la lista de `assetList` ya paginada."""
        tag = (tag or "").strip().lower() or ("series" if column_id == 4 else "movie")
        page = max(1, int(page or 1))
        size = max(1, min(int(size or 48), MAX_ITEMS))
        want = page * size
        rows = []
        for index, source in enumerate(self.sources):
            kind = KIND_SERIES if tag == "series" else KIND_MOVIE
            for row in self._rows(source, tag)[:want]:
                rows.append(self._asset(index, kind, row))
        offset = (page - 1) * size
        return rows[offset: offset + size]

    def item(self, content_id):
        """Ficha de un titulo, con `episodeList` cuando es serie."""
        parsed = self._parse(content_id)
        if parsed is None:
            return None
        kind, index, native = parsed
        source = self.sources[index]
        if kind == KIND_SERIES and isinstance(source, XtreamSource):
            info = next((s for s in source.series() if s["native"] == native), None)
            if info is None:
                return None
            data = self._asset(index, KIND_SERIES, info)
            data["episodeList"] = [
                {
                    "seasonNum": ep["season"],
                    "episodeNum": ep["number"],
                    "contentId": "{}{}.{}".format(KIND_EPISODE, index, ep["native"]),
                    "name": ep["name"],
                    "duration": ep["duration"],
                }
                for ep in source.series_episodes(native)
            ]
            return data
        if kind == KIND_MOVIE:
            pool = self._rows(source, "movie") + self._rows(source, "kids")
            info = next((m for m in pool if m["native"] == native), None)
            if info is None:
                return None
            return self._asset(index, KIND_MOVIE, info)
        return None

    def stream(self, content_id):
        """(url, cabeceras) del titulo o episodio, o None si no existe."""
        parsed = self._parse(content_id)
        if parsed is None:
            return None
        kind, index, native = parsed
        source = self.sources[index]
        if kind == KIND_MOVIE:
            if isinstance(source, ArchiveSource):
                url = source.movie_url(native)
                return (url, {}) if url else None
            info = next((m for m in source.movies() if m["native"] == native), None)
            if info is None:
                return None
            return source.movie_url(info), {}
        if kind == KIND_EPISODE and isinstance(source, XtreamSource):
            return source.episode_url(native), {}
        return None

    def search(self, query, page=1, size=25):
        text = _s(query).lower()
        if not text:
            return []
        out = []
        for index, source in enumerate(self.sources):
            for tag, kind in (("movie", KIND_MOVIE), ("series", KIND_SERIES)):
                for row in self._rows(source, tag):
                    if text in _s(row.get("name")).lower():
                        out.append(self._asset(index, kind, row))
        seen = set()
        unique = []
        for asset in out:
            if asset["contentId"] in seen:
                continue
            seen.add(asset["contentId"])
            unique.append(asset)
        offset = (max(1, page) - 1) * size
        return unique[offset: offset + size]

    def _parse(self, content_id):
        match = re.match(r"^([mse])(\d+)\.(.+)$", _s(content_id))
        if not match:
            return None
        index = int(match.group(2))
        if index >= len(self.sources):
            return None
        return match.group(1), index, match.group(3)

    def status(self):
        return {
            "enabled": self.enabled,
            "sources": [source.status() for source in self.sources],
        }
