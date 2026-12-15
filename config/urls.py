from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("cuentas/", include("allauth.urls")),
    path("libros/", include("libros.urls")),
    path("", include("paginas.urls")),
]
