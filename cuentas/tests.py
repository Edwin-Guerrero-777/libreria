import datetime

from django.contrib.auth import get_user_model
from django.test import TestCase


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
