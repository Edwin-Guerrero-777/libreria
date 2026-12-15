from django.contrib.postgres.operations import UnaccentExtension
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("libros", "0003_alter_resena_options"),
    ]

    operations = [
        UnaccentExtension(),
    ]
