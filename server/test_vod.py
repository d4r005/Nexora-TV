#!/usr/bin/env python3
"""
Pruebas del catalogo VOD con un panel Xtream simulado y un Archive simulado.

    python3 server/test_vod.py
"""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import vod  # noqa: E402

AHORA = 1796320800

PANEL = {
    "login": {"user_info": {"username": "dario", "auth": 1, "status": "Active"}},
    "get_vod_streams": [
        {"stream_id": 101, "name": "El Auto Fantastico", "stream_icon": "http://cdn/101.jpg",
         "category_id": "1", "category_name": "Peliculas", "container_extension": "mp4",
         "rating": "7.5"},
        {"stream_id": 102, "name": "Dibujos de Sabado", "stream_icon": "http://cdn/102.jpg",
         "category_id": "2", "category_name": "Infantil", "container_extension": "mkv"},
        {"stream_id": 103, "name": "Naruto Shippuden", "stream_icon": "http://cdn/103.jpg",
         "category_id": "3", "category_name": "Anime", "container_extension": "mp4"},
        {"stream_id": "", "name": "Roto sin id", "category_name": "Peliculas"},
    ],
    "get_series": [
        {"series_id": 55, "name": "Estacion Nexora", "cover": "http://cdn/55.jpg",
         "category_id": "9", "releaseDate": "2021-04-02", "rating": "8.1"},
        {"series_id": 56, "name": "Serie Sin Año", "cover": "http://cdn/56.jpg",
         "category_id": "9", "releaseDate": ""},
    ],
    "get_series_info": {
        "episodes": {
            "2": [
                {"id": 9003, "episode_num": 2, "title": "Final", "container_extension": "mp4",
                 "info": {"duration": "00:51:30"}},
                {"id": 9002, "episode_num": 1, "title": "Regreso", "container_extension": "mp4",
                 "info": {"duration": "2700"}},
            ],
            "1": [
                {"id": 9001, "episode_num": 1, "title": "Piloto", "container_extension": "mkv",
                 "info": {"duration": 2400}},
            ],
        }
    },
}


class FetchFalso:
    """Registra las URLs pedidas y devuelve respuestas de panel o de Archive."""

    def __init__(self, panel=None, archive=None):
        self.panel = panel if panel is not None else PANEL
        self.archive = archive or {}
        self.urls = []

    def __call__(self, url, timeout=None):
        self.urls.append(url)
        if "player_api.php" in url:
            action = ""
            if "action=" in url:
                action = url.split("action=")[1].split("&")[0]
            if not action:
                return self.panel["login"]
            return self.panel.get(action, {})
        for clave, respuesta in self.archive.items():
            if clave in url:
                return respuesta
        raise vod.VodError("sin respuesta para {}".format(url))


def panel(fetch=None):
    return vod.XtreamSource("http://panel.local:8080", "dario", "secreto", fetch=fetch or FetchFalso())


class Xtream(unittest.TestCase):
    def test_peliculas(self):
        fuente = panel()
        filas = fuente.movies()
        self.assertEqual([f["native"] for f in filas], ["101", "102", "103"])
        self.assertEqual(filas[0]["name"], "El Auto Fantastico")
        self.assertEqual(filas[0]["poster"], "http://cdn/101.jpg")
        self.assertEqual(filas[1]["ext"], "mkv")

    def test_serie_sin_anio(self):
        filas = panel().series()
        self.assertEqual(filas[0]["year"], "2021")
        self.assertEqual(filas[1]["year"], "")

    def test_episodios_ordenados_y_duracion(self):
        episodios = panel().series_episodes("55")
        self.assertEqual([(e["season"], e["number"]) for e in episodios], [(1, 1), (2, 1), (2, 2)])
        self.assertEqual(episodios[0]["duration"], 2400)
        self.assertEqual(episodios[1]["duration"], 2700)
        self.assertEqual(episodios[2]["duration"], 3090)
        self.assertEqual(episodios[0]["name"], "Piloto")

    def test_url_de_pelicula_y_episodio(self):
        fuente = panel()
        pelicula = fuente.movies()[0]
        self.assertEqual(fuente.movie_url(pelicula),
                         "http://panel.local:8080/movie/dario/secreto/101.mp4")
        fuente.series_episodes("55")
        self.assertEqual(fuente.episode_url("9001"),
                         "http://panel.local:8080/series/dario/secreto/9001.mkv")
        self.assertEqual(fuente.episode_url("9003"),
                         "http://panel.local:8080/series/dario/secreto/9003.mp4")

    def test_direct_source_manda(self):
        fuente = panel(FetchFalso({"login": PANEL["login"], "get_vod_streams": [
            {"stream_id": 7, "name": "Directa", "container_extension": "mp4",
             "direct_source": "https://otro.cdn/pelicula.mp4"},
        ]}))
        self.assertEqual(fuente.movie_url(fuente.movies()[0]), "https://otro.cdn/pelicula.mp4")

    def test_credenciales_rechazadas(self):
        fetch = FetchFalso({"login": {"user_info": {"auth": 0}}})
        with self.assertRaises(vod.VodError):
            panel(fetch).movies()

    def test_panel_vacio(self):
        fetch = FetchFalso({"login": PANEL["login"], "get_vod_streams": {}})
        self.assertEqual(panel(fetch).movies(), [])

    def test_base_normalizada(self):
        fuente = vod.XtreamSource("panel.local:8080/player_api.php/", "u", "p", fetch=FetchFalso())
        self.assertEqual(fuente.base, "http://panel.local:8080")


class Archive(unittest.TestCase):
    BUSQUEDA = {
        "advancedsearch": {
            "response": {
                "numFound": 2,
                "docs": [
                    {"identifier": "chaplin", "title": "Charlie Chaplin Festival", "date": "1938-01-01"},
                    {"identifier": "sin_titulo", "title": ""},
                    {"identifier": "moderno", "title": "Tiempos Modernos", "year": "1936"},
                ],
            }
        }
    }
    METADATOS = {
        "/metadata/chaplin": {
            "files": [
                {"name": "chaplin.mp4", "format": "h.264", "size": "483500000"},
                {"name": "chaplin_512kb.mp4", "format": "512Kb MPEG4", "size": "337700000"},
                {"name": "chaplin.ogv", "format": "Ogg Video", "size": "329600000"},
                {"name": "portada.jpg", "format": "JPEG", "size": "9000"},
                {"name": "notas.txt", "format": "Text", "size": "120"},
            ]
        }
    }

    def _fuente(self):
        return vod.ArchiveSource(fetch=FetchFalso(archive={**self.BUSQUEDA, **self.METADATOS}))

    def test_pide_solo_items_con_video(self):
        fetch = FetchFalso(archive=self.BUSQUEDA)
        vod.ArchiveSource(fetch=fetch).list("movie", 20)
        self.assertIn("format%3A%28MPEG4", fetch.urls[0])

    def test_lista_peliculas(self):
        filas = self._fuente().list("movie", 20)
        self.assertEqual([f["native"] for f in filas], ["chaplin", "moderno"])
        self.assertEqual(filas[0]["year"], "1938")
        self.assertEqual(filas[1]["year"], "1936")
        self.assertEqual(filas[0]["poster"], "https://archive.org/services/img/chaplin")

    def test_prefiere_mp4_sobre_otros_contenedores(self):
        # Aunque el .ogv sea enorme, mp4 es lo que reproduce el reproductor.
        self.assertEqual(self._fuente().movie_url("chaplin"),
                         "https://archive.org/download/chaplin/chaplin.mp4")

    def test_descarta_avi_y_mpeg2(self):
        fuente = vod.ArchiveSource(fetch=FetchFalso(archive={
            "advancedsearch": {"response": {"docs": []}},
            "/metadata/viejo": {"files": [
                {"name": "viejo.avi", "format": "DivX", "size": "999999999"},
                {"name": "viejo.mpg", "format": "MPEG2", "size": "888888888"},
                {"name": "viejo.webm", "format": "WebM", "size": "1000"},
            ]},
        }))
        self.assertEqual(fuente.movie_url("viejo"),
                         "https://archive.org/download/viejo/viejo.webm")

    def test_item_sin_video(self):
        fuente = vod.ArchiveSource(fetch=FetchFalso(archive={
            "advancedsearch": self.BUSQUEDA["advancedsearch"],
            "/metadata/chaplin": {"files": [{"name": "portada.jpg", "format": "JPEG"}]},
        }))
        self.assertEqual(fuente.movie_url("chaplin"), "")

    def test_anime_no_tiene_coleccion(self):
        self.assertEqual(self._fuente().list("anime", 20), [])


class Biblioteca(unittest.TestCase):
    def _library(self):
        return vod.Library([panel(), vod.ArchiveSource(fetch=FetchFalso(archive={
            "advancedsearch": {"response": {"docs": [
                {"identifier": "chaplin", "title": "Charlie Chaplin Festival", "year": "1938"},
            ]}},
        }))], clock=lambda: AHORA)

    def test_grid_de_peliculas_junta_fuentes(self):
        assets = self._library().filter(2, "movie", 1, 48)
        ids = [a["contentId"] for a in assets]
        self.assertEqual(ids, ["m0.101", "m0.102", "m0.103", "m1.chaplin"])
        self.assertEqual(assets[0]["name"], "El Auto Fantastico")
        self.assertEqual(assets[3]["posterUrl"], "https://archive.org/services/img/chaplin")

    def test_pestana_series(self):
        assets = self._library().filter(2, "series", 1, 48)
        self.assertEqual([a["contentId"] for a in assets], ["s0.55", "s0.56"])

    def test_pestana_infantil_y_anime(self):
        biblioteca = self._library()
        self.assertEqual([a["contentId"] for a in biblioteca.filter(3, "kids", 1, 48)],
                         ["m0.102", "m1.chaplin"])
        self.assertEqual([a["contentId"] for a in biblioteca.filter(4, "anime", 1, 48)],
                         ["m0.103"])

    def test_paginacion(self):
        biblioteca = self._library()
        self.assertEqual(len(biblioteca.filter(2, "movie", 1, 2)), 2)
        segunda = biblioteca.filter(2, "movie", 2, 2)
        self.assertEqual([a["contentId"] for a in segunda], ["m0.103", "m1.chaplin"])

    def test_ficha_de_serie_con_episodios(self):
        ficha = self._library().item("s0.55")
        self.assertEqual(ficha["name"], "Estacion Nexora")
        self.assertEqual(ficha["year"], "2021")
        self.assertEqual(
            [(e["seasonNum"], e["episodeNum"], e["contentId"], e["duration"]) for e in ficha["episodeList"]],
            [(1, 1, "e0.9001", 2400), (2, 1, "e0.9002", 2700), (2, 2, "e0.9003", 3090)],
        )

    def test_ficha_de_pelicula_sin_episodios(self):
        ficha = self._library().item("m0.101")
        self.assertEqual(ficha["name"], "El Auto Fantastico")
        self.assertNotIn("episodeList", ficha)

    def test_ficha_inexistente(self):
        self.assertIsNone(self._library().item("m0.999"))
        self.assertIsNone(self._library().item("basura"))
        self.assertIsNone(self._library().item("m9.101"))

    def test_stream_de_pelicula_y_episodio(self):
        biblioteca = self._library()
        self.assertEqual(biblioteca.stream("m0.101")[0],
                         "http://panel.local:8080/movie/dario/secreto/101.mp4")
        self.assertEqual(biblioteca.stream("e0.9002")[0],
                         "http://panel.local:8080/series/dario/secreto/9002.mp4")
        # Un id de serie no se reproduce: se reproducen sus episodios.
        self.assertIsNone(biblioteca.stream("s0.55"))

    def test_stream_de_archive(self):
        fuente = vod.ArchiveSource(fetch=FetchFalso(archive={
            "advancedsearch": {"response": {"docs": []}},
            "/metadata/chaplin": {"files": [{"name": "chaplin.mp4", "format": "h.264", "size": "9"}]},
        }))
        biblioteca = vod.Library([fuente], clock=lambda: AHORA)
        self.assertEqual(biblioteca.stream("m0.chaplin")[0],
                         "https://archive.org/download/chaplin/chaplin.mp4")

    def test_busqueda(self):
        biblioteca = self._library()
        self.assertEqual([a["contentId"] for a in biblioteca.search("nexora")], ["s0.55"])
        self.assertEqual([a["contentId"] for a in biblioteca.search("chaplin")], ["m1.chaplin"])
        self.assertEqual(biblioteca.search("no existe"), [])
        self.assertEqual(biblioteca.search(""), [])

    def test_sin_fuentes(self):
        biblioteca = vod.Library([])
        self.assertFalse(biblioteca.enabled)
        self.assertEqual(biblioteca.filter(2, "movie", 1, 48), [])
        self.assertIsNone(biblioteca.item("m0.1"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
