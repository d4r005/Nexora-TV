#!/usr/bin/env python3
"""
Listas M3U/M3U8 como fuente de TV en vivo para el servidor de referencia.

La app no habla M3U: habla CONTRATO_API.md. Este modulo traduce una o varias
listas M3U a las categorias (columnas) y canales que la app ya sabe pedir, asi
que el APK no cambia ni se recompila.

Solo biblioteca estandar de Python 3.8+.
"""
from __future__ import annotations

import hashlib
import re
import threading
import time
import unicodedata
import urllib.request

MAX_PLAYLIST_BYTES = 8 * 1024 * 1024
DEFAULT_TTL = 1800
FETCH_TIMEOUT = 25
USER_AGENT = "NexoraTV-M3U/1.0"

SIN_CATEGORIA = "Sin categoría"

# Grupos que la app debe tratar como adultos (el PIN parental los bloquea).
ADULT_WORDS = (
    "xxx", "adult", "adulto", "adultos", "18+", "erotic", "erotico", "erótico",
    "porno", "porn", "hot",
)

_ATTR_RE = re.compile(r"""([A-Za-z0-9_.\-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')""")
_URI_RE = re.compile(r'URI="([^"]+)"')
_URL_OPTS_RE = re.compile(r"^(.+?)\|(.+)$")

# Nombres de atributo que la lista usa para pedir cabeceras al abrir el stream.
_HEADER_ATTRS = {
    "http-user-agent": "User-Agent",
    "user-agent": "User-Agent",
    "http-referrer": "Referer",
    "http-referer": "Referer",
    "referrer": "Referer",
    "referer": "Referer",
    "http-origin": "Origin",
    "origin": "Origin",
    "http-cookie": "Cookie",
    "cookie": "Cookie",
}


class M3UError(Exception):
    """La fuente no se pudo leer o no es una lista M3U utilizable."""


class Entry:
    """Un canal de la lista."""

    __slots__ = ("name", "url", "group", "groups", "tvg_id", "logo", "chno", "headers", "source")

    def __init__(self, name, url, group, groups, tvg_id="", logo="", chno="", headers=None, source=""):
        self.name = name
        self.url = url
        self.group = group
        self.groups = groups
        self.tvg_id = tvg_id
        self.logo = logo
        self.chno = chno
        self.headers = headers or {}
        self.source = source

    def __repr__(self):  # pragma: no cover - ayuda de depuracion
        return "Entry({!r}, {!r}, {!r})".format(self.name, self.group, self.url)


# ------------------------------------------------------------------ utilidades


def slug(text):
    """Texto a un identificador seguro para URL: minusculas, guiones, sin acentos."""
    norm = unicodedata.normalize("NFKD", text or "")
    norm = "".join(c for c in norm if not unicodedata.combining(c))
    norm = re.sub(r"[^A-Za-z0-9]+", "-", norm).strip("-").lower()
    return norm[:40] or "canal"


def channel_code(entry):
    """Codigo estable por canal: nombre legible + huella de la URL.

    Estable entre refrescos (la app guarda favoritos y el EPG usa el codigo) y
    unico aunque dos listas traigan canales con el mismo nombre.
    """
    base = entry.tvg_id.split("@")[0] if entry.tvg_id else entry.name
    digest = hashlib.sha1(entry.url.encode("utf-8")).hexdigest()[:6]
    return "{}-{}".format(slug(base), digest)


def _split_attrs(rest):
    """Separa la parte de atributos del nombre, cortando por la PRIMERA coma
    que este fuera de comillas.

    Los atributos van entre comillas, asi que una coma dentro de
    group-title="Cine, Series" no corta; las comas del nombre (despues del
    separador) se conservan enteras.
    """
    in_quotes = False
    for i, ch in enumerate(rest):
        if ch == '"':
            in_quotes = not in_quotes
        elif ch == "," and not in_quotes:
            return rest[:i], rest[i + 1:].strip()
    return rest, ""


def _attrs(text):
    out = {}
    for m in _ATTR_RE.finditer(text):
        key = m.group(1).lower()
        out[key] = m.group(2) if m.group(2) is not None else m.group(3)
    return out


def _headers_from(attrs):
    headers = {}
    for key, value in attrs.items():
        header = _HEADER_ATTRS.get(key)
        if header and value.strip():
            headers[header] = value.strip()
    return headers


def _groups_from(raw):
    """group-title acepta varios grupos separados por ';' o '|'."""
    parts = [p.strip() for p in re.split(r"[;|]", raw or "") if p.strip()]
    if not parts:
        return (SIN_CATEGORIA,)
    return tuple("Sin categoría" if p.lower() in ("undefined", "sin categoria", "uncategorized") else p
                 for p in parts)


def _clean_url(raw):
    """Devuelve (url, headers extra). Soporta el estilo Kodi url|User-Agent=...&Referer=..."""
    raw = (raw or "").strip()
    headers = {}
    m = _URL_OPTS_RE.match(raw)
    if m and "://" in m.group(1):
        raw = m.group(1).strip()
        for pair in re.split(r"[&|]", m.group(2)):
            if "=" not in pair:
                continue
            key, value = pair.split("=", 1)
            header = _HEADER_ATTRS.get(key.strip().lower())
            if header and value.strip():
                headers[header] = value.strip()
    return raw, headers


# -------------------------------------------------------------------- parseo


def header_info(text):
    """Datos del encabezado #EXTM3U, sobre todo la guia XMLTV (x-tvg-url)."""
    info = {}
    for line in (text or "").lstrip("\ufeff").splitlines():
        line = line.strip()
        if not line.startswith("#EXTM3U"):
            continue
        for key, value in _attrs(line).items():
            if key in ("x-tvg-url", "url-tvg", "tvg-url") and value.strip():
                info.setdefault("tvg_url", value.strip())
        break
    return info


def parse(text, source=""):
    """Convierte el texto de una lista M3U en una lista de Entry."""
    if not text or not text.strip():
        raise M3UError("la lista vino vacía")

    body = text.lstrip("\ufeff")
    if "#EXT-X-TARGETDURATION" in body or "#EXT-X-STREAM-INF" in body:
        raise M3UError("esa URL es un stream HLS, no una lista de canales")

    entries = []
    pending_attrs = None       # atributos del #EXTINF en curso
    pending_name = ""
    pending_headers = {}
    pending_group = ""

    for raw_line in body.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        if line.startswith("#EXTM3U"):
            continue

        if line.startswith("#EXTINF"):
            rest = line.split(":", 1)[1] if ":" in line else ""
            attr_text, name = _split_attrs(rest)
            attrs = _attrs(attr_text)
            pending_attrs = attrs
            pending_name = attrs.get("tvg-name") or name
            pending_headers = _headers_from(attrs)
            pending_group = ""
            continue

        if line.startswith("#EXTGRP"):
            pending_group = line.split(":", 1)[1].strip() if ":" in line else ""
            continue

        if line.startswith("#EXTVLCOPT"):
            opt = line.split(":", 1)[1] if ":" in line else ""
            if "=" in opt:
                key, value = opt.split("=", 1)
                header = _HEADER_ATTRS.get(key.strip().lower())
                if header and value.strip():
                    pending_headers[header] = value.strip()
            continue

        if line.startswith("#"):
            # #KODIPROP, #EXT-X-*, comentarios: no son canales.
            continue

        url, url_headers = _clean_url(line)
        if "://" not in url and not url.startswith("/"):
            pending_attrs = None
            continue

        if pending_attrs is None and not pending_name:
            # URL suelta sin #EXTINF: se ignora, no sabemos como llamarla.
            continue

        attrs = pending_attrs or {}
        group_raw = pending_group or attrs.get("group-title", "")
        groups = _groups_from(group_raw)
        headers = dict(pending_headers)
        headers.update(url_headers)

        entries.append(
            Entry(
                name=(pending_name or attrs.get("tvg-id") or url).strip() or "Canal",
                url=url,
                group=groups[0],
                groups=groups,
                tvg_id=attrs.get("tvg-id", ""),
                logo=attrs.get("tvg-logo", "") or attrs.get("logo", ""),
                chno=attrs.get("tvg-chno", "") or attrs.get("channel-number", ""),
                headers=headers,
                source=source,
            )
        )
        pending_attrs = None
        pending_name = ""
        pending_headers = {}
        pending_group = ""

    if not entries:
        raise M3UError("la lista no trajo ningún canal (#EXTINF + URL)")
    return entries


def is_adult(group):
    low = (group or "").lower()
    return any(word in low for word in ADULT_WORDS)


# ------------------------------------------------------------------- lectura


def read_source(spec, timeout=FETCH_TIMEOUT):
    """Lee una lista desde http(s), file:// o una ruta local."""
    spec = (spec or "").strip()
    if not spec:
        raise M3UError("fuente vacía")

    if spec.startswith(("http://", "https://")):
        request = urllib.request.Request(
            spec,
            headers={"User-Agent": USER_AGENT, "Accept": "*/*", "Accept-Encoding": "identity"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read(MAX_PLAYLIST_BYTES + 1)
        except Exception as exc:  # noqa: BLE001 - se reporta tal cual al operador
            raise M3UError("no se pudo descargar: {}".format(exc)) from exc
        if len(raw) > MAX_PLAYLIST_BYTES:
            raise M3UError("la lista pasa de {} MB".format(MAX_PLAYLIST_BYTES // (1024 * 1024)))
        return raw.decode("utf-8", "replace")

    path = spec[7:] if spec.startswith("file://") else spec
    try:
        with open(path, "rb") as handle:
            raw = handle.read(MAX_PLAYLIST_BYTES + 1)
    except OSError as exc:
        raise M3UError("no se pudo abrir {}: {}".format(path, exc)) from exc
    return raw.decode("utf-8", "replace")


# ------------------------------------------------------------------ biblioteca


class Library:
    """Conjunto de listas M3U convertido en columnas y canales del contrato.

    `ensure()` refresca solo cuando vence el TTL. Si un refresco falla, se
    conserva lo ultimo que funciono y el error queda visible en /health.
    """

    def __init__(self, specs, ttl=DEFAULT_TTL, clock=time.time):
        self.specs = [s for s in specs if s and s.strip()]
        self.ttl = max(60, int(ttl))
        self._clock = clock
        self._lock = threading.Lock()

        self.entries = []            # type: list[Entry]
        self.by_code = {}            # code -> (entry, column_id)
        self.columns = []            # [(column_id, name, adult)]
        self.channels = {}           # column_id -> [entry]
        self.sources = []            # estado por fuente
        self.error = ""
        self.tvg_urls = []
        self.fetched_at = 0.0
        self.loads = 0

    # ------------------------------------------------------------- estado

    @property
    def enabled(self):
        return bool(self.specs)

    def _stale(self):
        return (self._clock() - self.fetched_at) >= self.ttl

    def ensure(self):
        """Refresca si hace falta. Nunca lanza: deja el error en `self.error`."""
        if not self.enabled:
            return self
        if self.fetched_at and not self._stale():
            return self
        with self._lock:
            if self.fetched_at and not self._stale():
                return self
            self._refresh()
        return self

    def _refresh(self):
        collected = []
        status = []
        guides = []
        for spec in self.specs:
            item = {"source": spec, "ok": False, "channels": 0, "error": ""}
            try:
                text = read_source(spec)
                found = parse(text, source=spec)
                guide = header_info(text).get("tvg_url", "")
                if guide and guide not in guides:
                    guides.append(guide)
            except M3UError as exc:
                item["error"] = str(exc)
                status.append(item)
                continue
            except Exception as exc:  # noqa: BLE001
                item["error"] = "error inesperado: {}".format(exc)
                status.append(item)
                continue
            item["ok"] = True
            item["channels"] = len(found)
            status.append(item)
            collected.extend(found)

        if not collected:
            # Nada sirvio: conservamos el catalogo anterior si existia.
            self.sources = status
            self.error = "; ".join(
                "{}: {}".format(s["source"], s["error"]) for s in status if s["error"]
            ) or "ninguna fuente trajo canales"
            self.fetched_at = self._clock()
            return

        entries = []
        seen = set()
        for entry in collected:
            code = channel_code(entry)
            if code in seen:
                continue
            seen.add(code)
            entries.append(entry)

        by_code = {}
        channels = {}
        names = sorted({e.group for e in entries}, key=lambda n: n.lower())
        column_ids = self._column_ids(names)

        for column_id, name in zip(column_ids, names):
            channels[column_id] = []

        for entry in entries:
            column_id = column_ids[names.index(entry.group)] if entry.group in names else None
            if column_id is None:
                continue
            channels[column_id].append(entry)
            by_code[channel_code(entry)] = (entry, column_id)

        self.entries = entries
        self.by_code = by_code
        self.channels = channels
        self.columns = [(cid, name, is_adult(name)) for cid, name in zip(column_ids, names)]
        self.sources = status
        self.tvg_urls = guides
        self.error = "; ".join("{}: {}".format(s["source"], s["error"]) for s in status if s["error"])
        self.fetched_at = self._clock()
        self.loads += 1

    @staticmethod
    def _column_ids(names):
        """Id estable por grupo: derivado del nombre, no del orden.

        Asi un canal no cambia de categoria cuando la lista crece o se reordena.
        """
        used = set()
        ids = []
        for name in names:
            digest = int(hashlib.sha1(name.lower().encode("utf-8")).hexdigest()[:6], 16)
            column_id = 100 + (digest % 900)
            while column_id in used:
                column_id = 100 + ((column_id - 100 + 1) % 900)
            used.add(column_id)
            ids.append(column_id)
        return ids

    # ------------------------------------------------------------ consultas

    def find(self, code):
        self.ensure()
        hit = self.by_code.get(code or "")
        return hit[0] if hit else None

    def column_list(self):
        self.ensure()
        return [{"columnId": cid, "name": name, "adult": adult} for cid, name, adult in self.columns]

    def channel_list(self, column_id):
        self.ensure()
        return list(self.channels.get(column_id, []))

    def status(self):
        return {
            "enabled": self.enabled,
            "ttl": self.ttl,
            "loads": self.loads,
            "age": int(self._clock() - self.fetched_at) if self.fetched_at else None,
            "channels": len(self.entries),
            "groups": len(self.columns),
            "error": self.error,
            "tvg_urls": self.tvg_urls,
            "sources": self.sources,
        }
