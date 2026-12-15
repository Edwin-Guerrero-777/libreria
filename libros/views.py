from decimal import Decimal, InvalidOperation

from django.contrib.auth.mixins import (
    LoginRequiredMixin,
    PermissionRequiredMixin,
    UserPassesTestMixin,
)
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Avg, Q
from django.shortcuts import get_object_or_404
from django.utils.http import urlencode
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from .forms import FormularioResena
from .models import Libro, Resena


class VistaListaLibros(ListView):
    model = Libro
    context_object_name = "libros"
    template_name = "libros/lista_libros.html"

    def get_queryset(self):
        # Una sola consulta: el promedio de cada libro se calcula en la base.
        return Libro.objects.annotate(
            promedio=Avg("resenas__calificacion")
        ).order_by("titulo")


class VistaDetalleLibro(DetailView):
    model = Libro
    context_object_name = "libro"
    template_name = "libros/detalle_libro.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["ya_reseno"] = (
            self.request.user.is_authenticated
            and self.object.resenas.filter(autor=self.request.user).exists()
        )
        context["form"] = FormularioResena()
        context["ya_compro"] = (
            self.request.user.is_authenticated
            and self.object.ordenes.filter(
                comprador=self.request.user, estado="pagada"
            ).exists()
        )
        return context


class VistaNuevoLibro(PermissionRequiredMixin, CreateView):
    model = Libro
    fields = ["titulo", "autor", "precio", "portada"]
    template_name = "libros/nuevo_libro.html"
    permission_required = "libros.add_libro"


class VistaEditarLibro(PermissionRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Libro
    fields = ["titulo", "autor", "precio", "portada"]
    template_name = "libros/editar_libro.html"
    permission_required = "libros.change_libro"
    success_message = "Se actualizó el libro."


class VistaNuevaResena(LoginRequiredMixin, CreateView):
    model = Resena
    form_class = FormularioResena
    template_name = "libros/detalle_libro.html"
    http_method_names = ["post"]

    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)
        self.libro = get_object_or_404(Libro, pk=kwargs["pk"])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["libro"] = self.libro
        return context

    def form_valid(self, form):
        if self.libro.resenas.filter(autor=self.request.user).exists():
            form.add_error(None, "Ya escribiste una reseña de este libro.")
            return self.form_invalid(form)
        form.instance.libro = self.libro
        form.instance.autor = self.request.user
        return super().form_valid(form)


class VistaEditarResena(
    LoginRequiredMixin, UserPassesTestMixin, SuccessMessageMixin, UpdateView
):
    model = Resena
    form_class = FormularioResena
    template_name = "libros/editar_resena.html"
    success_message = "Se actualizó la reseña."

    def test_func(self):
        # Solo el autor puede editar su reseña; moderar es solo eliminar.
        return self.get_object().autor == self.request.user


class VistaEliminarResena(
    LoginRequiredMixin, UserPassesTestMixin, SuccessMessageMixin, DeleteView
):
    model = Resena
    template_name = "libros/eliminar_resena.html"
    success_message = "Se eliminó la reseña."

    def test_func(self):
        usuario = self.request.user
        return self.get_object().autor == usuario or usuario.has_perm(
            "libros.moderar_resenas"
        )

    def get_success_url(self):
        return self.object.libro.get_absolute_url()


MAXIMO_PRECIO = Decimal("9999.99")  # lo más que cabe en el campo precio


class VistaBusqueda(ListView):
    context_object_name = "libros"
    template_name = "libros/busqueda.html"
    paginate_by = 10

    def leer_maximo(self):
        """El precio de ?max=, o None si falta o no es un número válido."""
        texto = self.request.GET.get("max", "").strip()
        try:
            valor = Decimal(texto)
        except InvalidOperation:
            return None
        if not valor.is_finite() or valor < 0:
            return None
        return min(valor, MAXIMO_PRECIO).quantize(Decimal("0.01"))

    def get_queryset(self):
        self.consulta = self.request.GET.get("q", "").strip()
        self.maximo = self.leer_maximo()
        if not self.consulta:
            return Libro.objects.none()
        libros = Libro.objects.filter(
            Q(titulo__unaccent__icontains=self.consulta)
            | Q(autor__unaccent__icontains=self.consulta)
        ).annotate(promedio=Avg("resenas__calificacion")).order_by("titulo")
        if self.maximo is not None:
            libros = libros.filter(precio__lte=self.maximo)
        return libros

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        maximo_texto = "" if self.maximo is None else str(self.maximo)
        parametros = {"q": self.consulta, "max": maximo_texto}
        context["consulta"] = self.consulta
        context["maximo_texto"] = maximo_texto
        # Para que los enlaces de paginación conserven la búsqueda.
        context["parametros"] = urlencode({k: v for k, v in parametros.items() if v})
        return context
