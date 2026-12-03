#!/usr/bin/env python3
"""
Pruebas de la guia XMLTV. Solo biblioteca estandar:

    python3 server/test_xmltv.py
"""
from __future__ import annotations

import datetime
import gzip
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import xmltv  # noqa: E402

AHORA = 1796320800  # 2026-12-03 20:00:00 UTC, fijo para que la prueba no dependa del reloj


def fmt(epoch, offset="+0000"):
    moment = datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc)
    return moment.strftime("%Y%m%d%H%M%S") + " " + offset


def guide(programas, canales=('id="adn40.mx"><display-name>MX - adn40</display-name>',)):
    parts = ['<?xml version="1.0" encoding="UTF-8"?><tv date="20261203">']
    for canal in canales:
        parts.append("<channel {}</channel>".format(canal))
    parts.extend(programas)
    parts.append("</tv>")
    return "\n".join(parts).encode("utf-8")


def prog(canal, inicio, fin, titulo="Programa", desc="Sinopsis", lang=None):
    idioma = ' lang="{}"'.format(lang) if lang else ""
    stop = ' stop="{}"'.format(fmt(fin)) if fin else ""
    return (
        '<programme start="{}"{} channel="{}">'
        "<title{}>{}</title><desc{}>{}</desc></programme>"
    ).format(fmt(inicio), stop, canal, idioma, titulo, idioma, desc)


class Parseo(unittest.TestCase):
    def test_titulo_descripcion_y_horas(self):
        raw = guide([prog("adn40.mx", AHORA, AHORA + 3600, "Noticias", "Resumen")])
        programas, nombres = xmltv.parse(raw, now=AHORA)
        lista = programas["adn40.mx"]
        self.assertEqual(len(lista), 1)
        self.assertEqual(lista[0]["name"], "Noticias")
        self.assertEqual(lista[0]["description"], "Resumen")
        self.assertEqual(lista[0]["startTime"], AHORA)
        self.assertEqual(lista[0]["endTime"], AHORA + 3600)
        self.assertEqual(nombres[xmltv.norm_id("MX - adn40")], "adn40.mx")

    def test_zona_horaria_del_offset(self):
        # Ida y vuelta: el mismo instante escrito en -0600 debe volver igual.
        zona = datetime.timezone(datetime.timedelta(hours=-6))
        local = datetime.datetime.fromtimestamp(AHORA, zona)
        inicio = local.strftime("%Y%m%d%H%M%S") + " -0600"
        fin = (local + datetime.timedelta(hours=1)).strftime("%Y%m%d%H%M%S") + " -0600"
        raw = guide(['<programme start="{}" stop="{}" channel="adn40.mx">'
                     "<title>Tarde</title></programme>".format(inicio, fin)])
        programas, _ = xmltv.parse(raw, now=AHORA, back=24, ahead=24)
        self.assertEqual(programas["adn40.mx"][0]["startTime"], AHORA)
        self.assertEqual(programas["adn40.mx"][0]["endTime"], AHORA + 3600)

    def test_sin_stop_asume_media_hora(self):
        raw = guide(['<programme start="{}" channel="adn40.mx"><title>X</title></programme>'
                     .format(fmt(AHORA))])
        programas, _ = xmltv.parse(raw, now=AHORA)
        self.assertEqual(programas["adn40.mx"][0]["endTime"], AHORA + 1800)

    def test_ventana_descarta_pasado_lejano_y_futuro_lejano(self):
        raw = guide([
            prog("adn40.mx", AHORA - 48 * 3600, AHORA - 47 * 3600, "Viejo"),
            prog("adn40.mx", AHORA + 3600, AHORA + 7200, "Ahora"),
            prog("adn40.mx", AHORA + 200 * 3600, AHORA + 201 * 3600, "Lejano"),
        ])
        programas, _ = xmltv.parse(raw, now=AHORA)
        self.assertEqual([p["name"] for p in programas["adn40.mx"]], ["Ahora"])

    def test_ordena_por_hora(self):
        raw = guide([
            prog("adn40.mx", AHORA + 7200, AHORA + 9000, "Tercero"),
            prog("adn40.mx", AHORA, AHORA + 1800, "Primero"),
            prog("adn40.mx", AHORA + 3600, AHORA + 5400, "Segundo"),
        ])
        programas, _ = xmltv.parse(raw, now=AHORA)
        self.assertEqual([p["name"] for p in programas["adn40.mx"]],
                         ["Primero", "Segundo", "Tercero"])

    def test_prefiere_espanol(self):
        raw = guide([
            '<programme start="{}" stop="{}" channel="adn40.mx">'
            '<title lang="en">News</title><title lang="es">Noticias</title>'
            "<desc lang=\"en\">Summary</desc><desc lang=\"es\">Resumen</desc></programme>"
            .format(fmt(AHORA), fmt(AHORA + 3600)),
        ])
        programas, _ = xmltv.parse(raw, now=AHORA)
        self.assertEqual(programas["adn40.mx"][0]["name"], "Noticias")
        self.assertEqual(programas["adn40.mx"][0]["description"], "Resumen")

    def test_programa_sin_titulo_se_ignora(self):
        raw = guide(['<programme start="{}" stop="{}" channel="adn40.mx"></programme>'
                     .format(fmt(AHORA), fmt(AHORA + 1800)),
                     prog("adn40.mx", AHORA, AHORA + 1800, "Bueno")])
        programas, _ = xmltv.parse(raw, now=AHORA)
        self.assertEqual(len(programas["adn40.mx"]), 1)

    def test_xml_invalido(self):
        with self.assertRaises(xmltv.XmltvError):
            xmltv.parse(b"<tv><programme>", now=AHORA)

    def test_guia_sin_programas(self):
        with self.assertRaises(xmltv.XmltvError):
            xmltv.parse(guide([]), now=AHORA)

    def test_entidades_html(self):
        raw = guide(['<programme start="{}" stop="{}" channel="A&amp;E.mx">'
                     "<title>NCIS &amp; compania</title></programme>"
                     .format(fmt(AHORA), fmt(AHORA + 1800))])
        programas, _ = xmltv.parse(raw, now=AHORA)
        self.assertEqual(programas["A&E.mx"][0]["name"], "NCIS & compania")


class Normalizacion(unittest.TestCase):
    def test_ids_equivalentes(self):
        self.assertEqual(xmltv.norm_id("ADN40.mx@SD"), xmltv.norm_id("adn40.mx"))
        self.assertEqual(xmltv.norm_id("A&E.mx"), "aemx")
        self.assertEqual(xmltv.norm_id(""), "")

    def test_prefijo_de_pais(self):
        self.assertEqual(xmltv.norm_id("MX - adn40"), "adn40")
        self.assertEqual(xmltv.norm_id_full("MX - adn40"), "mxadn40")
        self.assertEqual(xmltv.norm_id_full("ADN40.mx@SD"), "adn40mx")


class Guia(unittest.TestCase):
    def _archivo(self, contenido, gz=False):
        ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_tmp_guia.xml")
        datos = gzip.compress(contenido) if gz else contenido
        with open(ruta, "wb") as handle:
            handle.write(datos)
        self.addCleanup(lambda: os.path.exists(ruta) and os.remove(ruta))
        return ruta

    def _entry(self, tvg_id="", name="ADN 40"):
        return type("E", (), {"tvg_id": tvg_id, "name": name})()

    def test_encuentra_por_tvg_id_con_sufijo(self):
        raw = guide([prog("adn40.mx", AHORA, AHORA + 1800, "Noticias")])
        guia = xmltv.Guide([self._archivo(raw)], clock=lambda: AHORA)
        programas = guia.programs_for(self._entry(tvg_id="ADN40.mx@SD", name="ADN 40"))
        self.assertEqual([p["name"] for p in programas], ["Noticias"])

    def test_encuentra_por_nombre_visible(self):
        raw = guide([prog("adn40.mx", AHORA, AHORA + 1800, "Noticias")])
        guia = xmltv.Guide([self._archivo(raw)], clock=lambda: AHORA)
        # La lista lo llama "ADN 40" y la guia "MX - adn40".
        programas = guia.programs_for(self._entry(tvg_id="", name="ADN 40"))
        self.assertEqual(len(programas), 1)
        programas = guia.programs_for(self._entry(tvg_id="", name="MX - adn40"))
        self.assertEqual(len(programas), 1)

    def test_canal_sin_guia_devuelve_vacio(self):
        raw = guide([prog("adn40.mx", AHORA, AHORA + 1800)])
        guia = xmltv.Guide([self._archivo(raw)], clock=lambda: AHORA)
        self.assertEqual(guia.programs_for(self._entry(tvg_id="Otro.mx@SD", name="Otro")), [])

    def test_gzip(self):
        raw = guide([prog("adn40.mx", AHORA, AHORA + 1800, "Comprimido")])
        guia = xmltv.Guide([self._archivo(raw, gz=True)], clock=lambda: AHORA)
        programas = guia.programs_for(self._entry(tvg_id="ADN40.mx@SD"))
        self.assertEqual(programas[0]["name"], "Comprimido")

    def test_ttl_no_recarga(self):
        raw = guide([prog("adn40.mx", AHORA, AHORA + 1800)])
        guia = xmltv.Guide([self._archivo(raw)], ttl=3600, clock=lambda: AHORA)
        guia.ensure()
        guia.ensure()
        self.assertEqual(guia.loads, 1)
        self.assertEqual(guia.status()["channels"], 1)

    def test_archivo_inexistente_no_truena(self):
        guia = xmltv.Guide(["/ruta/que/no/existe.xml"], clock=lambda: AHORA)
        guia.ensure()
        self.assertEqual(guia.programs_for(self._entry(tvg_id="X.mx")), [])
        self.assertTrue(guia.error)
        self.assertFalse(guia.status()["sources"][0]["ok"])

    def test_descarta_lo_que_ya_termino(self):
        raw = guide([
            prog("adn40.mx", AHORA - 20 * 3600, AHORA - 19 * 3600, "Ayer"),
            prog("adn40.mx", AHORA + 600, AHORA + 2400, "Ahora"),
        ])
        guia = xmltv.Guide([self._archivo(raw)], clock=lambda: AHORA, back=24)
        programas = guia.programs_for(self._entry(tvg_id="ADN40.mx@SD"))
        self.assertEqual([p["name"] for p in programas], ["Ahora"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
