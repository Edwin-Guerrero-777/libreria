from django.contrib import admin
from django.utils.html import format_html

from .models import Libro, Resena


class ResenaInline(admin.TabularInline):
    model = Resena
    extra = 0
    readonly_fields = ["fecha"]


@admin.register(Libro)
class LibroAdmin(admin.ModelAdmin):
    list_display = ["miniatura", "titulo", "autor", "precio"]
    search_fields = ["titulo", "autor"]
    inlines = [ResenaInline]

    @admin.display(description="Portada")
    def miniatura(self, obj):
        return format_html('<img src="{}" width="30" alt="">', obj.portada_url)
