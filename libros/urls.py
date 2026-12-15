from django.urls import path

from .views import (
    VistaDetalleLibro,
    VistaEditarResena,
    VistaListaLibros,
    VistaNuevaResena,
)

urlpatterns = [
    path("", VistaListaLibros.as_view(), name="lista_libros"),
    path("<uuid:pk>/", VistaDetalleLibro.as_view(), name="detalle_libro"),
    path("<uuid:pk>/resena/", VistaNuevaResena.as_view(), name="nueva_resena"),
    path(
        "resenas/<int:pk>/editar/",
        VistaEditarResena.as_view(),
        name="editar_resena",
    ),
]
