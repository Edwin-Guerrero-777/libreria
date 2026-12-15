import stripe
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.mail import send_mail
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.views.generic import ListView, TemplateView

from libros.models import Libro

from .models import Orden


def cliente_stripe():
    return stripe.StripeClient(settings.STRIPE_SECRET_KEY)


def enviar_confirmacion(orden):
    """Correo al comprador cuando su pago queda confirmado."""
    send_mail(
        subject="[Librería] Recibimos tu pago",
        message=(
            f"Hola, {orden.comprador.username}:\n\n"
            f"Recibimos tu pago de ${orden.precio} por «{orden.libro.titulo}».\n"
            "Ya aparece como pagado en Mis compras.\n\n"
            "Gracias por tu compra en la Librería."
        ),
        from_email=None,  # usa DEFAULT_FROM_EMAIL
        recipient_list=[orden.comprador.email],
        fail_silently=True,  # el pago ya está registrado; un fallo del correo no lo deshace
    )


class VistaComprarLibro(LoginRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        libro = get_object_or_404(Libro, pk=pk)
        ya_pagado = Orden.objects.filter(
            comprador=request.user, libro=libro, estado=Orden.Estado.PAGADA
        ).exists()
        if ya_pagado:
            messages.info(request, "Ya compraste este libro.")
            return redirect(libro)
        # El precio sale de la base de datos, nunca del formulario.
        orden = Orden.objects.create(
            comprador=request.user, libro=libro, precio=libro.precio
        )
        url_exito = request.build_absolute_uri(reverse("orden_exito"))
        sesion = cliente_stripe().v1.checkout.sessions.create(
            params={
                "mode": "payment",
                "line_items": [
                    {
                        "price_data": {
                            "currency": "mxn",
                            "unit_amount": int(orden.precio * 100),
                            "product_data": {"name": libro.titulo},
                        },
                        "quantity": 1,
                    }
                ],
                "customer_email": request.user.email,
                "client_reference_id": str(orden.id),
                "success_url": url_exito + "?session_id={CHECKOUT_SESSION_ID}",
                "cancel_url": request.build_absolute_uri(libro.get_absolute_url()),
            }
        )
        orden.sesion_stripe = sesion.id
        orden.save()
        return redirect(sesion.url)


@csrf_exempt
@require_POST
def webhook_stripe(request):
    try:
        evento = cliente_stripe().construct_event(
            request.body,
            request.headers.get("Stripe-Signature"),
            settings.STRIPE_WEBHOOK_SECRET,
        )
    except (ValueError, stripe.SignatureVerificationError):
        return HttpResponseBadRequest()

    if evento.type == "checkout.session.completed":
        sesion = evento.data.object
        if sesion.payment_status == "paid":
            actualizadas = Orden.objects.filter(
                sesion_stripe=sesion.id, estado=Orden.Estado.PENDIENTE
            ).update(estado=Orden.Estado.PAGADA, fecha_pago=timezone.now())
            # Solo el primer aviso cambia la orden; si Stripe repite el evento,
            # no se actualiza nada y por eso tampoco se manda otro correo.
            if actualizadas:
                orden = (
                    Orden.objects.select_related("libro", "comprador")
                    .filter(sesion_stripe=sesion.id)
                    .first()
                )
                enviar_confirmacion(orden)
    return HttpResponse()


class VistaOrdenExito(LoginRequiredMixin, TemplateView):
    template_name = "ordenes/exito.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["orden"] = Orden.objects.filter(
            comprador=self.request.user,
            sesion_stripe=self.request.GET.get("session_id", ""),
        ).first()
        return context


class VistaMisOrdenes(LoginRequiredMixin, ListView):
    template_name = "ordenes/mis_ordenes.html"
    context_object_name = "ordenes"

    def get_queryset(self):
        return Orden.objects.filter(comprador=self.request.user).select_related("libro")
