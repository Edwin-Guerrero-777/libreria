import uuid

from django.conf import settings
from django.db import models
from django.db.models import Avg
from django.urls import reverse


class Libro(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    titulo = models.CharField("título", max_length=200)
    autor = models.CharField(max_length=200)
    precio = models.DecimalField(max_digits=6, decimal_places=2)

    class Meta:
        ordering = ["titulo"]

    def __str__(self):
        return self.titulo

    def get_absolute_url(self):
        return reverse("detalle_libro", args=[str(self.id)])

    def calificacion_promedio(self):
        return self.resenas.aggregate(Avg("calificacion"))["calificacion__avg"]


class Resena(models.Model):
    CALIFICACIONES = [(n, "★" * n) for n in range(1, 6)]

    libro = models.ForeignKey(Libro, on_delete=models.CASCADE, related_name="resenas")
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    calificacion = models.PositiveSmallIntegerField(
        "calificación", choices=CALIFICACIONES
    )
    comentario = models.CharField(max_length=1000)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha"]
        verbose_name = "reseña"
        verbose_name_plural = "reseñas"
        constraints = [
            models.UniqueConstraint(
                fields=["libro", "autor"], name="una_resena_por_lector"
            )
        ]

    def __str__(self):
        return self.comentario

    def get_absolute_url(self):
        return self.libro.get_absolute_url()
