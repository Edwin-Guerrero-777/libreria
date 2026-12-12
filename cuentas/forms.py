from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm


class FormularioCreacionUsuario(AdminUserCreationForm):
    class Meta:
        model = get_user_model()
        fields = ("email", "username", "fecha_nacimiento")


class FormularioCambioUsuario(UserChangeForm):
    class Meta:
        model = get_user_model()
        fields = ("email", "username", "fecha_nacimiento")
