import io
import os
import shutil
import tempfile
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.http import urlencode
from PIL import Image

from .models import Libro, Resena


class PruebasLibros(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.lectora = get_user_model().objects.create_user(
            username="lectora", email="lectora@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.libro = Libro.objects.create(
            titulo="Pedro Páramo", autor="Juan Rulfo", precio="189.00"
        )
        cls.resena = Resena.objects.create(
            libro=cls.libro,
            autor=cls.lectora,
            calificacion=5,
            comentario="Una obra maestra.",
        )

    def test_libro(self):
        self.assertEqual(str(self.libro), "Pedro Páramo")
        self.assertEqual(self.libro.autor, "Juan Rulfo")
        self.assertEqual(str(self.libro.precio), "189.00")
        self.assertEqual(self.libro.calificacion_promedio(), 5)

    def test_lista_libros(self):
        respuesta = self.client.get(reverse("lista_libros"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Pedro Páramo")
        self.assertTemplateUsed(respuesta, "libros/lista_libros.html")

    def test_lista_muestra_el_promedio(self):
        respuesta = self.client.get(reverse("lista_libros"))
        self.assertContains(respuesta, "5.0")
        self.assertEqual(respuesta.context["libros"][0].promedio, 5)

    def test_lista_sin_resenas_no_muestra_promedio(self):
        Libro.objects.create(titulo="Aura", autor="Carlos Fuentes", precio="159.00")
        respuesta = self.client.get(reverse("lista_libros"))
        aura = [l for l in respuesta.context["libros"] if l.titulo == "Aura"][0]
        self.assertIsNone(aura.promedio)

    def test_detalle_libro(self):
        respuesta = self.client.get(self.libro.get_absolute_url())
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Juan Rulfo")
        self.assertContains(respuesta, "Una obra maestra.")
        self.assertContains(respuesta, "Inicia sesión")
        self.assertTemplateUsed(respuesta, "libros/detalle_libro.html")

    def test_libro_inexistente(self):
        respuesta = self.client.get("/libros/12345678-1234-1234-1234-123456789012/")
        self.assertEqual(respuesta.status_code, 404)

    def test_la_base_impide_dos_resenas_del_mismo_lector(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Resena.objects.create(
                    libro=self.libro,
                    autor=self.lectora,
                    calificacion=1,
                    comentario="Otra vez.",
                )
        self.assertEqual(Resena.objects.count(), 1)


class PruebasResenas(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.lector = get_user_model().objects.create_user(
            username="lector", email="lector@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.libro = Libro.objects.create(titulo="Aura", autor="Carlos Fuentes", precio="159.00")
        cls.url = reverse("nueva_resena", args=[cls.libro.pk])
        cls.datos = {"calificacion": "4", "comentario": "Breve y extraña."}

    def test_sin_sesion_redirige_al_login(self):
        respuesta = self.client.post(self.url, self.datos)
        url_login = f"{reverse('account_login')}?{urlencode({'next': self.url})}"
        self.assertRedirects(respuesta, url_login)
        self.assertEqual(Resena.objects.count(), 0)

    def test_publicar_resena(self):
        self.client.force_login(self.lector)
        respuesta = self.client.post(self.url, self.datos)
        self.assertRedirects(respuesta, self.libro.get_absolute_url())
        resena = Resena.objects.get()
        self.assertEqual(resena.autor, self.lector)
        self.assertEqual(resena.libro, self.libro)
        self.assertEqual(resena.calificacion, 4)

    def test_solo_una_resena_por_lector(self):
        self.client.force_login(self.lector)
        self.client.post(self.url, self.datos)
        respuesta = self.client.post(self.url, self.datos)
        self.assertContains(respuesta, "Ya escribiste una reseña de este libro.")
        self.assertEqual(Resena.objects.count(), 1)

    def test_get_no_permitido(self):
        self.client.force_login(self.lector)
        respuesta = self.client.get(self.url)
        self.assertEqual(respuesta.status_code, 405)


class PruebasEdicionDeResenas(TestCase):
    @classmethod
    def setUpTestData(cls):
        Usuario = get_user_model()
        cls.autora = Usuario.objects.create_user(
            username="autora", email="autora@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.otro = Usuario.objects.create_user(
            username="otro", email="otro@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.libro = Libro.objects.create(titulo="Aura", autor="Carlos Fuentes", precio="159.00")
        cls.resena = Resena.objects.create(
            libro=cls.libro, autor=cls.autora, calificacion=4, comentario="Breve y extraña."
        )
        cls.url = reverse("editar_resena", args=[cls.resena.pk])
        cls.cambios = {"calificacion": "2", "comentario": "Cambié de opinión."}

    def test_anonimo_va_al_login(self):
        respuesta = self.client.get(self.url)
        url_login = f"{reverse('account_login')}?{urlencode({'next': self.url})}"
        self.assertRedirects(respuesta, url_login)

    def test_la_autora_edita_su_resena(self):
        self.client.force_login(self.autora)
        respuesta = self.client.get(self.url)
        self.assertContains(respuesta, "Breve y extraña.")
        respuesta = self.client.post(self.url, self.cambios, follow=True)
        self.assertRedirects(respuesta, self.libro.get_absolute_url())
        self.assertContains(respuesta, "Se actualizó la reseña.")
        self.resena.refresh_from_db()
        self.assertEqual(self.resena.calificacion, 2)
        self.assertEqual(self.resena.comentario, "Cambié de opinión.")

    def test_otro_lector_no_puede_editarla(self):
        self.client.force_login(self.otro)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.post(self.url, self.cambios).status_code, 403)
        self.resena.refresh_from_db()
        self.assertEqual(self.resena.calificacion, 4)

    def test_el_boton_editar_solo_lo_ve_la_autora(self):
        self.client.force_login(self.otro)
        respuesta = self.client.get(self.libro.get_absolute_url())
        self.assertNotContains(respuesta, self.url)
        self.client.force_login(self.autora)
        respuesta = self.client.get(self.libro.get_absolute_url())
        self.assertContains(respuesta, self.url)


MEDIA_DE_PRUEBA = tempfile.mkdtemp()


def imagen_de_prueba(nombre="portada.jpg"):
    archivo = io.BytesIO()
    Image.new("RGB", (40, 60), "brown").save(archivo, "JPEG")
    return SimpleUploadedFile(nombre, archivo.getvalue(), content_type="image/jpeg")


@override_settings(MEDIA_ROOT=MEDIA_DE_PRUEBA)
class PruebasPortadas(TestCase):
    @classmethod
    def setUpTestData(cls):
        Usuario = get_user_model()
        cls.empleada = Usuario.objects.create_user(
            username="empleada", email="empleada@ejemplo.mx", password="Clave-segura-2026",
            is_staff=True,
        )
        cls.lector = Usuario.objects.create_user(
            username="lector", email="lector@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.url = reverse("nuevo_libro")
        cls.datos = {"titulo": "Balún Canán", "autor": "Rosario Castellanos", "precio": "199.00"}

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_DE_PRUEBA, ignore_errors=True)

    def test_solo_el_personal_agrega_libros(self):
        self.client.force_login(self.lector)
        respuesta = self.client.get(self.url)
        self.assertEqual(respuesta.status_code, 403)

    def test_agregar_libro_con_portada(self):
        self.client.force_login(self.empleada)
        respuesta = self.client.post(self.url, {**self.datos, "portada": imagen_de_prueba()})
        libro = Libro.objects.get(titulo="Balún Canán")
        self.assertRedirects(respuesta, libro.get_absolute_url())
        self.assertTrue(libro.portada.name.startswith("portadas/"))
        respuesta = self.client.get(libro.get_absolute_url())
        self.assertContains(respuesta, libro.portada.url)

    def test_rechaza_archivo_que_no_es_imagen(self):
        self.client.force_login(self.empleada)
        falsa = SimpleUploadedFile("falsa.jpg", b"esto no es una imagen", content_type="image/jpeg")
        respuesta = self.client.post(self.url, {**self.datos, "portada": falsa})
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(Libro.objects.exists())

    def test_rechaza_portada_muy_grande(self):
        self.client.force_login(self.empleada)
        archivo = io.BytesIO()
        ruido = Image.frombytes("RGB", (1000, 1000), os.urandom(1000 * 1000 * 3))
        ruido.save(archivo, "PNG")
        grande = SimpleUploadedFile("grande.png", archivo.getvalue(), content_type="image/png")
        respuesta = self.client.post(self.url, {**self.datos, "portada": grande})
        self.assertContains(respuesta, "La portada no puede pesar más de 2 MB.")
        self.assertFalse(Libro.objects.exists())

    def test_validador_de_tamano(self):
        from .models import validar_tamano_portada

        validar_tamano_portada(SimpleNamespace(size=2 * 1024 * 1024))
        with self.assertRaises(ValidationError):
            validar_tamano_portada(SimpleNamespace(size=2 * 1024 * 1024 + 1))

    def test_libro_sin_portada_usa_la_imagen_generica(self):
        libro = Libro.objects.create(titulo="Aura", autor="Carlos Fuentes", precio="159.00")
        self.assertTrue(libro.portada_url.endswith("img/sin-portada.svg"))
        self.assertContains(self.client.get(libro.get_absolute_url()), "img/sin-portada.svg")
        self.assertContains(self.client.get(reverse("lista_libros")), "img/sin-portada.svg")

    def test_el_boton_agregar_solo_lo_ve_el_personal(self):
        self.client.force_login(self.lector)
        self.assertNotContains(self.client.get(reverse("lista_libros")), self.url)
        self.client.force_login(self.empleada)
        self.assertContains(self.client.get(reverse("lista_libros")), self.url)

    def test_el_admin_muestra_la_miniatura(self):
        admin = get_user_model().objects.create_superuser(
            username="jefa", email="jefa@ejemplo.mx", password="Clave-segura-2026"
        )
        Libro.objects.create(titulo="Aura", autor="Carlos Fuentes", precio="159.00")
        self.client.force_login(admin)
        respuesta = self.client.get(reverse("admin:libros_libro_changelist"))
        self.assertContains(respuesta, 'width="30"')
