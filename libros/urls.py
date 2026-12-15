from django.urls import path

from .views import (
    VistaBusqueda,
    VistaDetalleLibro,
    VistaEditarLibro,
    VistaEditarResena,
    VistaEliminarResena,
    VistaListaLibros,
    VistaNuevaResena,
    VistaNuevoLibro,
)

urlpatterns = [
    path("", VistaListaLibros.as_view(), name="lista_libros"),
    path("nuevo/", VistaNuevoLibro.as_view(), name="nuevo_libro"),
    path("buscar/", VistaBusqueda.as_view(), name="busqueda"),
    path("<uuid:pk>/", VistaDetalleLibro.as_view(), name="detalle_libro"),
    path("<uuid:pk>/editar/", VistaEditarLibro.as_view(), name="editar_libro"),
    path("<uuid:pk>/resena/", VistaNuevaResena.as_view(), name="nueva_resena"),
    path(
        "resenas/<int:pk>/editar/",
        VistaEditarResena.as_view(),
        name="editar_resena",
    ),
    path(
        "resenas/<int:pk>/eliminar/",
        VistaEliminarResena.as_view(),
        name="eliminar_resena",
    ),
]
