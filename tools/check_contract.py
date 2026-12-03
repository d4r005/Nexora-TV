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


def main(base):
    config = json.load(open(CONFIG, encoding="utf-8"))
    failures = 0

    # Alta de dispositivo
    try:
        envelope = post(
            base,
            config["authPath"],
            json.dumps({"deviceId": "check", "appId": config["appId"], "appVersion": config["appVersion"]}),
        )
        assert envelope.get("code") in (0, 200), "codigo {}".format(envelope.get("code"))
        assert envelope["data"].get("userId"), "sin userId"
        print("OK   auth/device")
    except Exception as exc:  # noqa: BLE001
        failures += 1
        print("FALLA auth/device -> {}".format(exc))

    # Primero categorias y canales: de ahi salen los ids reales que usan las
    # demas operaciones (el backend puede no tener la columna 11 ni "dep1").
    ops = config["ops"]
    order = ["columns", "channels"] + [n for n in ops if n not in ("columns", "channels")]
    live_column = "11"
    play_code = SAMPLE["playCode"]

    for name in order:
        op = ops[name]
        values = dict(SAMPLE)
        values["columnId"] = SAMPLE["columnId"]
        values["playCode"] = play_code
        values["channelCode"] = play_code
        if name == "columns":
            values["columnId"] = "1"
        elif name == "channels":
            values["columnId"] = live_column
        body = render(op["tpl"], values)
        try:
            envelope = post(base, op["path"], body)
            if envelope.get("code") not in (0, 200):
                raise RuntimeError("codigo {}: {}".format(envelope.get("code"), envelope.get("message")))
            data = envelope.get("data") or {}
            detail = check(name, data)
            print("OK   {:<14} {}".format(name, detail))
            if name == "columns":
                items = first(data, "childColumnList", "list", "columnList") or []
                if items:
                    live_column = str(items[0].get("columnId") or items[0].get("id") or live_column)
            elif name == "channels":
                items = first(data, "channelList", "liveList", "list") or []
                if items:
                    play_code = str(
                        items[0].get("playCode") or items[0].get("channelCode") or items[0].get("id")
                    )
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print("FALLA {:<14} {}".format(name, exc))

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
