import uuid

from django.conf import settings
from django.db import models

from libros.models import Libro


class Orden(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        PAGADA = "pagada", "Pagada"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    comprador = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="ordenes"
    )
    libro = models.ForeignKey(Libro, on_delete=models.PROTECT, related_name="ordenes")
    precio = models.DecimalField(max_digits=6, decimal_places=2)
    estado = models.CharField(max_length=10, choices=Estado, default=Estado.PENDIENTE)
    sesion_stripe = models.CharField("sesión de Stripe", max_length=255, blank=True)
    creada = models.DateTimeField(auto_now_add=True)
    fecha_pago = models.DateTimeField("fecha de pago", null=True, blank=True)

    class Meta:
        ordering = ["-creada"]
        verbose_name = "orden"
        verbose_name_plural = "órdenes"

    def __str__(self):
        return f"{self.libro} · {self.comprador}"
