# Librería

Proyecto de Django para el curso Desarrollo Web FullStack 2.
Corre con Docker Compose (Django + PostgreSQL) e incluye registro con correo
y con cuentas de GitHub, Google, Discord y GitLab (django-allauth).

## Requisitos

- Git
- Docker con Docker Compose

## Cómo arrancar el proyecto

1. Clona el repositorio y entra a la carpeta:

        git clone https://github.com/Edwin-Guerrero-777/libreria.git libreria
        cd libreria

2. Copia el archivo de ejemplo. El archivo `.env` nunca se sube a Git:

        cp .env.ejemplo .env

3. Genera una clave secreta y pégala en `.env`, después de `SECRET_KEY=`:

        python3 -c "import secrets; print(secrets.token_urlsafe(50))"

4. (Opcional) Si quieres el ingreso con redes sociales, llena en `.env` el
   `CLIENT_ID` y el `SECRET` de cada proveedor. La URL de callback de cada uno es
   `http://127.0.0.1:PUERTO/cuentas/PROVEEDOR/login/callback/`
   (por ejemplo, `.../cuentas/github/login/callback/`). Si un proveedor no tiene
   `CLIENT_ID`, su botón no aparece.

5. Construye y levanta los contenedores:

        docker compose up -d --build

6. Crea las tablas y un superusuario:

        docker compose exec web python manage.py migrate
        docker compose exec web python manage.py createsuperuser

7. Abre `http://127.0.0.1:8000` (o el puerto que hayas puesto en `PUERTO`).
   Usa `127.0.0.1`, no `localhost`, para que coincidan las URLs de callback.

## Variables de entorno

| Variable | Para qué sirve |
|---|---|
| `DEBUG` | `True` en desarrollo. Si no existe, vale `False`. |
| `SECRET_KEY` | Clave secreta de Django. No tiene valor por defecto. |
| `DATABASE_URL` | Conexión a PostgreSQL en una sola URL. |
| `POSTGRES_PASSWORD` | Contraseña con la que se crea la base la primera vez. |
| `PUERTO` | Puerto de tu computadora donde se publica la web. |
| `*_CLIENT_ID` / `*_SECRET` | Llaves de cada proveedor social. |

## Cambiar el puerto

El puerto publicado es la variable `PUERTO`; si no está definida vale `8000`.
Por ejemplo, para usar el 8001, escribe `PUERTO=8001` en `.env` y aplica el cambio:

    docker compose up -d

Cada vez que cambies `.env` hay que ejecutar `docker compose up -d`.

## Pruebas

    docker compose exec web python manage.py test

## Seguridad

- `.env` está en `.gitignore` y en `.dockerignore`: no llega al repositorio
  ni a la imagen.
- Si un secreto se sube por error, hay que cambiarlo en el proveedor;
  borrarlo del último commit no basta.

## Correos

Al registrarse, el usuario debe confirmar su correo antes de entrar. Hay correos
de confirmación, de reinicio de contraseña y de aviso de cambio, todos en texto
y en HTML (`templates/account/email/`).

- Sin configurar nada, los correos salen por la consola:
  `docker compose logs web`.
- Para enviarlos de verdad con OCI Email Delivery, agrega a `.env` las variables
  `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_SSL`, `EMAIL_HOST_USER`,
  `EMAIL_HOST_PASSWORD` y `DEFAULT_FROM_EMAIL` (hay un ejemplo comentado en
  `.env.ejemplo`) y aplica con `docker compose up -d`.
- La contraseña SMTP va entre comillas simples en `.env`, porque Docker Compose
  interpreta el `$`.
- Prueba la configuración con:

        docker compose exec web python manage.py sendtestemail tu-correo@ejemplo.com

- Los usuarios que ya existían antes de exigir la confirmación deben marcar su
  correo como verificado desde el admin (Cuentas › Direcciones de correo
  electrónico).

## Libros, portadas y permisos

- Catálogo de libros en `/libros/`; cada libro y cada reseña usan un identificador UUID o numérico, y un lector solo puede escribir una reseña por libro.
- Las portadas se suben a `media/` (fuera de git y de Docker) y no pueden pasar de 2 MB.
- Los permisos viven en grupos, que son datos y no viajan con `git push`. Después de `migrate`, créalos con:

        docker compose exec web python manage.py crear_grupos

  - **Catálogo**: agregar, cambiar y ver libros.
  - **Moderación**: eliminar cualquier reseña (`libros.moderar_resenas`).

## Búsquedas, órdenes y pagos

- **Búsqueda** (`/libros/buscar/?q=`): busca en título y autor sin distinguir mayúsculas ni acentos (extensión `unaccent` de PostgreSQL, instalada por la migración `libros/0004_unaccent`), con 10 resultados por página y un precio máximo opcional (`&max=200`). Los enlaces de paginación conservan la búsqueda.
- **Compras** con Stripe Checkout en modo de prueba: la orden guarda el precio de la base de datos, nunca el del formulario, y se marca como pagada solo cuando llega el webhook `checkout.session.completed` con firma válida. "Mis compras" (`/ordenes/`) muestra solo las órdenes del usuario. Si el libro ya está pagado se muestra "Ya lo compraste", y al pagarse se envía un correo de confirmación.

### Configurar Stripe (desarrollo)

1. Crea una cuenta en dashboard.stripe.com y trabaja en el entorno de prueba (sandbox).
2. Copia la clave secreta (`sk_test_...`, en Desarrolladores → Claves de API) en `.env` como `STRIPE_SECRET_KEY`. Nunca la subas a Git.
3. Obtén el secreto del webhook y guárdalo en `.env` como `STRIPE_WEBHOOK_SECRET`: `docker compose run --rm stripe listen --print-secret`
4. Ejecuta `docker compose up -d`. El servicio `stripe` reenvía los eventos a `web:8000/ordenes/webhook/`.
5. Tarjetas de prueba (cualquier fecha futura y CVC): `4242 4242 4242 4242` (aprobada) y `4000 0000 0000 0002` (rechazada).
