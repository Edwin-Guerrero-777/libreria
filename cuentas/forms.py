from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    AdminUserCreationForm,
    UserChangeForm,
    UserCreationForm,
)


class FormularioCreacionUsuario(UserCreationForm):
    class Meta:
        model = get_user_model()
        fields = ("email", "username", "fecha_nacimiento")


class FormularioCreacionUsuarioAdmin(AdminUserCreationForm):
    class Meta:
        model = get_user_model()
        fields = ("email", "username", "fecha_nacimiento")


class FormularioCambioUsuario(UserChangeForm):
    class Meta:
        model = get_user_model()
        fields = ("email", "username", "fecha_nacimiento")
