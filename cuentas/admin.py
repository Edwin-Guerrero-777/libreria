from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

from .forms import FormularioCambioUsuario, FormularioCreacionUsuarioAdmin

UsuarioPersonalizado = get_user_model()


@admin.register(UsuarioPersonalizado)
class UsuarioPersonalizadoAdmin(UserAdmin):
    add_form = FormularioCreacionUsuarioAdmin
    form = FormularioCambioUsuario
    model = UsuarioPersonalizado
    list_display = ["email", "username", "fecha_nacimiento", "is_superuser"]
    fieldsets = UserAdmin.fieldsets + (
        ("Datos adicionales", {"fields": ("fecha_nacimiento",)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {"fields": ("email", "fecha_nacimiento")}),
    )
