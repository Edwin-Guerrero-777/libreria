from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError

GRUPOS = {
    "Catálogo": ["add_libro", "change_libro", "view_libro"],
    "Moderación": ["moderar_resenas"],
}


class Command(BaseCommand):
    help = "Crea los grupos Catálogo y Moderación con sus permisos (se puede repetir)."

    def handle(self, *args, **opciones):
        for nombre, codigos in GRUPOS.items():
            permisos = Permission.objects.filter(
                content_type__app_label="libros", codename__in=codigos
            )
            if permisos.count() != len(codigos):
                raise CommandError("Faltan permisos: ejecuta primero migrate.")
            grupo, creado = Group.objects.get_or_create(name=nombre)
            grupo.permissions.set(permisos)
            estado = "Creado" if creado else "Ya existía"
            self.stdout.write(
                self.style.SUCCESS(f"{estado}: {nombre} ({', '.join(sorted(codigos))})")
            )
