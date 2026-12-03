#!/usr/bin/env python3
"""
Comprueba que un backend cumple CONTRATO_API.md usando las plantillas reales de
app/src/main/assets/config.json, es decir, exactamente las peticiones que hace la app.

    python3 tools/check_contract.py http://127.0.0.1:8099/v1
    python3 tools/check_contract.py https://api.midominio.com/v1

Sale con codigo 0 si todo responde con la forma esperada, 1 si algo falla.
Solo usa la biblioteca estandar.
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request

CONFIG = "app/src/main/assets/config.json"

SAMPLE = {
    "columnId": "2",
    "page": "1",
    "pageSize": "48",
    "tag": "movie",
    "contentId": "m_1",
    "seriesContentId": "",
    "episodes": "[1]",
    "value": "nexora",
    "channelCode": "dep1",
    "playCode": "dep1",
    "portalCode": "principal",
    "userId": "u_check",
    "userToken": "tok_check",
    "appId": "com.nexoratv.app",
    "appVersion": "1.0.0",
    "model": "check",
    "device": "check",
    "cpu": "arm64",
    "osBuild": "14",
    "sdk": "34",
}


def render(tpl, values):
    out = tpl
    for key, value in values.items():
        out = out.replace("{{#%s}}" % key, value)
        out = out.replace("{{%s}}" % key, json.dumps(value)[1:-1])
    return out


def post(base, path, body):
    request = urllib.request.Request(
        base.rstrip("/") + path,
        data=body.encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8", "ProcessResult": "false"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.loads(response.read().decode("utf-8"))


def first(data, *keys):
    for key in keys:
        value = data.get(key)
        if isinstance(value, list) and value:
            return value
        if isinstance(value, dict):
            return value
    return None


def check(name, data):
    """Valida los campos que la app lee de verdad."""
    if name == "columns":
        items = first(data, "childColumnList", "list", "columnList")
        assert items, "sin childColumnList"
        assert any("columnId" in i or "id" in i for i in items), "categorias sin columnId/id"
        return "{} categorias".format(len(items))
    if name == "channels":
        items = first(data, "channelList", "liveList", "list")
        assert items, "sin channelList"
        assert all(i.get("playCode") or i.get("channelCode") or i.get("id") for i in items), "canal sin playCode"
        return "{} canales".format(len(items))
    if name in ("filter", "search"):
        rows = first(data, "recommendList", "assetList", "list")
        assert rows is not None, "sin recommendList"
        total = 0
        for row in rows:
            assets = row.get("assetList") if isinstance(row, dict) else None
            if assets is None:
                assets = [row]
            for asset in assets:
                assert asset.get("contentId") or asset.get("id"), "titulo sin contentId"
                total += 1
        return "{} titulos".format(total)
    if name == "itemData":
        assert data.get("name") or data.get("title"), "ficha sin nombre"
        episodes = data.get("episodeList") or []
        return "ficha con {} episodios".format(len(episodes))
    if name in ("playVod", "playVodEp", "startPlayLive"):
        cdn = (data.get("cdn_list") or [{}])[0]
        assert cdn.get("main_addr") or cdn.get("mainAddr"), "sin cdn_list[].main_addr"
        assert data.get("playCode") or data.get("mediaCode") or data.get("contentId"), "sin codigo de media"
        return "cdn {}".format(cdn.get("main_addr"))
    if name == "epg":
        programs = data.get("programList") or data.get("epgList") or []
        return "{} programas".format(len(programs))
    return "ok"


def assets_of(data):
    """Aplana los assetList de todos los recommendList, como hace la app."""
    rows = first(data, "recommendList", "assetList", "list") or []
    out = []
    for row in rows:
        if isinstance(row, dict) and isinstance(row.get("assetList"), list):
            out.extend(a for a in row["assetList"] if isinstance(a, dict))
        elif isinstance(row, dict):
            out.append(row)
    return out


def main(base):
    config = json.load(open(CONFIG, encoding="utf-8"))
    ops = config["ops"]
    failures = 0

    # Ids reales del backend, resueltos en orden: el servidor puede no tener la
    # columna 11, ni "dep1", ni "m_1".
    state = {
        "columnId": "1",
        "page": "1",
        "tag": "movie",
        "contentId": SAMPLE["contentId"],
        "seriesContentId": "",
        "episodes": "[1]",
        "value": "a",
        "channelCode": SAMPLE["playCode"],
        "playCode": SAMPLE["playCode"],
    }
    vod_column = str(config.get("columns", {}).get("vodVod", 2))

    def run(name, **over):
        values = dict(SAMPLE)
        values.update(state)
        values.update({key: str(value) for key, value in over.items()})
        envelope = post(base, ops[name]["path"], render(ops[name]["tpl"], values))
        if envelope.get("code") not in (0, 200):
            raise RuntimeError("codigo {}: {}".format(envelope.get("code"), envelope.get("message")))
        return envelope.get("data") or {}

    def attempt(label, fn):
        nonlocal failures
        try:
            print("OK   {:<14} {}".format(label, fn()))
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print("FALLA {:<14} {}".format(label, exc))

    def _auth():
        envelope = post(
            base,
            config["authPath"],
            json.dumps({"deviceId": "check", "appId": config["appId"], "appVersion": config["appVersion"]}),
        )
        assert envelope.get("code") in (0, 200), "codigo {}".format(envelope.get("code"))
        assert envelope["data"].get("userId"), "sin userId"
        return "sesion anonima"

    def _columns():
        items = first(run("columns", columnId="1"), "childColumnList", "list", "columnList") or []
        assert items, "sin childColumnList"
        state["columnId"] = str(items[0].get("columnId") or items[0].get("id") or 11)
        return "{} categorias".format(len(items))

    def _channels():
        items = first(run("channels", columnId=state["columnId"]), "channelList", "liveList", "list") or []
        assert items, "sin channelList"
        code = items[0].get("playCode") or items[0].get("channelCode") or items[0].get("id")
        assert code, "canal sin playCode"
        state["playCode"] = state["channelCode"] = str(code)
        return "{} canales".format(len(items))

    def _filter():
        assets = assets_of(run("filter", columnId=vod_column, page="1", tag="movie"))
        assert assets, "sin recommendList"
        assert assets[0].get("contentId") or assets[0].get("id"), "titulo sin contentId"
        state["contentId"] = str(assets[0].get("contentId") or assets[0].get("id"))
        return "{} titulos".format(len(assets))

    def _item():
        data = run("itemData", contentId=state["contentId"])
        assert data.get("name") or data.get("title"), "ficha sin nombre"
        episodes = data.get("episodeList") or []
        if episodes:
            first_ep = episodes[0]
            state["episodes"] = json.dumps([first_ep.get("episodeNum") or 1])
        return "ficha con {} episodios".format(len(episodes))

    def _series():
        """Si la primera ficha es pelicula, busca una serie para probar episodios."""
        if state["episodes"] != "[1]":
            return "ya habia serie"
        assets = assets_of(run("filter", columnId=vod_column, page="1", tag="series"))
        if not assets:
            # Un catalogo solo de peliculas es valido: no hay episodios que probar.
            return "sin series en el catalogo, se omite"
        state["seriesContentId"] = str(assets[0].get("contentId") or assets[0].get("id"))
        data = run("itemData", contentId=state["seriesContentId"])
        episodes = data.get("episodeList") or []
        assert episodes, "la serie no trae episodios"
        state["episodes"] = json.dumps([episodes[0].get("episodeNum") or 1])
        state["contentId"] = str(episodes[0].get("contentId") or episodes[0].get("id"))
        return "serie con {} episodios".format(len(episodes))

    def _play_vod():
        data = run("playVod")
        cdn = (data.get("cdn_list") or [{}])[0]
        assert cdn.get("main_addr") or cdn.get("mainAddr"), "sin cdn_list[].main_addr"
        return "cdn {}".format(cdn.get("main_addr"))

    def _play_ep():
        if not state["seriesContentId"]:
            return "sin series en el catalogo, se omite"
        data = run("playVodEp", seriesContentId=state["seriesContentId"], contentId=state["contentId"])
        cdn = (data.get("cdn_list") or [{}])[0]
        assert cdn.get("main_addr") or cdn.get("mainAddr"), "sin cdn_list[].main_addr"
        return "episodio en {}".format(cdn.get("main_addr"))

    def _search():
        assets = assets_of(run("search", value=state["value"]))
        return "{} resultados".format(len(assets))

    def _live():
        data = run("startPlayLive")
        cdn = (data.get("cdn_list") or [{}])[0]
        assert cdn.get("main_addr") or cdn.get("mainAddr"), "sin cdn_list[].main_addr"
        return "cdn {}".format(cdn.get("main_addr"))

    def _epg():
        programs = run("epg").get("programList") or run("epg").get("epgList") or []
        return "{} programas".format(len(programs))

    attempt("auth/device", _auth)
    attempt("columns", _columns)
    attempt("channels", _channels)
    attempt("filter", _filter)
    attempt("itemData", _item)
    attempt("playVod", _play_vod)
    attempt("series", _series)
    attempt("playVodEp", _play_ep)
    attempt("search", _search)
    attempt("startPlayLive", _live)
    attempt("epg", _epg)

    print()
    if failures:
        print("{} comprobaciones fallaron.".format(failures))
        return 1
    print("El backend cumple el contrato.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
