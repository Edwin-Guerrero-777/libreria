from django.test import SimpleTestCase
from django.urls import resolve, reverse

from .views import VistaAcercaDe, VistaInicio


class PruebasPaginaInicio(SimpleTestCase):
    def setUp(self):
        url = reverse("inicio")
        self.respuesta = self.client.get(url)

    def test_url_existe_en_ubicacion_correcta(self):
        respuesta = self.client.get("/")
        self.assertEqual(respuesta.status_code, 200)

    def test_nombre_url_pagina_inicio(self):
        self.assertEqual(self.respuesta.status_code, 200)

    def test_plantilla_pagina_inicio(self):
        self.assertTemplateUsed(self.respuesta, "inicio.html")
        self.assertTemplateUsed(self.respuesta, "_base.html")

    def test_contenido_pagina_inicio(self):
        self.assertContains(self.respuesta, "Página de inicio")

    def test_html_pagina_inicio(self):
        self.assertContains(self.respuesta, "<h1>Página de inicio</h1>", html=True, count=1)
        self.assertContains(self.respuesta, "<title>Inicio</title>", html=True)

    def test_contenido_incorrecto_pagina_inicio(self):
        self.assertNotContains(self.respuesta, "Hola, ¿estás perdido?")

    def test_url_resuelve_vista_inicio(self):
        vista = resolve("/")
        self.assertEqual(vista.func.view_class, VistaInicio)
        self.assertEqual(vista.url_name, "inicio")

    def test_pie_de_pagina(self):
        self.assertContains(self.respuesta, '<span id="anio"></span>', html=True)

    def test_favicon(self):
        self.assertContains(self.respuesta, "/static/img/favicon.svg")


class PruebasPaginaAcercaDe(SimpleTestCase):
    def setUp(self):
        url = reverse("acerca_de")
        self.respuesta = self.client.get(url)

    def test_url_existe_en_ubicacion_correcta(self):
        respuesta = self.client.get("/acerca-de/")
        self.assertEqual(respuesta.status_code, 200)

    def test_plantilla_acerca_de(self):
        self.assertTemplateUsed(self.respuesta, "acerca_de.html")
        self.assertContains(self.respuesta, "<h1>Acerca de</h1>", html=True)

    def test_url_resuelve_vista_acerca_de(self):
        vista = resolve("/acerca-de/")
        self.assertEqual(vista.func.view_class, VistaAcercaDe)

    def test_archivos_estaticos(self):
        self.assertContains(self.respuesta, "bootstrap.min.css")
        self.assertContains(self.respuesta, "/static/css/base.css")
        self.assertContains(self.respuesta, "/static/js/base.js")
        self.assertContains(self.respuesta, "/static/img/logo.svg", count=2)

    def test_css_propio(self):
        self.assertContains(self.respuesta, "paginas/css/acerca_de.css")
