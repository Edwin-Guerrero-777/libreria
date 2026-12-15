from django import forms

from .models import Resena


class FormularioResena(forms.ModelForm):
    calificacion = forms.TypedChoiceField(
        label="Calificación",
        choices=Resena.CALIFICACIONES,
        coerce=int,
        widget=forms.RadioSelect,
    )

    class Meta:
        model = Resena
        fields = ["calificacion", "comentario"]
        labels = {"comentario": "Tu reseña"}
        widgets = {"comentario": forms.Textarea(attrs={"rows": 3})}
