import datetime

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import resolve, reverse

from .forms import FormularioCreacionUsuario
from .views import VistaRegistro


class PruebasUsuarioPersonalizado(TestCase):
    def test_crear_usuario(self):
        Usuario = get_user_model()
        usuario = Usuario.objects.create_user(
            username="ana",
            email="ana@ejemplo.mx",
            password="Clave-segura-2026",
        )
        self.assertEqual(usuario.username, "ana")
        self.assertEqual(usuario.email, "ana@ejemplo.mx")
        self.assertTrue(usuario.is_active)
        self.assertFalse(usuario.is_staff)
        self.assertFalse(usuario.is_superuser)
        self.assertIsNone(usuario.fecha_nacimiento)

    def test_crear_usuario_con_fecha_nacimiento(self):
        Usuario = get_user_model()
        usuario = Usuario.objects.create_user(
            username="luis",
            email="luis@ejemplo.mx",
            password="Clave-segura-2026",
            fecha_nacimiento=datetime.date(2000, 5, 17),
        )
        self.assertEqual(usuario.fecha_nacimiento, datetime.date(2000, 5, 17))

    def test_crear_superusuario(self):
        Usuario = get_user_model()
        admin = Usuario.objects.create_superuser(
            username="jefa",
            email="jefa@ejemplo.mx",
            password="Clave-segura-2026",
        )
        self.assertEqual(admin.username, "jefa")
        self.assertEqual(admin.email, "jefa@ejemplo.mx")
        self.assertTrue(admin.is_active)
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)


class PruebasRegistro(TestCase):
    def setUp(self):
        url = reverse("registro")
        self.respuesta = self.client.get(url)

    def test_plantilla_registro(self):
        self.assertEqual(self.respuesta.status_code, 200)
        self.assertTemplateUsed(self.respuesta, "registration/registro.html")
        self.assertContains(self.respuesta, "Registrarse")
        self.assertNotContains(self.respuesta, "Hola, ¿estás perdido?")

    def test_formulario_registro(self):
        formulario = self.respuesta.context.get("form")
        self.assertIsInstance(formulario, FormularioCreacionUsuario)
        self.assertContains(self.respuesta, "csrfmiddlewaretoken")
        self.assertContains(self.respuesta, "form-control")

    def test_url_resuelve_vista_registro(self):
        vista = resolve("/cuentas/registro/")
        self.assertEqual(vista.func.view_class, VistaRegistro)

    def test_registro_crea_usuario(self):
        respuesta = self.client.post(
            reverse("registro"),
            {
                "username": "lectora",
                "email": "lectora@ejemplo.mx",
                "password1": "Clave-segura-2026",
                "password2": "Clave-segura-2026",
            },
        )
        self.assertRedirects(respuesta, reverse("login"))
        usuario = get_user_model().objects.get(username="lectora")
        self.assertEqual(usuario.email, "lectora@ejemplo.mx")


class PruebasSesion(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = get_user_model().objects.create_user(
            username="lector",
            email="lector@ejemplo.mx",
            password="Clave-segura-2026",
        )

    def test_plantilla_login(self):
        respuesta = self.client.get("/cuentas/login/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertTemplateUsed(respuesta, "registration/login.html")

    def test_login_redirige_a_inicio(self):
        respuesta = self.client.post(
            reverse("login"),
            {"username": "lector", "password": "Clave-segura-2026"},
        )
        self.assertRedirects(respuesta, reverse("inicio"))

    def test_logout_con_get_no_permitido(self):
        respuesta = self.client.get("/cuentas/logout/")
        self.assertEqual(respuesta.status_code, 405)

    def test_logout_con_post_redirige_a_inicio(self):
        self.client.force_login(self.usuario)
        respuesta = self.client.post(reverse("logout"))
        self.assertRedirects(respuesta, reverse("inicio"))

    def test_inicio_con_sesion_muestra_hola(self):
        self.client.force_login(self.usuario)
        respuesta = self.client.get(reverse("inicio"))
        self.assertContains(respuesta, "Hola")

    def test_inicio_sin_sesion_no_muestra_hola(self):
        respuesta = self.client.get(reverse("inicio"))
        self.assertNotContains(respuesta, "Hola")
