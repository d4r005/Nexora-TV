#!/usr/bin/env python3
"""
Guia de programacion XMLTV para el servidor de referencia.

La app pide `getEpg` con un `channelCode` y espera una lista de programas. Este
modulo descarga la guia que declara la lista M3U (`x-tvg-url`), la indexa por
canal y devuelve solo los programas de la ventana util.

Solo biblioteca estandar de Python 3.8+.
"""
from __future__ import annotations

import datetime
import gzip
import io
import re
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET

DEFAULT_TTL = 3600
DEFAULT_BACK = 6        # horas de programacion pasada que se conservan
DEFAULT_AHEAD = 72      # horas hacia adelante
MAX_GUIDE_BYTES = 64 * 1024 * 1024
MAX_CHANNELS = 20000
MAX_PROGRAMS_PER_CHANNEL = 400
FETCH_TIMEOUT = 60
USER_AGENT = "NexoraTV-EPG/1.0"

_LANG_PREFERENCE = ("es", "spa", "es-mx", "es-la")
_COUNTRY_PREFIX_RE = re.compile(r"^[A-Za-z]{2,3}\s*-\s*")


class XmltvError(Exception):
    """La guia no se pudo leer o no es XMLTV utilizable."""


def norm_id(text):
    """Normaliza un id de canal quitando el sufijo de calidad y el pais.

    `ADN40.mx@SD` y `adn40.mx` caen en el mismo cubo. El prefijo de pais se
    quita porque las guias nombran los canales `MX - adn40` mientras la lista
    los llama `ADN 40`.
    """
    value = (text or "").split("@")[0]
    value = _COUNTRY_PREFIX_RE.sub("", value.strip())
    return re.sub(r"[^a-z0-9]", "", value.lower())


def norm_id_full(text):
    """Como `norm_id` pero conserva el prefijo de pais (menos colisiones)."""
    value = (text or "").split("@")[0]
    return re.sub(r"[^a-z0-9]", "", value.strip().lower())


def _parse_time(raw):
    """Convierte `20261203120000 -0600` a epoch en segundos."""
    value = (raw or "").strip()
    if not value:
        return 0
    stamp = value.split()[0]
    if len(stamp) < 14:
        return 0
    try:
        moment = datetime.datetime.strptime(stamp[:14], "%Y%m%d%H%M%S")
    except ValueError:
        return 0
    offset = value[len(stamp):].strip()
    if offset and re.fullmatch(r"[+-]\d{4}", offset):
        sign = 1 if offset[0] == "+" else -1
        delta = datetime.timedelta(hours=int(offset[1:3]), minutes=int(offset[3:5]))
        moment = moment.replace(tzinfo=datetime.timezone(sign * delta))
    else:
        moment = moment.replace(tzinfo=datetime.timezone.utc)
    return int(moment.timestamp())


def _text_of(elem, tag):
    """Toma el hijo <tag> prefiriendo español; si no hay, el primero."""
    best = ""
    fallback = ""
    for child in elem.findall(tag):
        value = (child.text or "").strip()
        if not value:
            continue
        lang = (child.get("lang") or "").lower()
        if not fallback:
            fallback = value
        if lang in _LANG_PREFERENCE:
            best = value
            break
    return best or fallback


def _read_bytes(spec, timeout=FETCH_TIMEOUT, limit=MAX_GUIDE_BYTES):
    if spec.startswith(("http://", "https://")):
        request = urllib.request.Request(
            spec,
            headers={"User-Agent": USER_AGENT, "Accept": "*/*", "Accept-Encoding": "identity"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read(limit + 1)
        except Exception as exc:  # noqa: BLE001
            raise XmltvError("no se pudo descargar: {}".format(exc)) from exc
    else:
        path = spec[7:] if spec.startswith("file://") else spec
        try:
            with open(path, "rb") as handle:
                raw = handle.read(limit + 1)
        except OSError as exc:
            raise XmltvError("no se pudo abrir {}: {}".format(path, exc)) from exc

    if len(raw) > limit:
        raise XmltvError("la guia pasa de {} MB".format(limit // (1024 * 1024)))
    if raw[:2] == b"\x1f\x8b":
        try:
            raw = gzip.decompress(raw)
        except OSError as exc:
            raise XmltvError("gzip dañado: {}".format(exc)) from exc
        if len(raw) > limit:
            raise XmltvError("la guia descomprimida pasa de {} MB".format(limit // (1024 * 1024)))
    return raw


def parse(raw, now=None, back=DEFAULT_BACK, ahead=DEFAULT_AHEAD):
    """Devuelve ({canal: [programas]}, {nombre visible: canal}).

    Descarta lo que queda fuera de la ventana [now - back, now + ahead] para no
    guardar semanas de guia que la app nunca va a mostrar.
    """
    now = int(now if now is not None else time.time())
    low = now - back * 3600
    high = now + ahead * 3600

    programs = {}
    names = {}
    count = 0

    stream = io.BytesIO(raw)
    try:
        context = ET.iterparse(stream, events=("start", "end"))
        _, root = next(context)
    except (ET.ParseError, StopIteration) as exc:
        raise XmltvError("XML invalido: {}".format(exc)) from exc

    try:
        for event, elem in context:
            if event != "end":
                continue
            tag = elem.tag
            if tag == "programme":
                channel = elem.get("channel") or ""
                if channel:
                    start = _parse_time(elem.get("start"))
                    stop = _parse_time(elem.get("stop"))
                    if start and low <= start <= high:
                        title = _text_of(elem, "title")
                        if title:
                            bucket = programs.setdefault(channel, [])
                            if len(bucket) < MAX_PROGRAMS_PER_CHANNEL:
                                bucket.append(
                                    {
                                        "name": title,
                                        "description": _text_of(elem, "desc"),
                                        "startTime": start,
                                        "endTime": stop if stop > start else start + 1800,
                                    }
                                )
                                count += 1
                elem.clear()
                try:
                    root.remove(elem)
                except ValueError:
                    pass
            elif tag == "channel":
                channel = elem.get("id") or ""
                if channel:
                    for child in elem.findall("display-name"):
                        label = (child.text or "").strip()
                        if label:
                            names.setdefault(norm_id_full(label), channel)
                            names.setdefault(norm_id(label), channel)
                    names.setdefault(norm_id_full(channel), channel)
                    names.setdefault(norm_id(channel), channel)
                elem.clear()
                try:
                    root.remove(elem)
                except ValueError:
                    pass
    except ET.ParseError as exc:
        raise XmltvError("XML invalido: {}".format(exc)) from exc

    if not programs:
        raise XmltvError("la guia no trajo programas dentro de la ventana util")

    for bucket in programs.values():
        bucket.sort(key=lambda p: p["startTime"])
    return programs, names


class Guide:
    """Guias XMLTV cargadas bajo demanda, con TTL y estado consultable."""

    def __init__(self, specs, ttl=DEFAULT_TTL, back=DEFAULT_BACK, ahead=DEFAULT_AHEAD, clock=time.time):
        self.specs = [s for s in specs if s and s.strip()]
        self.ttl = max(300, int(ttl))
        self.back = back
        self.ahead = ahead
        self._clock = clock
        self._lock = threading.Lock()

        self.programs = {}
        self.names = {}
        self.sources = []
        self.error = ""
        self.fetched_at = 0.0
        self.loads = 0

    @property
    def enabled(self):
        return bool(self.specs)

    def ensure(self):
        if not self.enabled:
            return self
        if self.fetched_at and (self._clock() - self.fetched_at) < self.ttl:
            return self
        with self._lock:
            if self.fetched_at and (self._clock() - self.fetched_at) < self.ttl:
                return self
            self._refresh()
        return self

    def _refresh(self):
        programs = {}
        names = {}
        status = []
        for spec in self.specs:
            item = {"source": spec, "ok": False, "channels": 0, "programs": 0, "error": ""}
            try:
                raw = _read_bytes(spec)
                found, labels = parse(raw, now=self._clock(), back=self.back, ahead=self.ahead)
            except XmltvError as exc:
                item["error"] = str(exc)
                status.append(item)
                continue
            except Exception as exc:  # noqa: BLE001
                item["error"] = "error inesperado: {}".format(exc)
                status.append(item)
                continue

            item["ok"] = True
            item["channels"] = len(found)
            item["programs"] = sum(len(v) for v in found.values())
            status.append(item)

            for channel, entries in found.items():
                bucket = programs.setdefault(channel, [])
                bucket.extend(entries)
            for label, channel in labels.items():
                names.setdefault(label, channel)

        if not programs:
            self.sources = status
            self.error = "; ".join(
                "{}: {}".format(s["source"], s["error"]) for s in status if s["error"]
            ) or "ninguna guia trajo programas"
            self.fetched_at = self._clock()
            return

        for bucket in programs.values():
            bucket.sort(key=lambda p: p["startTime"])

        self.programs = programs
        self.names = names
        self.sources = status
        self.error = "; ".join("{}: {}".format(s["source"], s["error"]) for s in status if s["error"])
        self.fetched_at = self._clock()
        self.loads += 1

    # ------------------------------------------------------------ consultas

    def channel_for(self, entry):
        """Id de guia para un canal de la lista M3U, o "" si no hay."""
        if not self.enabled:
            return ""
        self.ensure()
        for candidate in (entry.tvg_id, entry.name):
            if candidate and candidate in self.programs:
                return candidate
        for normalizer in (norm_id_full, norm_id):
            for candidate in (entry.tvg_id, entry.name):
                key = normalizer(candidate)
                if not key:
                    continue
                if key in self.programs:
                    return key
                mapped = self.names.get(key)
                if mapped and mapped in self.programs:
                    return mapped
        return ""

    def programs_for(self, entry, limit=MAX_PROGRAMS_PER_CHANNEL):
        """Programas vigentes y futuros del canal, ordenados por hora de inicio."""
        channel = self.channel_for(entry)
        if not channel:
            return []
        now = int(self._clock())
        floor = now - 3 * 3600
        out = [p for p in self.programs.get(channel, []) if p["endTime"] >= floor]
        return out[:limit]

    def status(self):
        return {
            "enabled": self.enabled,
            "ttl": self.ttl,
            "loads": self.loads,
            "age": int(self._clock() - self.fetched_at) if self.fetched_at else None,
            "channels": len(self.programs),
            "programs": sum(len(v) for v in self.programs.values()),
            "window": {"back_hours": self.back, "ahead_hours": self.ahead},
            "error": self.error,
            "sources": self.sources,
        }
