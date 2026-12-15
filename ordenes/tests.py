import hashlib
import hmac
import json
import time
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.http import urlencode

from libros.models import Libro

from .models import Orden

SECRETO_DE_PRUEBA = "whsec_prueba"


def firmar(cuerpo, secreto=SECRETO_DE_PRUEBA):
    marca = int(time.time())
    firma = hmac.new(
        secreto.encode(), f"{marca}.{cuerpo}".encode(), hashlib.sha256
    ).hexdigest()
    return f"t={marca},v1={firma}"


@override_settings(
    STRIPE_SECRET_KEY="sk_test_prueba", STRIPE_WEBHOOK_SECRET=SECRETO_DE_PRUEBA
)
class PruebasOrdenes(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.lectora = get_user_model().objects.create_user(
            username="lectora", email="lectora@ejemplo.mx", password="Clave-segura-2026"
        )
        cls.libro = Libro.objects.create(
            titulo="Aura", autor="Carlos Fuentes", precio="159.00"
        )
        cls.url = reverse("comprar_libro", args=[cls.libro.pk])
        cls.detalle = reverse("detalle_libro", args=[cls.libro.pk])

    def crear_orden(self, estado=Orden.Estado.PENDIENTE):
        return Orden.objects.create(
            comprador=self.lectora, libro=self.libro, precio="159.00",
            sesion_stripe="cs_test_123", estado=estado,
        )

    def simular_stripe(self, cliente_stripe):
        crear = cliente_stripe.return_value.v1.checkout.sessions.create
        crear.return_value = SimpleNamespace(
            id="cs_test_123", url="https://checkout.stripe.com/c/pay/cs_test_123"
        )
        return crear

    # ---- Compra
    def test_comprar_requiere_sesion(self):
        respuesta = self.client.post(self.url)
        url_login = f"{reverse('account_login')}?{urlencode({'next': self.url})}"
        self.assertRedirects(respuesta, url_login)
        self.assertFalse(Orden.objects.exists())

    def test_comprar_solo_por_post(self):
        self.client.force_login(self.lectora)
        self.assertEqual(self.client.get(self.url).status_code, 405)

    @patch("ordenes.views.cliente_stripe")
    def test_comprar_crea_orden_y_redirige_a_stripe(self, cliente_stripe):
        crear = self.simular_stripe(cliente_stripe)
        self.client.force_login(self.lectora)
        respuesta = self.client.post(self.url)
        self.assertRedirects(
            respuesta, "https://checkout.stripe.com/c/pay/cs_test_123",
            fetch_redirect_response=False,
        )
        orden = Orden.objects.get()
        self.assertEqual(orden.estado, Orden.Estado.PENDIENTE)
        self.assertEqual(orden.sesion_stripe, "cs_test_123")
        parametros = crear.call_args.kwargs["params"]
        self.assertEqual(parametros["line_items"][0]["price_data"]["unit_amount"], 15900)
        self.assertEqual(parametros["client_reference_id"], str(orden.id))

    @patch("ordenes.views.cliente_stripe")
    def test_el_precio_no_se_toma_del_formulario(self, cliente_stripe):
        crear = self.simular_stripe(cliente_stripe)
        self.client.force_login(self.lectora)
        self.client.post(self.url, {"precio": "1.00", "unit_amount": "100"})
        self.assertEqual(Orden.objects.get().precio, Decimal("159.00"))
        parametros = crear.call_args.kwargs["params"]
        self.assertEqual(parametros["line_items"][0]["price_data"]["unit_amount"], 15900)

    # ---- Reto: "Ya lo compraste"
    @patch("ordenes.views.cliente_stripe")
    def test_no_se_vuelve_a_comprar_un_libro_ya_pagado(self, cliente_stripe):
        self.crear_orden(Orden.Estado.PAGADA)
        self.client.force_login(self.lectora)
        respuesta = self.client.post(self.url)
        self.assertRedirects(respuesta, self.libro.get_absolute_url())
        cliente_stripe.assert_not_called()
        self.assertEqual(Orden.objects.count(), 1)

    def test_el_detalle_dice_ya_lo_compraste_solo_si_esta_pagada(self):
        self.client.force_login(self.lectora)
        orden = self.crear_orden()
        respuesta = self.client.get(self.detalle)
        self.assertContains(respuesta, "Comprar</button>")
        self.assertNotContains(respuesta, "Ya lo compraste")
        orden.estado = Orden.Estado.PAGADA
        orden.save()
        respuesta = self.client.get(self.detalle)
        self.assertContains(respuesta, "Ya lo compraste")
        self.assertNotContains(respuesta, "Comprar</button>")

    def test_el_anonimo_ve_el_enlace_para_iniciar_sesion(self):
        respuesta = self.client.get(self.detalle)
        self.assertContains(respuesta, "para comprar")
        self.assertNotContains(respuesta, "Comprar</button>")

    # ---- Webhook
    def enviar_evento(self, cuerpo, firma):
        return self.client.post(
            reverse("webhook_stripe"), cuerpo,
            content_type="application/json", headers={"Stripe-Signature": firma},
        )

    def evento(self, estado_pago="paid"):
        return json.dumps({
            "id": "evt_prueba",
            "object": "event",
            "type": "checkout.session.completed",
            "data": {"object": {
                "object": "checkout.session",
                "id": "cs_test_123",
                "payment_status": estado_pago,
            }},
        })

    def test_webhook_marca_la_orden_como_pagada(self):
        orden = self.crear_orden()
        cuerpo = self.evento()
        respuesta = self.enviar_evento(cuerpo, firmar(cuerpo))
        self.assertEqual(respuesta.status_code, 200)
        orden.refresh_from_db()
        self.assertEqual(orden.estado, Orden.Estado.PAGADA)
        self.assertIsNotNone(orden.fecha_pago)

    def test_webhook_rechaza_firma_falsa(self):
        orden = self.crear_orden()
        cuerpo = self.evento()
        respuesta = self.enviar_evento(cuerpo, firmar(cuerpo, "whsec_otro"))
        self.assertEqual(respuesta.status_code, 400)
        orden.refresh_from_db()
        self.assertEqual(orden.estado, Orden.Estado.PENDIENTE)
        self.assertEqual(len(mail.outbox), 0)

    def test_webhook_sin_firma_se_rechaza(self):
        respuesta = self.client.post(
            reverse("webhook_stripe"), self.evento(), content_type="application/json"
        )
        self.assertEqual(respuesta.status_code, 400)

    def test_webhook_ignora_un_pago_que_no_llego(self):
        orden = self.crear_orden()
        cuerpo = self.evento("unpaid")
        self.enviar_evento(cuerpo, firmar(cuerpo))
        orden.refresh_from_db()
        self.assertEqual(orden.estado, Orden.Estado.PENDIENTE)
        self.assertEqual(len(mail.outbox), 0)

    def test_webhook_repetido_no_cambia_la_fecha(self):
        orden = self.crear_orden()
        cuerpo = self.evento()
        self.enviar_evento(cuerpo, firmar(cuerpo))
        orden.refresh_from_db()
        primera_fecha = orden.fecha_pago
        self.enviar_evento(cuerpo, firmar(cuerpo))
        orden.refresh_from_db()
        self.assertEqual(orden.fecha_pago, primera_fecha)

    # ---- Reto: correo de confirmación (y qué pasa si el evento llega dos veces)
    def test_el_webhook_manda_un_solo_correo_aunque_el_evento_se_repita(self):
        self.crear_orden()
        cuerpo = self.evento()
        self.enviar_evento(cuerpo, firmar(cuerpo))
        self.enviar_evento(cuerpo, firmar(cuerpo))
        self.assertEqual(len(mail.outbox), 1)
        correo = mail.outbox[0]
        self.assertEqual(correo.to, ["lectora@ejemplo.mx"])
        self.assertIn("Aura", correo.body)
        self.assertIn("159.00", correo.body)

    # ---- Página de éxito y Mis compras
    def test_la_pagina_de_exito_no_marca_la_orden_como_pagada(self):
        orden = self.crear_orden()
        self.client.force_login(self.lectora)
        respuesta = self.client.get(reverse("orden_exito"), {"session_id": "cs_test_123"})
        self.assertContains(respuesta, "Estamos confirmando tu pago")
        orden.refresh_from_db()
        self.assertEqual(orden.estado, Orden.Estado.PENDIENTE)

    def test_mis_compras_solo_muestra_las_propias(self):
        self.crear_orden()
        otro = get_user_model().objects.create_user(
            username="otro", email="otro@ejemplo.mx", password="Clave-segura-2026"
        )
        self.client.force_login(otro)
        respuesta = self.client.get(reverse("mis_ordenes"))
        self.assertContains(respuesta, "Todavía no has comprado ningún libro.")
        self.client.force_login(self.lectora)
        respuesta = self.client.get(reverse("mis_ordenes"))
        self.assertContains(respuesta, "Aura")

    def test_mis_compras_requiere_sesion(self):
        url = reverse("mis_ordenes")
        respuesta = self.client.get(url)
        url_login = f"{reverse('account_login')}?{urlencode({'next': url})}"
        self.assertRedirects(respuesta, url_login)
