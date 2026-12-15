from django.urls import path

from .views import VistaComprarLibro, VistaMisOrdenes, VistaOrdenExito, webhook_stripe

urlpatterns = [
    path("", VistaMisOrdenes.as_view(), name="mis_ordenes"),
    path("comprar/<uuid:pk>/", VistaComprarLibro.as_view(), name="comprar_libro"),
    path("exito/", VistaOrdenExito.as_view(), name="orden_exito"),
    path("webhook/", webhook_stripe, name="webhook_stripe"),
]
