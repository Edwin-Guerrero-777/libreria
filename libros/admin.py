from django.contrib import admin

from .models import Libro, Resena


class ResenaInline(admin.TabularInline):
    model = Resena
    extra = 0
    readonly_fields = ["fecha"]


@admin.register(Libro)
class LibroAdmin(admin.ModelAdmin):
    list_display = ["titulo", "autor", "precio"]
    search_fields = ["titulo", "autor"]
    inlines = [ResenaInline]
