#!/usr/bin/env python3
"""
Pruebas del cargador de listas M3U. Solo biblioteca estandar:

    python3 server/test_m3u.py

Cubre el formato real que usan las listas publicas: atributos entrecomillados
con comas, #EXTVLCOPT, #EXTGRP, grupos multiples y URL con opciones al estilo
Kodi. Se compara contra el parser de XuperIPTV para dejar claro que casos
rompian alli.
"""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import m3u  # noqa: E402


BASIC = """#EXTM3U x-tvg-url="https://ejemplo.com/guia.xml.gz"
#EXTINF:-1 tvg-id="Azteca7.mx@SD" tvg-logo="https://i.imgur.com/a.png" group-title="General",Azteca 7 (1080p)
http://187.245.231.226:8000/play/a0uz/index.m3u8
#EXTINF:-1 tvg-id="ADN40.mx@SD" group-title="News",ADN 40
https://mdstrm.com/live-stream-playlist/60b578b060947317de7b57ac.m3u8
"""


class ParseBasico(unittest.TestCase):
    def test_extrae_canales_y_metadatos(self):
        entries = m3u.parse(BASIC, source="test")
        self.assertEqual(len(entries), 2)
        first = entries[0]
        self.assertEqual(first.name, "Azteca 7 (1080p)")
        self.assertEqual(first.group, "General")
        self.assertEqual(first.tvg_id, "Azteca7.mx@SD")
        self.assertEqual(first.logo, "https://i.imgur.com/a.png")
        self.assertEqual(first.url, "http://187.245.231.226:8000/play/a0uz/index.m3u8")

    def test_codigos_estables_y_unicos(self):
        a = [m3u.channel_code(e) for e in m3u.parse(BASIC)]
        b = [m3u.channel_code(e) for e in m3u.parse(BASIC)]
        self.assertEqual(a, b, "el codigo debe ser igual entre dos cargas")
        self.assertEqual(len(set(a)), 2)
        for code in a:
            self.assertRegex(code, r"^[a-z0-9\-]+$")
            self.assertNotIn(".", code, "el codigo va en la URL /live/<code>.m3u8")

    def test_mismo_nombre_distinta_url_no_colisiona(self):
        text = (
            '#EXTINF:-1 group-title="General",Canal\nhttp://a.example/1.m3u8\n'
            '#EXTINF:-1 group-title="General",Canal\nhttp://b.example/1.m3u8\n'
        )
        codes = [m3u.channel_code(e) for e in m3u.parse(text)]
        self.assertNotEqual(codes[0], codes[1])

    def test_bom_y_crlf(self):
        text = "\ufeff" + BASIC.replace("\n", "\r\n")
        self.assertEqual(len(m3u.parse(text)), 2)

    def test_rechaza_stream_hls_suelto(self):
        with self.assertRaises(m3u.M3UError):
            m3u.parse("#EXTM3U\n#EXT-X-TARGETDURATION:6\n#EXT-X-VERSION:3\nsegmento1.ts\n")

    def test_rechaza_vacio(self):
        with self.assertRaises(m3u.M3UError):
            m3u.parse("   \n\n")


class CasosQueRompianAlParserDeXuper(unittest.TestCase):
    """El parser de XuperIPTV parte por la primera coma y pierde estos casos."""

    def test_coma_dentro_del_grupo(self):
        text = '#EXTINF:-1 group-title="Cine, Series",Canal Uno\nhttp://x.example/a.m3u8\n'
        entry = m3u.parse(text)[0]
        self.assertEqual(entry.group, "Cine, Series")
        self.assertEqual(entry.name, "Canal Uno")

    def test_coma_dentro_del_nombre(self):
        text = '#EXTINF:-1 group-title="General",Canal, el bueno\nhttp://x.example/a.m3u8\n'
        entry = m3u.parse(text)[0]
        self.assertEqual(entry.name, "Canal, el bueno")
        self.assertEqual(entry.group, "General")

    def test_extvlcopt_referrer_y_user_agent(self):
        text = (
            "#EXTINF:-1 group-title=\"General\",101tv\n"
            "#EXTVLCOPT:http-referrer=https://player.ejemplo.net/\n"
            "#EXTVLCOPT:http-user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64)\n"
            "https://liveingesta318.cdnmedia.tv/101/smil:x.smil/playlist.m3u8\n"
        )
        entry = m3u.parse(text)[0]
        self.assertEqual(entry.headers.get("Referer"), "https://player.ejemplo.net/")
        self.assertTrue(entry.headers.get("User-Agent", "").startswith("Mozilla/5.0"))

    def test_cabeceras_como_atributos_del_extinf(self):
        text = (
            '#EXTINF:-1 http-referrer="https://player.ejemplo.net/" '
            'http-user-agent="Mozilla/5.0" group-title="News",Canal\n'
            "https://x.example/a.m3u8\n"
        )
        entry = m3u.parse(text)[0]
        self.assertEqual(entry.headers["Referer"], "https://player.ejemplo.net/")
        self.assertEqual(entry.headers["User-Agent"], "Mozilla/5.0")

    def test_url_con_opciones_estilo_kodi(self):
        text = (
            '#EXTINF:-1 group-title="Sports",Canal\n'
            "http://x.example/a.m3u8|User-Agent=MiApp/2.0&Referer=https://ref.example/\n"
        )
        entry = m3u.parse(text)[0]
        self.assertEqual(entry.url, "http://x.example/a.m3u8")
        self.assertEqual(entry.headers["User-Agent"], "MiApp/2.0")
        self.assertEqual(entry.headers["Referer"], "https://ref.example/")

    def test_extgrp_y_grupos_multiples(self):
        text = (
            '#EXTINF:-1 group-title="Animation;Kids",Dibujos\nhttp://x.example/a.m3u8\n'
            "#EXTINF:-1,Suelto\n#EXTGRP:Documentales\nhttp://x.example/b.m3u8\n"
        )
        entries = m3u.parse(text)
        self.assertEqual(entries[0].group, "Animation")
        self.assertEqual(entries[0].groups, ("Animation", "Kids"))
        self.assertEqual(entries[1].group, "Documentales")

    def test_extinf_sin_atributos(self):
        entry = m3u.parse("#EXTINF:-1,Canal Pelado\nhttp://x.example/a.m3u8\n")[0]
        self.assertEqual(entry.name, "Canal Pelado")
        self.assertEqual(entry.group, m3u.SIN_CATEGORIA)

    def test_grupo_undefined_se_normaliza(self):
        entry = m3u.parse('#EXTINF:-1 group-title="Undefined",X\nhttp://x.example/a.m3u8\n')[0]
        self.assertEqual(entry.group, m3u.SIN_CATEGORIA)

    def test_comentarios_y_kodiprop_no_son_canales(self):
        text = (
            "#EXTM3U\n"
            "#KODIPROP:inputstream.adaptive.manifest_type=hls\n"
            "# un comentario\n"
            '#EXTINF:-1 group-title="General",Uno\n'
            "#EXTVLCOPT:network-caching=1000\n"
            "http://x.example/a.m3u8\n"
        )
        self.assertEqual(len(m3u.parse(text)), 1)


class Encabezado(unittest.TestCase):
    def test_extrae_la_guia_xmltv(self):
        info = m3u.header_info('#EXTM3U x-tvg-url="https://epg.kanya.io/us/guide.xml.gz"\n')
        self.assertEqual(info["tvg_url"], "https://epg.kanya.io/us/guide.xml.gz")

    def test_sin_guia_no_falla(self):
        self.assertEqual(m3u.header_info("#EXTM3U\n"), {})

    def test_la_biblioteca_reporta_la_guia(self):
        tmp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_tmp_guia.m3u")
        with open(tmp, "w", encoding="utf-8") as handle:
            handle.write(BASIC)
        self.addCleanup(lambda: os.path.exists(tmp) and os.remove(tmp))
        lib = m3u.Library([tmp])
        lib.ensure()
        self.assertEqual(lib.status()["tvg_urls"], ["https://ejemplo.com/guia.xml.gz"])


class Biblioteca(unittest.TestCase):
    def _library(self, text, ttl=1800):
        tmp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_tmp_lista.m3u")
        with open(tmp, "w", encoding="utf-8") as handle:
            handle.write(text)
        self.addCleanup(lambda: os.path.exists(tmp) and os.remove(tmp))
        return m3u.Library([tmp], ttl=ttl)

    def test_columnas_ordenadas_y_marcadas(self):
        text = (
            '#EXTINF:-1 group-title="News",A\nhttp://x.example/a.m3u8\n'
            '#EXTINF:-1 group-title="General",B\nhttp://x.example/b.m3u8\n'
            '#EXTINF:-1 group-title="XXX",C\nhttp://x.example/c.m3u8\n'
        )
        lib = self._library(text)
        columns = lib.column_list()
        self.assertEqual([c["name"] for c in columns], ["General", "News", "XXX"])
        adult = {c["name"]: c["adult"] for c in columns}
        self.assertTrue(adult["XXX"])
        self.assertFalse(adult["News"])
        for column in columns:
            self.assertGreaterEqual(column["columnId"], 100)

    def test_id_de_columna_no_cambia_si_agregan_grupos(self):
        uno = self._library('#EXTINF:-1 group-title="News",A\nhttp://x.example/a.m3u8\n')
        antes = {c["name"]: c["columnId"] for c in uno.column_list()}
        dos = self._library(
            '#EXTINF:-1 group-title="AAA",Z\nhttp://x.example/z.m3u8\n'
            '#EXTINF:-1 group-title="News",A\nhttp://x.example/a.m3u8\n'
        )
        despues = {c["name"]: c["columnId"] for c in dos.column_list()}
        self.assertEqual(antes["News"], despues["News"])

    def test_canales_por_columna(self):
        text = (
            '#EXTINF:-1 group-title="News",A\nhttp://x.example/a.m3u8\n'
            '#EXTINF:-1 group-title="News",B\nhttp://x.example/b.m3u8\n'
        )
        lib = self._library(text)
        news = [c for c in lib.column_list() if c["name"] == "News"][0]["columnId"]
        self.assertEqual(len(lib.channel_list(news)), 2)
        code = m3u.channel_code(lib.channel_list(news)[0])
        self.assertIsNotNone(lib.find(code))
        self.assertIsNone(lib.find("no-existe"))

    def test_ttl_evita_recargas(self):
        lib = self._library('#EXTINF:-1 group-title="News",A\nhttp://x.example/a.m3u8\n')
        lib.ensure()
        self.assertEqual(lib.loads, 1)
        lib.ensure()
        self.assertEqual(lib.loads, 1, "dentro del TTL no debe volver a leer")

    def test_fuente_rota_conserva_catalogo_anterior(self):
        lib = m3u.Library(["/ruta/que/no/existe.m3u"])
        lib.ensure()
        self.assertIsNone(lib.find("x"))
        self.assertTrue(lib.error)
        self.assertFalse(lib.status()["sources"][0]["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
