# ObrasAIR — Documento de traspaso completo

> **Propósito:** permitir que un agente de IA (pensado para Claude) trabaje sobre
> este proyecto **sin tener acceso al repositorio**. Aquí está todo: producto,
> arquitectura, configuración, modelo de datos, rutas, formularios, plantillas,
> estilos, estado real, deuda técnica, backlog y **el código fuente completo** en
> el Anexo A.
>
> **Fecha del traspaso:** 30 de noviembre de 2026.
> **Repositorio:** `ObrasAIR-Django` (rama `main`).
> **Ubicación local de referencia:** `C:\Users\ARLEY\OneDrive\Documentos\.github\ObrasAIR-Django`.

---

## 0. Reglas duras para el agente (leer primero)

1. **El proyecto se ejecuta desde `ObrasAIR/`**, la carpeta que contiene
   `manage.py`. La raíz del repo solo tiene `README.md`, `requirements.txt`,
   `venv/` y este documento.
2. **La base de datos es MySQL/MariaDB**, no SQLite. `db.sqlite3` es un archivo
   muerto que quedó de una etapa anterior.
3. **La fuente de verdad del esquema son las migraciones de Django**, no
   `database_obrasair.sql` (ese SQL es un diseño viejo e incompatible).
4. **No borres** `ObrasAIR/ObrasAIR/__init__.py`: contiene el parche que hace
   funcionar PyMySQL como driver de MySQL.
5. **No cambies nombres de campos sin migración**: hay muchos `db_column`
   personalizados (`email_usuario`, `password_usuario`, `estado_usuario`,
   `usuario_id_rol`, `ruta_archivo`, etc.).
6. **Todo el texto visible al usuario va en español** (Colombia). El código,
   comentarios y nombres de tablas también están en español.
7. **Hay código duplicado** en `usuarios/views.py` (dos `IndexView`) y en
   `ObrasAIR/urls.py` (dos listas `urlpatterns`). En ambos casos **gana la última
   definición**. No "limpies" sin entender qué versión está activa.
8. **No hay API REST.** Son vistas de servidor + plantillas HTML + CSS propio.
9. **No hay `MEDIA_ROOT`/`MEDIA_URL`**: la carga de hojas de vida no funciona
   todavía, aunque el modelo `HojaVida` exista.
10. **La app `usuarios` concentra toda la lógica.** `oferta_empleo` y
    `postulaciones` solo tienen modelos (y admin); sus `views.py` están vacíos y
    no tienen `urls.py`.

---

## 1. Resumen ejecutivo

**ObrasAIR** es una bolsa de empleo para el sector de la construcción en Colombia.
Las empresas publican vacantes y los aspirantes (maestros de obra, electricistas,
plomeros, soldadores, obreros, etc.) se postulan y consultan el estado del proceso.

Es un monolito **Django 5.0.2** con:

- Modelo de usuario personalizado (`usuarios.Usuario`) autenticado **por correo**.
- Tres roles: `Administrador`, `Representante de empresa`, `Aspirante`.
- Landing pública con buscador, filtros, orden y paginación de ofertas.
- Registro público de aspirantes y de empresas (crea usuario + empresa +
  representante en una transacción).
- Postulación de aspirantes con restricción de unicidad.
- Panel propio del administrador (`/panel/`) con métricas y edición de perfil.
- Django admin (`/admin/`) para empresas, ofertas y postulaciones.

Lo que **no** existe aún: panel de empresa, "mis postulaciones" del aspirante,
carga de hoja de vida, cambio de estado de postulaciones, recuperación de
contraseña, páginas legales y pruebas automatizadas.

---

## 2. Stack técnico y versiones

| Componente | Versión / detalle |
|---|---|
| Python | 3.14.6 en el `venv` local. Django 5.0 soporta oficialmente 3.10–3.12; se recomienda 3.12. |
| Django | 5.0.2 |
| Driver BD | PyMySQL 1.2.4 (con `pymysql.install_as_MySQLdb()`) |
| Base de datos | MySQL/MariaDB, base `obras_air`, charset `utf8mb4` |
| Otras dependencias | `asgiref==3.13.0`, `sqlparse==0.6.1`, `tzdata==2026.6`, `cryptography==50.0.2`, `cffi==2.1.1`, `pycparser==3.12` |
| Frontend | HTML5 + CSS propio + JavaScript vanilla embebido en plantillas. Sin Bootstrap, sin React, sin build step. |
| Sistema operativo de desarrollo | Windows (PowerShell). Los comandos del README están en esa sintaxis, pero el código es multiplataforma. |

`cryptography`/`cffi`/`pycparser` están porque MySQL moderno usa
`caching_sha2_password` y PyMySQL lo necesita para autenticarse.

---

## 3. Puesta en marcha desde cero

### 3.1 Requisitos previos

- Python 3.10–3.12 (probado con 3.14).
- MySQL o MariaDB corriendo en `localhost:3306`.
- Git (opcional).

### 3.2 Pasos

```powershell
# 1. Situarse en la raíz del repo
cd ObrasAIR-Django

# 2. Crear y activar el entorno virtual
python -m venv venv
.\venv\Scripts\Activate.ps1        # Linux/macOS: source venv/bin/activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Entrar a la carpeta del proyecto Django
cd ObrasAIR

# 5. Crear la base de datos (opción A: script destructivo; pide contraseña de root)
python reset_db.py

#    Opción B: manual desde el cliente MySQL/MariaDB
#    CREATE DATABASE obras_air CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# 6. Aplicar migraciones
python manage.py migrate

# 7. Crear el administrador (pide datos extra por el usuario personalizado)
python manage.py createsuperuser

# 8. Arrancar
python manage.py runserver
```

Abrir <http://127.0.0.1:8000/>.

### 3.3 Credenciales y configuración por defecto

En `ObrasAIR/ObrasAIR/settings.py`:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'obras_air',
        'USER': 'root',
        'PASSWORD': 'admin123',
        'HOST': 'localhost',
        'PORT': '3306',
        'OPTIONS': {'charset': 'utf8mb4'},
    }
}
```

Si el MySQL local usa otra contraseña, hay que editar `PASSWORD` (o moverlo a
variables de entorno; hoy está hardcodeado).

### 3.4 Qué pide `createsuperuser`

Como `Usuario` define `REQUIRED_FIELDS`, además de email y contraseña pedirá:
`tipo_documento` (CC/CE/PA/PPT/PEP), `numero_documento`, `primer_nombre`,
`primer_apellido`, `telefono` y `direccion`. El manager asigna automáticamente el
rol `Administrador` y `is_staff=True`.

### 3.5 Verificación rápida de que todo está bien

```powershell
python manage.py check          # Debe decir: System check identified no issues
python manage.py showmigrations # Todas las migraciones deben tener [X]
python manage.py runserver      # http://127.0.0.1:8000/ debe cargar la landing
```

---

## 4. Estructura completa del repositorio

```
ObrasAIR-Django/                        <- raíz del repo
├── AGENTS.md                           <- guía operativa breve (se autocargan los agentes)
├── TRASPASO_COMPLETO.md                <- ESTE documento
├── README.md                           <- presentación e instalación para humanos
├── requirements.txt                    <- dependencias
├── venv/                               <- entorno virtual (no se versiona)
└── ObrasAIR/                           <- proyecto Django (aquí se ejecutan los comandos)
    ├── manage.py                       <- CLI de Django
    ├── reset_db.py                     <- DESTRUCTIVO: dropea y recrea la BD obras_air
    ├── database_obrasair.sql           <- diseño SQL antiguo, NO usar
    ├── db.sqlite3                      <- resto histórico de SQLite, sin uso
    ├── ObrasAIR/                       <- paquete de configuración
    │   ├── __init__.py                 <- parche PyMySQL
    │   ├── settings.py
    │   ├── urls.py
    │   ├── asgi.py
    │   └── wsgi.py
    ├── usuarios/                       <- APP PRINCIPAL (toda la lógica)
    │   ├── __init__.py
    │   ├── admin.py                    <- vacío
    │   ├── apps.py
    │   ├── forms.py
    │   ├── models.py
    │   ├── urls.py
    │   ├── views.py
    │   ├── tests.py                    <- stub vacío
    │   ├── migrations/
    │   │   ├── __init__.py
    │   │   └── 0001_initial.py
    │   ├── static/usuarios/
    │   │   ├── index_style.css
    │   │   ├── index_dinamico.css
    │   │   ├── inicio_sesion.css
    │   │   ├── registro.css
    │   │   ├── admin.css
    │   │   ├── perfil.css
    │   │   └── img/
    │   │       ├── logo.png            <- binario (76 KB), no incluido en el anexo
    │   │       ├── hero.svg
    │   │       └── login.svg
    │   └── templates/usuarios/
    │       ├── index.html
    │       ├── inicio_sesion.html
    │       ├── registro.html
    │       └── admin/
    │           ├── base_admin.html
    │           ├── index.html
    │           └── perfil.html
    ├── oferta_empleo/                  <- solo modelos
    │   ├── __init__.py
    │   ├── admin.py
    │   ├── apps.py
    │   ├── models.py
    │   ├── views.py                    <- vacío
    │   ├── tests.py                    <- stub
    │   └── migrations/
    │       ├── __init__.py
    │       └── 0001_initial.py
    └── postulaciones/                  <- solo modelos
        ├── __init__.py
        ├── admin.py
        ├── apps.py
        ├── models.py
        ├── views.py                    <- vacío
        ├── tests.py                    <- stub
        └── migrations/
            ├── __init__.py
            └── 0001_initial.py
```

Carpetas generadas omitidas: `__pycache__/` (versionado por error), `.git/` y el
interior de `venv/`.

---

## 5. Configuración (`ObrasAIR/ObrasAIR/settings.py`)

| Clave | Valor | Notas |
|---|---|---|
| `BASE_DIR` | `Path(__file__).resolve().parent.parent` | Apunta a `ObrasAIR/` (donde está `manage.py`). |
| `SECRET_KEY` | `'django-insecure-3ryldr2&_+uz8r)h(=+0svorif-t^eyvg1ymj5uo$#jj4z(tc7'` | Solo desarrollo. |
| `DEBUG` | `True` | Solo desarrollo. |
| `ALLOWED_HOSTS` | `[]` | Con `DEBUG=True` funciona en localhost. |
| `INSTALLED_APPS` | admin, auth, contenttypes, sessions, messages, staticfiles + `usuarios.apps.UsuariosConfig`, `oferta_empleo.apps.OfertaEmpleoConfig`, `postulaciones.apps.PostulacionesConfig` | |
| `AUTH_USER_MODEL` | `'usuarios.Usuario'` | Clave: no se puede volver al `User` de Django sin migración destructiva. |
| `MIDDLEWARE` | Security, Session, Common, Csrf, Authentication, Message, XFrameOptions | Orden estándar. |
| `ROOT_URLCONF` | `'ObrasAIR.urls'` | |
| `TEMPLATES` | backend Django, `DIRS: []`, `APP_DIRS: True`, procesadores estándar | Las plantillas viven en cada app. |
| `WSGI_APPLICATION` | `'ObrasAIR.wsgi.application'` | |
| `DATABASES` | MySQL, `obras_air`, `root`/`admin123`, `localhost:3306`, `utf8mb4` | Ver §3.3. |
| `AUTH_PASSWORD_VALIDATORS` | UserAttributeSimilarity, MinimumLength, CommonPassword, NumericPassword | Los 4 por defecto de Django. |
| `LANGUAGE_CODE` | `'en-us'` | **Contradicción conocida**: la UI es español. |
| `TIME_ZONE` | `'UTC'` | |
| `USE_I18N` / `USE_TZ` | `True` / `True` | |
| `STATIC_URL` | `'static/'` | En runtime Django lo normaliza a `/static/` (verificado). |
| `DEFAULT_AUTO_FIELD` | `'django.db.models.BigAutoField'` | |
| `LOGIN_URL` | `'login'` | Nombre de URL, no ruta. |
| `LOGIN_REDIRECT_URL` | `'inicio'` | |
| `LOGOUT_REDIRECT_URL` | `'inicio'` | |

**No definidos:** `MEDIA_URL`, `MEDIA_ROOT`, `STATIC_ROOT`, `STATICFILES_DIRS`,
`LOGGING`, `EMAIL_*`, `SESSION_*`, `CSRF_TRUSTED_ORIGINS`, `AUTHENTICATION_BACKENDS`
(se usa el `ModelBackend` por defecto, que funciona con `USERNAME_FIELD='email'`).

`ObrasAIR/ObrasAIR/__init__.py`:

```python
import pymysql

pymysql.version_info = (2, 2, 1, "final", 0)
pymysql.install_as_MySQLdb()
```

El `version_info` falseado evita que Django rechace la versión de PyMySQL
(Django exige `mysqlclient >= 1.4.3` y detecta la versión del módulo). **No
borrar.**

---

## 6. Modelo de datos

### 6.1 Diagrama de relaciones

```
Rol (1) ──── (N) Usuario
Usuario (1) ──── (1) HojaVida
Usuario (1) ──── (N) RepresentanteEmpresa (N) ──── (1) Empresa
Empresa (1) ──── (N) OfertaEmpleo
Usuario (1) ──── (N) Postulacion (N) ──── (1) OfertaEmpleo
```

### 6.2 `usuarios.Rol` → tabla `rol`

| Campo | Tipo Django | Columna | Restricciones |
|---|---|---|---|
| `id_rol` | `AutoField` (PK) | `id_rol` | Auto |
| `tipo_rol` | `CharField(30)` | `tipo_rol` | `unique`, choices |
| `estado_rol` | `BooleanField` | `estado_rol` | default `True` (sin uso) |

Choices de `tipo_rol`: `Administrador`, `Representante de empresa`, `Aspirante`.
`Meta.db_table = 'rol'`, `verbose_name_plural = 'roles'`.

### 6.3 `usuarios.Usuario` → tabla `usuario`

Hereda de `AbstractBaseUser` + `PermissionsMixin`, por lo que además incluye
`last_login`, `is_superuser`, `groups` y `user_permissions`.

| Campo | Tipo Django | Columna | Restricciones |
|---|---|---|---|
| `id_usuario` | `BigAutoField` (PK) | `id_usuario` | Auto |
| `tipo_documento` | `CharField(5)` | `tipo_documento` | choices CC/CE/PA/PPT/PEP |
| `numero_documento` | `BigIntegerField` | `numero_documento` | `unique` |
| `rol` | `ForeignKey(Rol)` | `usuario_id_rol` | `PROTECT` |
| `primer_nombre` | `CharField(20)` | `primer_nombre` | |
| `segundo_nombre` | `CharField(20)` | `segundo_nombre` | `null`, `blank` |
| `primer_apellido` | `CharField(20)` | `primer_apellido` | |
| `segundo_apellido` | `CharField(20)` | `segundo_apellido` | `null`, `blank` |
| `email` | `EmailField(120)` | `email_usuario` | `unique` |
| `telefono` | `BigIntegerField` | `telefono_usuario` | |
| `direccion` | `CharField(120)` | `direccion_usuario` | |
| `password` | `CharField(200)` | `password_usuario` | Redefinido sobre el de `AbstractBaseUser` |
| `is_active` | `BooleanField` | `estado_usuario` | default `True` |
| `is_staff` | `BooleanField` | `is_staff` | default `False` |

- `USERNAME_FIELD = 'email'`
- `REQUIRED_FIELDS = ['tipo_documento', 'numero_documento', 'primer_nombre', 'primer_apellido', 'telefono', 'direccion']`
- Métodos: `get_full_name()` (une nombres y apellidos no vacíos con espacio),
  `get_short_name()` (primer nombre), `__str__` → `"Nombre Apellido (Rol)"`.

**Manager `UsuarioManager`** (hereda `BaseUserManager`, `use_in_migrations=True`):

- `create_user(email, password=None, **extra)`: si no se pasa `rol`, asigna/crea el
  rol `Aspirante`. Normaliza el email, hashea la contraseña y guarda.
- `create_superuser(email, password=None, **extra)`: fuerza `is_staff=True`,
  `is_superuser=True` y rol `Administrador`.
- Error si falta email: `ValueError('El correo es obligatorio')`.

### 6.4 `usuarios.HojaVida` → tabla `hoja_vida`

| Campo | Tipo | Columna | Restricciones |
|---|---|---|---|
| `id` | `BigAutoField` | `id` | Auto (no está en el SQL viejo) |
| `usuario` | `OneToOneField(Usuario)` | `id_usuario` | `CASCADE`, `related_name='hoja_vida'` |
| `archivo` | `FileField` | `ruta_archivo` | `upload_to='hojas_vida/'` |
| `nombre_archivo` | `CharField(150)` | `nombre_archivo` | |
| `fecha_subida` | `DateTimeField` | `fecha_subida` | `auto_now_add` |

**No se usa en ninguna vista, formulario ni plantilla.** Sin `MEDIA_ROOT` la URL
del archivo saldría relativa (`hojas_vida/...`).

### 6.5 `oferta_empleo.Empresa` → tabla `empresa`

| Campo | Tipo | Restricciones |
|---|---|---|
| `id` | `BigAutoField` | PK |
| `nit` | `BigIntegerField` | `unique` |
| `nombre_comercial` | `CharField(50)` | |
| `razon_social` | `CharField(150)` | |
| `departamento` | `CharField(40)` | Sin choices en el modelo (la lista está en el form) |
| `ciudad` | `CharField(60)` | |
| `telefono` | `BigIntegerField` | |
| `email` | `EmailField(120)` | |
| `direccion` | `CharField(120)` | |
| `activa` | `BooleanField` | default `True` (borrado lógico) |

`__str__` → `nombre_comercial`.

### 6.6 `oferta_empleo.RepresentanteEmpresa` → tabla `representante_empresa`

| Campo | Tipo | Restricciones |
|---|---|---|
| `id` | `BigAutoField` | PK |
| `usuario` | `ForeignKey(Usuario)` | `CASCADE`, sin `related_name` (acceso: `usuario.representanteempresa_set`) |
| `empresa` | `ForeignKey(Empresa)` | `CASCADE`, `related_name='representantes'` |
| `cargo` | `CharField(50)` | |
| `activo` | `BooleanField` | default `True` (sin uso) |

Restricción: `UniqueConstraint(usuario, empresa, name='representante_unico')`.

### 6.7 `oferta_empleo.OfertaEmpleo` → tabla `oferta_empleo`

| Campo | Tipo | Restricciones |
|---|---|---|
| `id` | `BigAutoField` | PK |
| `empresa` | `ForeignKey(Empresa)` | `CASCADE`, `related_name='ofertas'` |
| `nombre` | `CharField(120)` | |
| `descripcion` | `TextField(400)` | |
| `requisitos` | `TextField(200)` | |
| `jornada` | `CharField(20)` | `completo` / `medio` / `horas` |
| `tiempo_horas` | `IntegerField` | `null`, `blank` (solo aplica a `horas`, sin validación) |
| `tipo_contrato` | `CharField(20)` | `fijo` / `indefinido` / `servicios` / `obra` / `aprendizaje` |
| `salario` | `BigIntegerField` | |
| `direccion` | `CharField(125)` | |
| `fecha_creacion` | `DateTimeField` | `auto_now_add` |
| `fecha_cierre` | `DateTimeField` | |
| `activa` | `BooleanField` | default `True` |

`__str__` → `nombre`.

### 6.8 `postulaciones.Postulacion` → tabla `postulacion`

| Campo | Tipo | Restricciones |
|---|---|---|
| `id` | `BigAutoField` | PK |
| `usuario` | `ForeignKey(Usuario)` | `CASCADE`, `related_name='postulaciones'` |
| `oferta` | `ForeignKey(OfertaEmpleo)` | `CASCADE`, `related_name='postulaciones'` |
| `estado` | `CharField(20)` | choices, default `enviada` |
| `fecha_postulacion` | `DateTimeField` | `auto_now_add` |
| `fecha_actualizacion` | `DateTimeField` | `auto_now` |

Estados: `enviada`, `en_revision`, `preseleccionada`, `entrevista`,
`rechazada`, `contratado`, `retirada`.

Restricción: `UniqueConstraint(usuario, oferta, name='postulacion_unica')`.

---

## 7. Migraciones

Hay una migración inicial por app. Orden de dependencias:

1. `usuarios.0001_initial` depende de `auth.0012_alter_user_first_name_max_length`.
   Crea `rol`, `usuario` (con M2M de permisos/grupos) y `hoja_vida`.
2. `oferta_empleo.0001_initial` depende de `settings.AUTH_USER_MODEL`. Crea
   `empresa`, `oferta_empleo`, `representante_empresa` y la restricción
   `representante_unico`.
3. `postulaciones.0001_initial` depende de `oferta_empleo.0001_initial` y de
   `AUTH_USER_MODEL`. Crea `postulacion` y `postulacion_unica`.

Consecuencia: **`usuarios` debe migrarse antes que las otras dos**, y cualquier
cambio en `Usuario` impacta a ambas.

---

## 8. Autenticación, roles y permisos

- Login por **email** (`USERNAME_FIELD='email'`); el campo del formulario se llama
  `username` (requisito de `AuthenticationForm`).
- Contraseñas hasheadas con el hasher por defecto de Django (PBKDF2).
- `InicioSesionView` redirige:
  - si hay `next` válido → a ese destino;
  - si el rol es `Administrador` → `admin_index` (`/panel/`);
  - en cualquier otro caso → `inicio` (`/`).
- `SoloAdminMixin` (`UserPassesTestMixin`) exige
  `user.is_authenticated and user.rol.tipo_rol == 'Administrador'`. Anónimos son
  redirigidos a `LOGIN_URL` con `?next=`; autenticados sin permiso reciben **403**.
- `is_staff` solo lo tienen los superusuarios creados con `createsuperuser`; por
  eso `/admin/` no es accesible para usuarios normales.
- **No hay permisos por objeto** ni grupos en uso. Todo se decide por
  `rol.tipo_rol` comparado con strings literales.
- El registro **no permite** crear administradores: el `ChoiceField` solo acepta
  `Aspirante` y `Representante de empresa`.

---

## 9. Rutas y vistas

`ObrasAIR/ObrasAIR/urls.py` (versión activa, la segunda lista):

```python
urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('usuarios.urls')),
]
```

| Ruta | Nombre | Vista | Método | Acceso | Plantilla |
|---|---|---|---|---|---|
| `/` | `inicio` | `usuarios.views.IndexView` | GET | Público | `usuarios/index.html` |
| `/iniciar-sesion/` | `login` | `InicioSesionView` | GET/POST | Público | `usuarios/inicio_sesion.html` |
| `/cerrar-sesion/` | `logout` | `LogoutView` | POST | Autenticado | — (redirige) |
| `/registro/` | `registro` | `RegistroView` | GET/POST | Público | `usuarios/registro.html` |
| `/panel/` | `admin_index` | `AdminIndexView` | GET | Administrador | `usuarios/admin/index.html` |
| `/panel/perfil/` | `admin_perfil` | `PerfilAdminView` | GET/POST | Administrador | `usuarios/admin/perfil.html` |
| `/panel/perfil/eliminar/` | `admin_eliminar_cuenta` | `EliminarCuentaView` | POST | Administrador | — (redirige) |
| `/ofertas/<int:pk>/postular/` | `postular` | `PostularView` | POST | Autenticado + Aspirante | — (redirige) |
| `/admin/` | — | Django admin | GET/POST | `is_staff` | admin de Django |

### 9.1 `IndexView` (función)

Filtra ofertas visibles:

```python
ahora = timezone.now()
activas = OfertaEmpleo.objects.filter(
    activa=True, empresa__activa=True, fecha_cierre__gte=ahora
)
ofertas = activas.select_related('empresa')
```

Parámetros GET:

| Parámetro | Tipo | Efecto |
|---|---|---|
| `q` | texto | Busca en `nombre`, `descripcion` y `empresa__nombre_comercial` (`icontains`, OR). |
| `ciudad` | texto | `empresa__ciudad__icontains`. |
| `jornada` | choice | Debe estar en `OfertaEmpleo.Jornada.choices`. |
| `contrato` | múltiple | Lista validada contra `OfertaEmpleo.Contrato.choices`. |
| `salario` | `bajo`/`medio`/`alto` | `bajo`: `< 1.500.000`; `medio`: `1.500.000–3.000.000`; `alto`: `> 3.000.000`. |
| `orden` | `recientes`/`salario`/`cierre` | `-fecha_creacion` (defecto), `-salario`, `fecha_cierre`. |
| `page` | entero | Paginación de **6** ofertas por página. |

Contexto de la plantilla:

| Variable | Contenido |
|---|---|
| `pagina` | `Page` de ofertas |
| `total` | `pagina.paginator.count` (filtrado) |
| `f` | dict con `q`, `ciudad`, `jornada`, `jornada_label`, `contratos`, `salario`, `orden` |
| `jornadas` | choices de jornada |
| `contratos` | choices de contrato |
| `qs` | querystring sin `page` (para paginar) |
| `ya_postuladas` | set de `oferta_id` del usuario autenticado |
| `total_activas` | count de ofertas activas (sin filtros) |
| `total_empresas` | count de empresas con `activa=True` |
| `total_aspirantes` | count de usuarios con rol `Aspirante` |

> En el archivo hay **dos** `IndexView`; la segunda (la descrita aquí) es la que
> se usa. La primera solo renderiza la plantilla sin contexto y es código muerto.

### 9.2 `InicioSesionView(LoginView)`

- `template_name = 'usuarios/inicio_sesion.html'`
- `redirect_authenticated_user = True` (si ya está logueado, no muestra el login).
- `get_success_url()`: respeta `next` seguro; si no, Administrador → `admin_index`,
  resto → `inicio`.

### 9.3 `RegistroView(FormView)`

- `form_class = RegistroForm`, `success_url = reverse_lazy('inicio')`.
- `form_valid`: guarda el usuario (`form.save()`), hace `login()` y sigue el flujo
  normal (redirige a `inicio`).

### 9.4 `AdminIndexView(SoloAdminMixin, TemplateView)`

Contexto:

| Variable | Contenido |
|---|---|
| `total_usuarios` | `Usuario.objects.count()` |
| `total_empresas` | `Empresa.objects.count()` |
| `ofertas_activas` | `OfertaEmpleo.objects.filter(activa=True).count()` |
| `total_postulaciones` | `Postulacion.objects.count()` |
| `ofertas` | últimas 5 por `-fecha_creacion` (`select_related('empresa')`) |
| `usuarios` | últimos 5 por `-id_usuario` (`select_related('rol')`) |
| `empresas` | últimas 5 por `-id`, anotadas con `n_ofertas` |
| `por_rol` | lista `{nombre, total, pct}` con porcentaje redondeado |

### 9.5 `PerfilAdminView(SoloAdminMixin, UpdateView)`

- `form_class = PerfilForm`, `template_name = 'usuarios/admin/perfil.html'`,
  `success_url = reverse_lazy('admin_perfil')`.
- `get_object()` devuelve una copia fresca del usuario
  (`Usuario.objects.get(pk=...)`) para que la cabecera no cambie si el formulario
  tiene errores.
- `form_valid()` agrega `messages.success('Cambios guardados correctamente.')`.

### 9.6 `EliminarCuentaView(SoloAdminMixin, View)`

- Solo `POST`.
- Si no hay **otro** administrador activo, muestra error y redirige a
  `admin_perfil`.
- Si lo hay: `logout()`, `usuario.delete()` (CASCADE borra su `HojaVida`,
  sus `RepresentanteEmpresa` y sus `Postulacion`) y redirige a `inicio`.
- **Ojo:** la `Empresa` y sus `OfertaEmpleo` **no** se borran; quedan huérfanas.

### 9.7 `PostularView(View)`

Solo `POST`. Pasos:

1. Si no está autenticado → `redirect('login')`.
2. Valida `next` con `url_has_allowed_host_and_scheme`; si no es seguro → `inicio`.
3. Si el rol no es `Aspirante` → mensaje de error y redirige al destino.
4. `get_object_or_404(OfertaEmpleo, pk=pk, activa=True, fecha_cierre__gte=now)`.
5. `get_or_create(usuario=request.user, oferta=oferta)`.
6. Mensaje de éxito (`'Te postulaste a «…». ¡Mucha suerte!'`) o informativo
   (`'Ya te habías postulado a esta oferta.'`).
7. Redirige al destino.

No comprueba `empresa.activa` (solo la landing lo hace).

---

## 10. Formularios y validaciones

### 10.1 `RegistroForm` (`forms.Form`, no ModelForm)

Validadores reutilizables:

| Nombre | Regex | Mensaje |
|---|---|---|
| `LETRAS` | `^[A-Za-zÁÉÍÓÚáéíóúÑñÜü\s]+$` | `Solo se permiten letras y espacios.` |
| `NUMEROS` | `^\d{5,12}$` | `Solo números, entre 5 y 12 dígitos` |
| `CELULAR` | `^3\d{9}$` | `Debe tener 10 dígitos y comenzar por 3` |

Campos:

- **Personales (siempre):** `rol` (HiddenInput, choices Aspirante/Empresa,
  initial `Aspirante`), `tipo_documento`, `numero_documento`, `primer_nombre`,
  `segundo_nombre` (opcional), `primer_apellido`, `segundo_apellido` (opcional),
  `email`, `telefono`, `direccion`, `password`, `confirmar_password`.
- **Empresa (obligatorios solo si `rol == 'Representante de empresa'`):**
  `nombre_comercial`, `nit`, `razon_social`, `departamento`, `ciudad`,
  `email_empresa`, `telefono_empresa`, `direccion_empresa`, `cargo`.

Validaciones:

- `clean_email`: pasa a minúsculas y rechaza duplicados case-insensitive →
  `Ya existe una cuenta con este correo.`
- `clean_numero_documento`: rechaza duplicados →
  `Este documento ya está registrado.`
- `clean()`:
  - contraseñas deben coincidir → `Las contraseñas no coinciden.` (error en
    `confirmar_password`);
  - `validate_password` de Django (mínimo 8, no numérica, no común, no similar);
  - si es empresa, cada campo de empresa vacío → `Este campo es obligatorio.`;
  - NIT duplicado → `Esta empresa ya está registrada.`
- `save()` está decorado con `@transaction.atomic`: crea `Rol` (get_or_create),
  `Usuario` (con `create_user`), y si es empresa, `Empresa` +
  `RepresentanteEmpresa`. Devuelve el usuario.
- `DEPARTAMENTOS`: lista fija de 33 valores (32 departamentos + `Bogotá D.C.`).
- `completos = {'direccion', 'razon_social', 'direccion_empresa', 'cargo'}`: solo
  controla qué campos ocupan toda la fila en la plantilla.

### 10.2 `PerfilForm` (`ModelForm` de `Usuario`)

- Campos: `primer_nombre`, `segundo_nombre`, `primer_apellido`,
  `segundo_apellido`, `email`, `telefono`, `direccion`.
- Agrega `LETRAS` a los cuatro campos de nombre.
- Placeholder `—` para segundo nombre/apellido.
- `clean_telefono`: exige `3\d{9}` → `Debe tener 10 dígitos y comenzar por 3.`
- No permite editar rol, documento, estado ni contraseña.

---

## 11. Plantillas: contrato de contexto y comportamiento

Todas viven en `usuarios/templates/usuarios/` y usan `{% load static %}`.

### 11.1 `index.html` (landing)

Secciones: nav, hero con estadísticas (`total_activas`, `total_empresas`,
`total_aspirantes`), buscador (`#buscar`), listado (`#ofertas`), bloques de roles y
CTA (solo anónimos), footer, modal de login y `<script>`.

Detalles importantes:

- El formulario de búsqueda tiene `id="buscar"`; los checkbox/radio/select están
  **fuera** del `<form>` pero lo referencian con el atributo `form="buscar"`.
- El desplegable de jornada es un componente propio (`.dd` + `role="listbox"`) con
  un `input[type=hidden][name=jornada]`; el JS lo abre/cierra y soporta teclado.
- Los botones "Postularme" y "♡" de un anónimo llevan `data-requiere-login` y
  `data-oferta`; el JS abre el `<dialog id="modal-login">` con un texto
  personalizado.
- Un aspirante autenticado ve "Ya te postulaste" si `o.id in ya_postuladas`; si no,
  un formulario POST a `{% url 'postular' o.id %}` con `next=request.get_full_path`.
- Empresa/Administrador autenticados **no** ven botón de postularse.
- Salario: `{{ o.salario|floatformat:"0g" }}` → con `LANGUAGE_CODE='en-us'`
  produce `3,000,000`.
- Paginación: `?{{ qs }}&page=N#ofertas` (con `qs` sin `page`).
- Mensajes: `{% for m in messages %}` se muestran arriba del listado.
- No hay `truncatechars`: descripción y requisitos se muestran completos.

### 11.2 `inicio_sesion.html`

- `input name="username"` (el email) y `name="password"`.
- `next` oculto.
- Error genérico: "Correo o contraseña incorrectos."
- Botón para mostrar/ocultar contraseña (JS).
- "¿Olvidaste tu contraseña?" apunta a `#` (no implementado).

### 11.3 `registro.html`

- Dos botones `.selector-rol` con `data-rol` (`Aspirante`,
  `Representante de empresa`) que actualizan el `HiddenInput` `id_rol`.
- `#seccion-empresa` está `hidden` hasta elegir empresa.
- Itera `form.campos_personales` y `form.campos_empresa` (métodos del form).
- Textos laterales por rol en el objeto JS `TEXTOS`.
- Al enviar, el servidor revalida el rol (el hidden puede manipularse, pero solo
  hay dos opciones válidas).

### 11.4 `admin/base_admin.html`

- Bloques: `titulo`, `css`, `banda_titulo`, `banda_texto`, `contenido`, `js`.
- Navbar: "Inicio" y "Mi perfil" activos; "Ofertas de empleo", "Gestionar
  usuarios" y "Gestionar empresas" son `href="#"` (pendientes).
- Muestra la fecha con `{% now "l j \d\e F \d\e Y" %}`; con `en-us` sale mezclado
  (día/mes en inglés, "de" en español).

### 11.5 `admin/index.html`

- 4 KPIs: usuarios, empresas, ofertas activas, postulaciones.
- Paneles: ofertas recientes, usuarios recientes, empresas (con `n_ofertas`),
  barras de usuarios por rol (`style="width: {{ r.pct }}%"`).
- Enlaces "Ver todas"/"Gestionar empresas" son `#`.

### 11.6 `admin/perfil.html`

- Formulario con `{% csrf_token %}`; itera `form` e imprime errores por campo.
- Estado inicial en modo lectura: JS pone `readOnly` a los inputs.
- "Editar perfil" activa `.editando`; "Cancelar" recarga la página.
- "Eliminar cuenta" abre `<dialog id="modal-eliminar">` que hace POST a
  `admin_eliminar_cuenta`.
- `modoEdicion({{ form.errors|yesno:"true,false" }})`: si hubo errores, arranca en
  edición.

---

## 12. Estilos

Sin framework. Seis hojas, todas bajo `usuarios/static/usuarios/`:

| Archivo | Rol |
|---|---|
| `index_style.css` | Base compartida: variables de color, tipografía, `.wrap`, `.btn`, nav, footer, tarjetas, mensajes. |
| `index_dinamico.css` | Landing: buscador, desplegable `.dd`, chips, filtros, grid de ofertas, paginación, modal. |
| `inicio_sesion.css` | Layout de autenticación (`.pagina-auth`, `.auth-card`, `.auth-lado`). |
| `registro.css` | Selector de rol, secciones del formulario, grid de campos. |
| `admin.css` | Panel: `.banda`, `.kpis`, `.panel`, `.fila`, `.estado`, `.barra`, `.insignia`. |
| `perfil.css` | Tarjeta de perfil, chips, modo lectura/edición (`.editando`), modal. |

Convenciones: clases en español, iconos SVG inline, sin imágenes de fondo
externas, uso intensivo de variables CSS. El código completo está en el Anexo A.

---

## 13. Estado funcional real

### Funciona (verificado por lectura de código)

- Landing pública con búsqueda, filtros combinables, orden y paginación.
- Registro de aspirante (crea usuario, inicia sesión, redirige a inicio).
- Registro de empresa (crea usuario + empresa + representante, transaccional).
- Login/logout por email; redirección por rol.
- Postulación de aspirante, con bloqueo de duplicados y validación de oferta
  activa/no vencida.
- Panel de administrador con métricas reales y listados.
- Edición del perfil del administrador y borrado de su cuenta (protegido si es el
  último admin).
- Django admin con `Empresa`, `RepresentanteEmpresa`, `OfertaEmpleo`,
  `Postulacion`.

### No funciona / no existe

- Panel de representante de empresa (publicar/gestionar ofertas, ver postulantes).
- Vista "mis postulaciones" para el aspirante.
- Carga y descarga de hoja de vida (falta `MEDIA_*`, form, vista, plantilla y
  validación de tipo/tamaño).
- Cambio de estado de una postulación (nadie pasa de `enviada`).
- Recuperación de contraseña (`href="#"`).
- Páginas legales, FAQ, "Ver todas", "Gestionar usuarios/empresas" (`href="#"`).
- Tests automatizados.
- Uso de `Rol.estado_rol`, `RepresentanteEmpresa.activo`, `HojaVida`.
- Registro/gestión de `Usuario`, `Rol` y `HojaVida` desde `/admin/`.

---

## 14. Deuda técnica, rarezas y trampas

1. **Duplicados en `usuarios/views.py`**: dos `IndexView` y bloques de imports
   repetidos. Gana la segunda definición.
2. **Duplicados en `ObrasAIR/urls.py`**: dos listas `urlpatterns`; gana la última.
3. **`usuarios/admin.py` vacío**: el usuario personalizado no se administra desde
   `/admin/`.
4. **`HojaVida` sin infraestructura**: sin `MEDIA_URL`, `MEDIA_ROOT`, ni rutas
   `static(settings.MEDIA_URL, ...)`.
5. **`db.sqlite3` versionado y sin uso**.
6. **`database_obrasair.sql` desactualizado**: usa `nit_empresa` como FK,
   `estado_oferta`, `hoja_vida` por `numero_documento`, enums con etiquetas
   largas, etc. No coincide con las migraciones.
7. **`__pycache__` versionado** y **sin `.gitignore` en la raíz** (solo dentro de
   `venv/`).
8. **Secretos hardcodeados**: `SECRET_KEY`, contraseña de BD, `DEBUG=True`,
   `ALLOWED_HOSTS=[]`.
9. **`LANGUAGE_CODE='en-us'`** con UI en español: separadores de miles con coma,
   fechas y `{% now %}` en inglés.
10. **Borrado lógico inconsistente**: `Empresa.activa` y `OfertaEmpleo.activa` se
    usan; `Rol.estado_rol` y `RepresentanteEmpresa.activo` no.
11. **`PostularView` no valida `empresa.activa`** (solo `activa` y `fecha_cierre`).
12. **Borrar un administrador deja empresas/ofertas huérfanas**.
13. **`total_aspirantes`** cuenta aspirantes inactivos también.
14. **`tiempo_horas`** no se valida contra `jornada`.
15. **Sin validación de `fecha_cierre` futura** (no hay formulario de oferta aún).
16. **`static/` normalizado a `/static/`** en runtime (no es bug, pero no lo
    confundas al leer `settings.py`).
17. **Python 3.14 vs Django 5.0**: soporte oficial hasta 3.12.
18. **Repositorio a medio commitear**: ver §20.
19. **`tests.py` vacíos** en las tres apps.
20. **Sin `requirements` de sistema** (MySQL/MariaDB debe instalarse aparte).

---

## 15. Backlog priorizado con guía de implementación

### P1. Panel de representante de empresa

Objetivo: que una empresa publique y gestione ofertas y vea postulantes.

Pasos sugeridos:

1. `EmpresaPanelMixin` que resuelva la empresa del usuario:
   `RepresentanteEmpresa.objects.select_related('empresa').filter(usuario=request.user, activo=True).first()`;
   si no hay, 403 o redirect.
2. Rutas nuevas en `usuarios/urls.py` (o crear `empresa_urls.py`):
   `/empresa/`, `/empresa/ofertas/`, `/empresa/ofertas/nueva/`,
   `/empresa/ofertas/<pk>/editar/`, `/empresa/ofertas/<pk>/postulaciones/`.
3. `OfertaForm(ModelForm)` con `empresa` excluida; en `form_valid` asignar
   `self.object.empresa = self.empresa`.
4. Listado con `empresa.ofertas.annotate(n=Count('postulaciones'))`.
5. Vista de postulantes por oferta con `select_related('usuario')` y formulario
   para cambiar `estado`.
6. Redirigir a `/empresa/` en `InicioSesionView` cuando el rol sea
   `Representante de empresa`.
7. Plantillas nuevas reutilizando `base_admin.html` (renombrarlo a
   `base_panel.html` si se comparte).

### P1. "Mis postulaciones" del aspirante

- Ruta `/mis-postulaciones/`, mixin de rol `Aspirante`.
- Query: `request.user.postulaciones.select_related('oferta', 'oferta__empresa')`.
- Mostrar estado con badge y permitir "Retirar" (`estado='retirada'`) solo si el
  estado no es final (`contratado`, `rechazada`, `retirada`).
- Enlazar desde la navbar y desde el mensaje de postulación.

### P2. Hoja de vida

1. `settings.py`: `MEDIA_URL = '/media/'`, `MEDIA_ROOT = BASE_DIR / 'media'`.
2. `ObrasAIR/urls.py`: en DEBUG,
   `+ static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)`.
3. Validador de extensión (`pdf`, `doc`, `docx`) y tamaño máximo (p. ej. 5 MB).
4. `HojaVidaForm(ModelForm)` con `archivo` y `nombre_archivo` autocompletado.
5. Vista `UpdateView`/`FormView` que use `update_or_create` por usuario.
6. Plantilla con enlace de descarga (`hoja.archivo.url`).
7. Enlazar desde el perfil del aspirante (que aún no existe) o desde la landing.
8. `HojaVida` no requiere migración nueva (el modelo ya existe).

### P2. Gestión de estados de postulación

- Definir transiciones permitidas (p. ej. `enviada → en_revision →
  preseleccionada → entrevista → contratado`, con `rechazada`/`retirada` como
  salidas).
- Formulario `ModelForm` limitado a `estado`, validado en `clean_estado`.
- Registrar `fecha_actualizacion` automáticamente (`auto_now` ya lo hace).

### P3. Calidad y limpieza

- Eliminar el `IndexView` muerto y los imports duplicados (commit aislado).
- Unificar `urlpatterns` en `ObrasAIR/urls.py`.
- Registrar `Usuario`, `Rol` y `HojaVida` en `usuarios/admin.py` con
  `UserAdmin`-like (`list_display`, `search_fields`, `list_filter`).
- Añadir `.gitignore` (`venv/`, `__pycache__/`, `*.pyc`, `db.sqlite3`, `media/`,
  `.env`).
- Mover secretos a variables de entorno.
- `LANGUAGE_CODE='es-CO'`, `TIME_ZONE='America/Bogota'` (revisar formatos).
- Escribir tests: registro aspirante, registro empresa, login por email,
  postulación duplicada, permisos del panel, filtros de la landing.

---

## 16. Convenciones de código

- **Idioma:** español en código, comentarios, mensajes, tablas y columnas.
- **Vistas:** CBV para formularios/login (`FormView`, `LoginView`, `UpdateView`,
  `TemplateView`); funciones para la landing; `View` para acciones POST.
- **Formularios:** en `forms.py` de la app; validaciones en `clean_<campo>` y
  `clean`.
- **Plantillas:** `templates/<app>/...`; sin carpeta global.
- **CSS:** una hoja por página + `index_style.css` como base; clases semánticas en
  español; sin utilidades tipo Tailwind.
- **Mensajes:** `django.contrib.messages` con `messages.success/error/info`.
- **Seguridad:** `{% csrf_token %}` en todos los POST; validar `next`; no confiar
  en datos del cliente para permisos.
- **BD:** nombres de tabla en minúscula y singular (`usuario`, `oferta_empleo`);
  `db_column` cuando el diseño original lo exigía.

---

## 17. Checklist de pruebas manuales

1. **Landing anónima** (`/`): se ven ofertas, contadores y bloques de roles.
2. **Filtros:** buscar "electricista", filtrar por ciudad, jornada, contrato y
   salario; verificar que el contador y la paginación cambian.
3. **Orden:** probar "Mayor salario" y "Cierran pronto".
4. **Modal:** clic en "Postularme" sin sesión → aparece el modal con el nombre de
   la oferta.
5. **Registro aspirante:** crear cuenta; debe iniciar sesión y volver a `/`.
6. **Registro empresa:** elegir "Soy empresa", completar datos; verificar en
   `/admin/` que existen `Empresa` y `RepresentanteEmpresa`.
7. **Duplicados:** intentar registrar el mismo email/documento/NIT → mensajes de
   error.
8. **Contraseña débil:** `12345678` → error del validador.
9. **Login:** con email y contraseña; admin debe caer en `/panel/`, el resto en `/`.
10. **Postulación:** como aspirante, postularse; el botón cambia a "Ya te
    postulaste" tras recargar.
11. **Doble postulación:** repetir el POST → mensaje "Ya te habías postulado".
12. **Empresa intenta postularse:** mensaje de error, no se crea registro.
13. **Panel admin:** KPIs y listados coinciden con la BD; barras por rol suman.
14. **Perfil admin:** editar nombre/teléfono; validar teléfono inválido; guardar.
15. **Borrar cuenta:** con un solo admin debe impedirlo; con dos, permitirlo.
16. **Logout:** el botón hace POST y vuelve a `/`.
17. **`/admin/`:** un usuario normal no entra; el superusuario sí.
18. **Oferta vencida:** con `fecha_cierre` pasada no aparece en la landing ni se
    puede postular.
19. **Oferta inactiva o de empresa inactiva:** no aparece.
20. **Responsive:** revisar landing, login, registro y panel en móvil.

---

## 18. Seguridad y despliegue

Antes de producción:

- `DEBUG=False`, `ALLOWED_HOSTS` con el dominio real.
- `SECRET_KEY` y credenciales de BD en variables de entorno (o `.env` con
  `django-environ`).
- `CSRF_TRUSTED_ORIGINS` si hay proxy/HTTPS.
- `python manage.py collectstatic` y servir estáticos con el servidor web.
- Servir con Gunicorn/uWSGI + Nginx (no `runserver`).
- Configurar `MEDIA_ROOT` y respaldos de la base y de los archivos.
- HTTPS y cookies seguras (`SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`).
- Revisar que `Usuario.password` (redefinido) siga usando el hasher correcto: sí,
  porque `set_password`/`check_password` de `AbstractBaseUser` operan sobre el
  campo `password`.
- Añadir límites de intentos de login (no existe hoy).

---

## 19. Git y estado del repositorio

- Rama única: `main` (remoto `origin/main`).
- Historial reciente:
  `7bf8e4d En ejecucion` → `f2c4c80 Correccion de Django` →
  `352ef77 Creacion de proyecto Django` → `f6799e1 Docs` → `fb62bad Initial commit`.
- Hay cambios **sin commitear**: modificados `settings.py`, `urls.py`, `views.py`,
  `index.html`, `__init__.py`, `db.sqlite3`; eliminados
  `usuarios/templates/Administrador/index_administrador.html` y
  `requiriments.txt`; sin seguimiento `forms.py`, `static/`, plantillas nuevas,
  `database_obrasair.sql`, `reset_db.py`, `requirements.txt`.
- No hay `.gitignore` en la raíz.
- Recomendación: hacer un commit de "estado actual" antes de refactorizar, y otro
  aparte para limpieza.

---

## 20. Glosario

| Término | Significado |
|---|---|
| Aspirante | Persona que busca empleo y se postula. |
| Representante de empresa | Usuario que registra y (a futuro) gestiona una empresa. |
| Oferta | Vacante publicada por una empresa. |
| Postulación | Vínculo único entre un aspirante y una oferta, con estado. |
| Hoja de vida | Archivo CV del aspirante (modelo existe, flujo no). |
| Panel | Dashboard propio en `/panel/` (solo administrador). |
| Soft delete | `activa`/`activo`/`estado_*` en lugar de borrar filas. |

---

# Anexo A — Código fuente completo

> Los bloques siguientes son **copia literal** de los archivos del repositorio en
> la fecha del traspaso. Si el repo cambia, este anexo queda desactualizado.
> No se incluyen archivos binarios (`logo.png`, `db.sqlite3`) ni `__pycache__`.
> En los SVG se omitió el bloque `<metadata>` (firma C2PA en base64), que no
> aporta nada al código. Las vallas usan cuatro backticks para no chocar con
> bloques internos de Markdown. El resumen operativo `AGENTS.md` no se duplica
> aquí: este documento lo contiene ampliado.

### Índice de archivos

| # | Archivo | Líneas |
|---|---|---|
| 1 | `requirements.txt` | 8 |
| 2 | `README.md` | 216 |
| 3 | `ObrasAIR/manage.py` | 22 |
| 4 | `ObrasAIR/reset_db.py` | 10 |
| 5 | `ObrasAIR/database_obrasair.sql` | 180 |
| 6 | `ObrasAIR/ObrasAIR/__init__.py` | 4 |
| 7 | `ObrasAIR/ObrasAIR/settings.py` | 137 |
| 8 | `ObrasAIR/ObrasAIR/urls.py` | 30 |
| 9 | `ObrasAIR/ObrasAIR/asgi.py` | 16 |
| 10 | `ObrasAIR/ObrasAIR/wsgi.py` | 16 |
| 11 | `ObrasAIR/usuarios/__init__.py` | 0 |
| 12 | `ObrasAIR/usuarios/apps.py` | 6 |
| 13 | `ObrasAIR/usuarios/models.py` | 103 |
| 14 | `ObrasAIR/usuarios/forms.py` | 151 |
| 15 | `ObrasAIR/usuarios/views.py` | 184 |
| 16 | `ObrasAIR/usuarios/urls.py` | 18 |
| 17 | `ObrasAIR/usuarios/admin.py` | 3 |
| 18 | `ObrasAIR/usuarios/tests.py` | 3 |
| 19 | `ObrasAIR/usuarios/migrations/__init__.py` | 0 |
| 20 | `ObrasAIR/usuarios/migrations/0001_initial.py` | 72 |
| 21 | `ObrasAIR/oferta_empleo/__init__.py` | 0 |
| 22 | `ObrasAIR/oferta_empleo/apps.py` | 6 |
| 23 | `ObrasAIR/oferta_empleo/models.py` | 66 |
| 24 | `ObrasAIR/oferta_empleo/views.py` | 3 |
| 25 | `ObrasAIR/oferta_empleo/admin.py` | 6 |
| 26 | `ObrasAIR/oferta_empleo/tests.py` | 3 |
| 27 | `ObrasAIR/oferta_empleo/migrations/__init__.py` | 0 |
| 28 | `ObrasAIR/oferta_empleo/migrations/0001_initial.py` | 73 |
| 29 | `ObrasAIR/postulaciones/__init__.py` | 0 |
| 30 | `ObrasAIR/postulaciones/apps.py` | 6 |
| 31 | `ObrasAIR/postulaciones/models.py` | 27 |
| 32 | `ObrasAIR/postulaciones/views.py` | 3 |
| 33 | `ObrasAIR/postulaciones/admin.py` | 4 |
| 34 | `ObrasAIR/postulaciones/tests.py` | 3 |
| 35 | `ObrasAIR/postulaciones/migrations/__init__.py` | 0 |
| 36 | `ObrasAIR/postulaciones/migrations/0001_initial.py` | 36 |
| 37 | `ObrasAIR/usuarios/templates/usuarios/index.html` | 344 |
| 38 | `ObrasAIR/usuarios/templates/usuarios/inicio_sesion.html` | 97 |
| 39 | `ObrasAIR/usuarios/templates/usuarios/registro.html` | 126 |
| 40 | `ObrasAIR/usuarios/templates/usuarios/admin/base_admin.html` | 57 |
| 41 | `ObrasAIR/usuarios/templates/usuarios/admin/index.html` | 112 |
| 42 | `ObrasAIR/usuarios/templates/usuarios/admin/perfil.html` | 100 |
| 43 | `ObrasAIR/usuarios/static/usuarios/index_style.css` | 799 |
| 44 | `ObrasAIR/usuarios/static/usuarios/index_dinamico.css` | 299 |
| 45 | `ObrasAIR/usuarios/static/usuarios/inicio_sesion.css` | 271 |
| 46 | `ObrasAIR/usuarios/static/usuarios/registro.css` | 143 |
| 47 | `ObrasAIR/usuarios/static/usuarios/admin.css` | 371 |
| 48 | `ObrasAIR/usuarios/static/usuarios/perfil.css` | 263 |
| 49 | `ObrasAIR/usuarios/static/usuarios/img/hero.svg` | 33 |
| 50 | `ObrasAIR/usuarios/static/usuarios/img/login.svg` | 31 |

---

### `requirements.txt`

_8 líneas_

````text
asgiref==3.13.0
cffi==2.1.1
cryptography==50.0.2
Django==5.0.2
pycparser==3.12
PyMySQL==1.2.4
sqlparse==0.6.1
tzdata==2026.6
````

---

### `README.md`

_216 líneas_

````markdown
# ObrasAIR-Django

Sistema de información para optimizar la gestión de contratación en el sector de la construcción.

<div align="center">

# ObrasAIR

### Donde el talento y las oportunidades se encuentran

Una bolsa de empleo hecha para conectar empresas con las personas que las van a hacer crecer.

</div>

---

## ¿Qué es ObrasAIR?

ObrasAIR es una plataforma donde las empresas publican sus ofertas laborales y los
candidatos encuentran trabajo, se postulan y siguen el estado de su proceso, todo en
un mismo lugar. Está pensada para el sector de la construcción en Colombia: maestros
de obra, electricistas, plomeros, soldadores, obreros y demás oficios.

## Tecnologías

- **Python** + **Django 5.0.2** (vistas de servidor y plantillas, sin API REST).
- **MySQL / MariaDB** como base de datos, a través de **PyMySQL**.
- **HTML + CSS propios** (sin Bootstrap ni frameworks de JavaScript).
- Interfaz completamente en **español**.

## Roles

| Rol | Descripción | Estado |
|---|---|---|
| **Administrador** | Gestiona la plataforma y consulta métricas desde su panel. | ✅ Implementado |
| **Representante de empresa** | Registra su empresa y (a futuro) publica y gestiona ofertas. | ⚠️ Registro sí, panel no |
| **Aspirante** | Busca ofertas y se postula a ellas. | ✅ Implementado |

---

## Requisitos previos

- **Python 3.10 – 3.12** (recomendado 3.12; el proyecto se ha probado con 3.14,
  pero Django 5.0 solo soporta oficialmente hasta 3.12).
- **MySQL** o **MariaDB** en ejecución (por defecto en `localhost:3306`).
- **Git** (opcional, si clonas el repositorio).

## Instalación

1. Clona el repositorio (o descarga y descomprime el ZIP):

   ```bash
   git clone <url-del-repositorio>
   cd ObrasAIR-Django
   ```

2. Crea y activa un entorno virtual:

   ```bash
   python -m venv venv

   # Windows
   venv\Scripts\activate

   # Linux / macOS
   source venv/bin/activate
   ```

3. Instala las dependencias:

   ```bash
   pip install -r requirements.txt
   ```

4. Configura la base de datos. Revisa el bloque `DATABASES` en
   `ObrasAIR/ObrasAIR/settings.py` y ajusta usuario, contraseña, host y puerto si
   no coinciden con tu instalación local:

   ```python
   DATABASES = {
       'default': {
           'ENGINE': 'django.db.backends.mysql',
           'NAME': 'obras_air',
           'USER': 'root',
           'PASSWORD': 'admin123',
           'HOST': 'localhost',
           'PORT': '3306',
           'OPTIONS': {'charset': 'utf8mb4'},
       }
   }
   ```

5. Crea la base de datos `obras_air`. Tienes dos opciones:

   ```bash
   # Opción A: script incluido (DESTRUCTIVO: borra y recrea la base)
   cd ObrasAIR
   python reset_db.py
   ```

   ```sql
   -- Opción B: manualmente desde tu cliente MySQL/MariaDB
   CREATE DATABASE obras_air CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

6. Aplica las migraciones (desde la carpeta que contiene `manage.py`):

   ```bash
   cd ObrasAIR
   python manage.py migrate
   ```

7. Crea el usuario administrador. Como ObrasAIR usa un modelo de usuario
   personalizado, además del correo y la contraseña te pedirá tipo de documento,
   número de documento, nombres, apellidos, teléfono y dirección:

   ```bash
   python manage.py createsuperuser
   ```

8. Inicia el servidor:

   ```bash
   python manage.py runserver
   ```

9. Abre <http://127.0.0.1:8000/> en el navegador.

> ⚠️ Todos los comandos de `manage.py` se ejecutan **dentro de la carpeta
> `ObrasAIR/`**, no en la raíz del repositorio.

## Rutas principales

| Ruta | Qué es | Acceso |
|---|---|---|
| `/` | Landing con buscador y listado de ofertas | Público |
| `/registro/` | Registro de aspirantes y empresas | Público |
| `/iniciar-sesion/` | Inicio de sesión (con correo y contraseña) | Público |
| `/cerrar-sesion/` | Cierre de sesión (POST) | Autenticado |
| `/panel/` | Panel del administrador con métricas | Solo Administrador |
| `/panel/perfil/` | Edición del perfil del administrador | Solo Administrador |
| `/admin/` | Django admin (empresas, ofertas y postulaciones) | Usuarios `is_staff` |

## Estructura del proyecto

```
ObrasAIR-Django/
├── AGENTS.md              # Contexto detallado del proyecto (para agentes de IA)
├── README.md
├── requirements.txt
├── venv/                  # Entorno virtual (no se versiona)
└── ObrasAIR/              # Proyecto Django (aquí se ejecutan los comandos)
    ├── manage.py
    ├── reset_db.py        # DESTRUCTIVO: recrea la base obras_air
    ├── database_obrasair.sql   # Diseño SQL antiguo (no usar para migrar)
    ├── db.sqlite3         # Resto histórico, sin uso
    ├── ObrasAIR/          # Configuración: settings, urls, wsgi, asgi
    ├── usuarios/          # App principal: modelos, formularios, vistas y plantillas
    ├── oferta_empleo/     # Modelos de Empresa y OfertaEmpleo (sin vistas propias)
    └── postulaciones/     # Modelo de Postulacion (sin vistas propias)
```

Para el detalle archivo por archivo, el modelo de datos completo y las trampas del
proyecto, consulta [`AGENTS.md`](AGENTS.md).

## Estado del proyecto

**Implementado**

- Landing con búsqueda por texto, filtros (ciudad, jornada, contrato, salario),
  orden y paginación.
- Registro de aspirantes y de empresas (usuario + empresa + representante).
- Inicio y cierre de sesión por correo electrónico.
- Postulación de aspirantes con prevención de duplicados.
- Panel de administrador: métricas, últimas ofertas/usuarios/empresas y
  distribución por rol.
- Edición y eliminación de la cuenta del administrador.
- Django admin para empresas, ofertas y postulaciones.

**Pendiente**

- Panel del representante de empresa: publicar, editar y cerrar ofertas, y revisar
  postulantes.
- Sección del aspirante: "mis postulaciones" y seguimiento del estado.
- Carga de hoja de vida (PDF/DOC/DOCX): falta configurar archivos multimedia,
  formulario, vista y validaciones.
- Gestión del estado de las postulaciones por parte de la empresa.
- Recuperación de contraseña, páginas legales y enlaces del panel/footer.
- Pruebas automatizadas (los `tests.py` están vacíos).

## Comandos útiles

```bash
cd ObrasAIR

python manage.py check          # Verifica la configuración
python manage.py makemigrations # Genera migraciones tras cambiar modelos
python manage.py migrate        # Aplica migraciones
python manage.py showmigrations # Lista el estado de las migraciones
python manage.py test           # Ejecuta las pruebas
python manage.py shell          # Consola interactiva de Django
```

## Notas

- **No importes `database_obrasair.sql`**: es un diseño antiguo cuyos nombres de
  columnas y claves foráneas no coinciden con los modelos actuales. La fuente de
  verdad del esquema son las migraciones de Django.
- **`db.sqlite3` no se usa**: la base real es MySQL/MariaDB.
- **No borres** el contenido de `ObrasAIR/ObrasAIR/__init__.py`: contiene el parche
  que permite usar PyMySQL como driver de MySQL.
- La configuración actual es de **desarrollo**: `DEBUG=True`, `SECRET_KEY` y
  credenciales de base de datos están en el código. Antes de desplegar hay que
  moverlas a variables de entorno y desactivar `DEBUG`.
- `reset_db.py` **elimina** la base `obras_air` y la crea vacía; úsalo solo si estás
  seguro de perder los datos.
````

---

### `ObrasAIR/manage.py`

_22 líneas_

````python
#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ObrasAIR.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
````

---

### `ObrasAIR/reset_db.py`

_10 líneas_

````python
import getpass
import pymysql

clave = getpass.getpass('Contraseña de MariaDB (Enter si no tiene): ')
c = pymysql.connect(host='localhost', user='root', password=clave)
cur = c.cursor()
cur.execute('DROP DATABASE IF EXISTS obras_air')
cur.execute('CREATE DATABASE obras_air CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
c.close()
print('Base de datos obras_air creada y vacía')
````

---

### `ObrasAIR/database_obrasair.sql`

_180 líneas_

````sql
drop database obras_air;

create database obras_air;
use obras_air;

create table rol (
	-- Identificacion 
	id_rol int auto_increment,
    tipo_rol enum (	
		"Administrador", 
		"Representante de empresa", 
		"Aspirante"
	) not null,
	estado_rol tinyint default 1 not null,
    
    primary key (id_rol)
);

create table usuario (
	-- Identificacion
	id_usuario bigint auto_increment,
    tipo_documento enum (
        '(CC) Cedula de Ciudadania',
        '(CE) Cedula de Extranjeria',
        '(PA) Pasaporte',
        '(PPT) Permiso de Proteccion Temporal',
        '(PEP) Permiso Especial de Permanencia'
    ) not null,
    numero_documento bigint not null,
    usuario_id_rol int not null,
    
    -- Persona
    primer_nombre varchar(20) not null,
    segundo_nombre varchar(20) null,
    primer_apellido varchar(20) not null,
    segundo_apellido varchar(20) null,
    email_usuario varchar(120) not null,
    telefono_usuario bigint not null,
    
    -- Seguridad
    direccion_usuario varchar(120) not null,
    password_usuario varchar(200) not null,
    estado_usuario tinyint default 1 not null, 
    
    primary key (id_usuario),
    unique (numero_documento, email_usuario), 
    
    constraint usuario_fk_rol foreign key (usuario_id_rol) references rol (id_rol)
);

create table empresa(
	-- Identificacion
	id_empresa bigint auto_increment,
    nit_empresa bigint not null,
    nombre_comercial varchar(50) not null,
    razon_social varchar(150) not null,
    departamento enum(
		"Amazonas",
        "Antioquia",
        "Arauca",
        "Atlántico",
        "Bogotá D.C.",
        "Bolívar",
        "Boyacá",
		"Caldas",
        "Caquetá",
        "Casanare",
        "Cauca",
        "Cesar",
        "Chocó",
        "Córdoba",
        "Cundinamarca",
		"Guainía",
        "Guaviare",
        "Huila",
        "La Guajira",
        "Magdalena",
        "Meta",
        "Nariño",
		"Norte de Santander",
        "Putumayo",
        "Quindío",
        "Risaralda",
		"San Andrés y Providencia",
        "Santander",
        "Sucre",
        "Tolima",
        "Valle del Cauca",
		"Vaupés",
        "Vichada"
	) not null,
	ciudad varchar(60) not null,
    
    -- Contacto
    telefono_empresa bigint not null,
    email_empresa varchar(120) not null,
    direccion_empresa varchar(120) not null,
    estado_empresa tinyint default 1 not null,
    
    primary key (id_empresa),
    unique (nit_empresa)
);

create table representante_empresa(
	-- Identificacion
    id_representante_empresa bigint auto_increment,
    representante_id_usuario bigint not null,
    representante_nit_empresa bigint not null,
    cargo_representante varchar(50) not null,
	estado_representante tinyint not null default 1,
    
    primary key (id_representante_empresa),
    unique (representante_id_usuario, representante_nit_empresa),
    
    constraint representante_fk_usuario foreign key (representante_id_usuario) references usuario (id_usuario),
    constraint representante_fk_empresa foreign key (representante_nit_empresa) references empresa (id_empresa)
);

create table oferta_empleo (
	-- Identificacion
    id_oferta_empleo bigint auto_increment,
    nit_empresa bigint not null,
    
    -- Descripcion
    nombre_oferta varchar(120) not null,
    descripcion_oferta varchar(400) not null,
    requisitos_oferta varchar(200) not null,
    jornada_laboral enum ("Tiempo Completo", "Medio Tiempo", "Por Horas") not null,
    tiempo_horas int null,
    tipo_contrato enum ("Termino Fijo", "Termino Indefinido", "Prestacion De Servicios", "Obra O Labor", "Aprendizaje") not null,
    salario_oferta bigint not null,
    direccion_oferta varchar(125) not null,
    
    -- Estado
    fecha_oferta_creacion timestamp default current_timestamp,
    fecha_oferta_cierre datetime not null,
    estado_oferta tinyint not null default 1,
    
    primary key (id_oferta_empleo),
    
    constraint oferta_fk_empresa foreign key (nit_empresa) references empresa (nit_empresa)
);

create table postulacion (
	-- Identificacion
    id_postulacion bigint auto_increment,
    postulacion_id_usuario bigint not null,
    postulacion_id_oferta bigint not null,
    
    -- Estado
    estado_postulacion enum(
        "enviada", 
        "en_revision",
        "preseleccionada",
        "entrevista", 
        "rechazada", 
        "contratado", 
        "retirada"
    ) not null default "enviada",
    fecha_postulacion datetime not null default current_timestamp,
    fecha_actualizacion datetime not null default current_timestamp on update current_timestamp,
    
    primary key (id_postulacion),
    unique (postulacion_id_usuario, postulacion_id_oferta),
    
    constraint postulacion_fk_usuario foreign key (postulacion_id_usuario) references usuario (id_usuario),
    constraint postulacion_fk_oferta foreign key (postulacion_id_oferta) references oferta_empleo (id_oferta_empleo)
);

create table hoja_vida (
	-- Identificacion
    numero_documento bigint not null,
    ruta_archivo varchar(250) not null,
    nombre_archivo varchar(150) not null,
    fecha_subida timestamp default current_timestamp,
    
    primary key (numero_documento),
    
    constraint hoja_vida_fk_usuario foreign key (numero_documento) references usuario (numero_documento)
);
````

---

### `ObrasAIR/ObrasAIR/__init__.py`

_4 líneas_

````python
import pymysql

pymysql.version_info = (2, 2, 1, "final", 0)
pymysql.install_as_MySQLdb()
````

---

### `ObrasAIR/ObrasAIR/settings.py`

_137 líneas_

````python
"""
Django settings for ObrasAIR project.

Generated by 'django-admin startproject' using Django 5.0.2.

For more information on this file, see
https://docs.djangoproject.com/en/5.0/topics/settings/

For the full list of settings and their values, see
https://docs.djangoproject.com/en/5.0/ref/settings/
"""

from pathlib import Path

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/5.0/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-3ryldr2&_+uz8r)h(=+0svorif-t^eyvg1ymj5uo$#jj4z(tc7'

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = []


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    'usuarios.apps.UsuariosConfig',
    'oferta_empleo.apps.OfertaEmpleoConfig',
    'postulaciones.apps.PostulacionesConfig',
]

AUTH_USER_MODEL = 'usuarios.Usuario'

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'ObrasAIR.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'ObrasAIR.wsgi.application'


# Database
# https://docs.djangoproject.com/en/5.0/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'obras_air',
        'USER': 'root',
        'PASSWORD': 'admin123',
        'HOST': 'localhost',
        'PORT': '3306',
        'OPTIONS': {'charset': 'utf8mb4'},
    }
}

# Password validation
# https://docs.djangoproject.com/en/5.0/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.0/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.0/howto/static-files/

STATIC_URL = 'static/'

# Default primary key field type
# https://docs.djangoproject.com/en/5.0/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'inicio'
LOGOUT_REDIRECT_URL = 'inicio'
````

---

### `ObrasAIR/ObrasAIR/urls.py`

_30 líneas_

````python
"""
URL configuration for ObrasAIR project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path

urlpatterns = [
    path('admin/', admin.site.urls),
]

from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('usuarios.urls')),
]
````

---

### `ObrasAIR/ObrasAIR/asgi.py`

_16 líneas_

````python
"""
ASGI config for ObrasAIR project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.0/howto/deployment/asgi/
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ObrasAIR.settings')

application = get_asgi_application()
````

---

### `ObrasAIR/ObrasAIR/wsgi.py`

_16 líneas_

````python
"""
WSGI config for ObrasAIR project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.0/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ObrasAIR.settings')

application = get_wsgi_application()
````

---

### `ObrasAIR/usuarios/__init__.py`

_0 líneas_

````python

````

---

### `ObrasAIR/usuarios/apps.py`

_6 líneas_

````python
from django.apps import AppConfig


class UsuariosConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'usuarios'
````

---

### `ObrasAIR/usuarios/models.py`

_103 líneas_

````python
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


class Rol(models.Model):
    class Tipo(models.TextChoices):
        ADMIN = 'Administrador', 'Administrador'
        EMPRESA = 'Representante de empresa', 'Representante de empresa'
        ASPIRANTE = 'Aspirante', 'Aspirante'

    id_rol = models.AutoField(primary_key=True)
    tipo_rol = models.CharField(max_length=30, choices=Tipo.choices, unique=True)
    estado_rol = models.BooleanField(default=True)

    class Meta:
        db_table = 'rol'
        verbose_name_plural = 'roles'

    def __str__(self):
        return self.tipo_rol


class UsuarioManager(BaseUserManager):
    use_in_migrations = True

    def _crear(self, email, password, **extra):
        if not email:
            raise ValueError('El correo es obligatorio')
        usuario = self.model(email=self.normalize_email(email), **extra)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_user(self, email, password=None, **extra):
        if 'rol' not in extra and 'rol_id' not in extra:
            extra['rol'] = Rol.objects.get_or_create(tipo_rol=Rol.Tipo.ASPIRANTE)[0]
        return self._crear(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra['is_staff'] = True
        extra['is_superuser'] = True
        extra['rol'] = Rol.objects.get_or_create(tipo_rol=Rol.Tipo.ADMIN)[0]
        return self._crear(email, password, **extra)


class Usuario(AbstractBaseUser, PermissionsMixin):
    class TipoDocumento(models.TextChoices):
        CC = 'CC', '(CC) Cédula de Ciudadanía'
        CE = 'CE', '(CE) Cédula de Extranjería'
        PA = 'PA', '(PA) Pasaporte'
        PPT = 'PPT', '(PPT) Permiso de Protección Temporal'
        PEP = 'PEP', '(PEP) Permiso Especial de Permanencia'

    # Identificación
    id_usuario = models.BigAutoField(primary_key=True)
    tipo_documento = models.CharField(max_length=5, choices=TipoDocumento.choices)
    numero_documento = models.BigIntegerField(unique=True)
    rol = models.ForeignKey(Rol, on_delete=models.PROTECT, db_column='usuario_id_rol')

    # Persona
    primer_nombre = models.CharField(max_length=20)
    segundo_nombre = models.CharField(max_length=20, blank=True, null=True)
    primer_apellido = models.CharField(max_length=20)
    segundo_apellido = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(max_length=120, unique=True, db_column='email_usuario')
    telefono = models.BigIntegerField(db_column='telefono_usuario')

    # Seguridad
    direccion = models.CharField(max_length=120, db_column='direccion_usuario')
    password = models.CharField(max_length=200, db_column='password_usuario')
    is_active = models.BooleanField(default=True, db_column='estado_usuario')
    is_staff = models.BooleanField(default=False)

    objects = UsuarioManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['tipo_documento', 'numero_documento', 'primer_nombre',
                       'primer_apellido', 'telefono', 'direccion']

    class Meta:
        db_table = 'usuario'

    def get_full_name(self):
        partes = [self.primer_nombre, self.segundo_nombre,
                    self.primer_apellido, self.segundo_apellido]
        return ' '.join(p for p in partes if p)

    def get_short_name(self):
        return self.primer_nombre

    def __str__(self):
        return f'{self.get_full_name()} ({self.rol})'


class HojaVida(models.Model):
    usuario = models.OneToOneField(Usuario, on_delete=models.CASCADE,
                                    related_name='hoja_vida', db_column='id_usuario')
    archivo = models.FileField(upload_to='hojas_vida/', db_column='ruta_archivo')
    nombre_archivo = models.CharField(max_length=150)
    fecha_subida = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'hoja_vida'
````

---

### `ObrasAIR/usuarios/forms.py`

_151 líneas_

````python
from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.validators import RegexValidator
from django.db import transaction

from oferta_empleo.models import Empresa, RepresentanteEmpresa
from .models import Rol, Usuario

import re

from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.validators import RegexValidator
from django.db import transaction

LETRAS = RegexValidator(r'^[A-Za-zÁÉÍÓÚáéíóúÑñÜü\s]+$', 'Solo se permiten letras y espacios.')
NUMEROS = RegexValidator(r'^\d{5,12}$', 'Solo números, entre 5 y 12 dígitos')
CELULAR = RegexValidator(r'^3\d{9}$', 'Debe tener 10 dígitos y comenzar por 3')
NUM = {'inputmode': 'numeric'}

DEPARTAMENTOS = [
    'Amazonas', 'Antioquia', 'Arauca', 'Atlántico', 'Bogotá D.C.', 'Bolívar', 'Boyacá', 'Caldas',
    'Caquetá', 'Casanare', 'Cauca', 'Cesar', 'Chocó', 'Córdoba', 'Cundinamarca', 'Guainía',
    'Guaviare', 'Huila', 'La Guajira', 'Magdalena', 'Meta', 'Nariño', 'Norte de Santander',
    'Putumayo', 'Quindío', 'Risaralda', 'San Andrés y Providencia', 'Santander', 'Sucre',
    'Tolima', 'Valle del Cauca', 'Vaupés', 'Vichada',
]


class RegistroForm(forms.Form):
    # Solo se puede registrar un aspirante o un representante de empresa
    rol = forms.ChoiceField(
        choices=[('Aspirante', 'Aspirante'), ('Representante de empresa', 'Empresa')],
        widget=forms.HiddenInput, initial='Aspirante')

    # Datos personales
    tipo_documento = forms.ChoiceField(label='Tipo de documento', choices=Usuario.TipoDocumento.choices)
    numero_documento = forms.CharField(label='Número de documento', validators=[NUMEROS],
                                       widget=forms.TextInput(attrs=NUM))
    primer_nombre = forms.CharField(label='Primer nombre', max_length=20, validators=[LETRAS])
    segundo_nombre = forms.CharField(label='Segundo nombre', max_length=20, required=False, validators=[LETRAS])
    primer_apellido = forms.CharField(label='Primer apellido', max_length=20, validators=[LETRAS])
    segundo_apellido = forms.CharField(label='Segundo apellido', max_length=20, required=False, validators=[LETRAS])
    email = forms.EmailField(label='Correo electrónico', max_length=120,
                             widget=forms.EmailInput(attrs={'placeholder': 'nombre@gmail.com'}))
    telefono = forms.CharField(label='Teléfono', validators=[CELULAR],
                               widget=forms.TextInput(attrs={**NUM, 'maxlength': 10}))
    direccion = forms.CharField(label='Dirección', min_length=5, max_length=120)
    password = forms.CharField(label='Contraseña', widget=forms.PasswordInput)
    confirmar_password = forms.CharField(label='Confirmar contraseña', widget=forms.PasswordInput)

    # Datos de la empresa (obligatorios solo si el rol es empresa)
    nombre_comercial = forms.CharField(label='Nombre comercial', max_length=50, required=False)
    nit = forms.CharField(label='NIT', required=False, validators=[NUMEROS], widget=forms.TextInput(attrs=NUM))
    razon_social = forms.CharField(label='Razón social', max_length=150, required=False)
    departamento = forms.ChoiceField(label='Departamento', required=False,
                                     choices=[('', 'Selecciona...')] + [(d, d) for d in DEPARTAMENTOS])
    ciudad = forms.CharField(label='Ciudad', max_length=60, required=False)
    email_empresa = forms.EmailField(label='Correo de la empresa', max_length=120, required=False)
    telefono_empresa = forms.CharField(label='Teléfono de la empresa', required=False, validators=[CELULAR],
                                       widget=forms.TextInput(attrs={**NUM, 'maxlength': 10}))
    direccion_empresa = forms.CharField(label='Dirección de la empresa', min_length=5, max_length=120, required=False)
    cargo = forms.CharField(label='Tu cargo en la empresa', min_length=2, max_length=50, required=False,
                            widget=forms.TextInput(attrs={'placeholder': 'Ej. Gerente de Talento Humano'}))

    NOMBRES_PERSONALES = ['tipo_documento', 'numero_documento', 'primer_nombre', 'segundo_nombre',
                          'primer_apellido', 'segundo_apellido', 'email', 'telefono', 'direccion',
                          'password', 'confirmar_password']
    NOMBRES_EMPRESA = ['nombre_comercial', 'nit', 'razon_social', 'departamento', 'ciudad',
                       'email_empresa', 'telefono_empresa', 'direccion_empresa', 'cargo']
    completos = {'direccion', 'razon_social', 'direccion_empresa', 'cargo'}

    def campos_personales(self):
        return [self[n] for n in self.NOMBRES_PERSONALES]

    def campos_empresa(self):
        return [self[n] for n in self.NOMBRES_EMPRESA]

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if Usuario.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Ya existe una cuenta con este correo.')
        return email

    def clean_numero_documento(self):
        numero = self.cleaned_data['numero_documento']
        if Usuario.objects.filter(numero_documento=numero).exists():
            raise forms.ValidationError('Este documento ya está registrado.')
        return numero

    def clean(self):
        d = super().clean()
        if d.get('password'):
            if d['password'] != d.get('confirmar_password'):
                self.add_error('confirmar_password', 'Las contraseñas no coinciden.')
            else:
                try:
                    validate_password(d['password'])
                except forms.ValidationError as e:
                    self.add_error('password', e)

        if d.get('rol') == 'Representante de empresa':
            for nombre in self.NOMBRES_EMPRESA:
                if nombre not in self.errors and not d.get(nombre):
                    self.add_error(nombre, 'Este campo es obligatorio.')
            if d.get('nit') and Empresa.objects.filter(nit=d['nit']).exists():
                self.add_error('nit', 'Esta empresa ya está registrada.')
        return d

    @transaction.atomic
    def save(self):
        d = self.cleaned_data
        rol, _ = Rol.objects.get_or_create(tipo_rol=d['rol'])
        usuario = Usuario.objects.create_user(
            email=d['email'], password=d['password'], rol=rol,
            tipo_documento=d['tipo_documento'], numero_documento=int(d['numero_documento']),
            primer_nombre=d['primer_nombre'], segundo_nombre=d['segundo_nombre'] or None,
            primer_apellido=d['primer_apellido'], segundo_apellido=d['segundo_apellido'] or None,
            telefono=int(d['telefono']), direccion=d['direccion'],
        )
        if d['rol'] == 'Representante de empresa':
            empresa = Empresa.objects.create(
                nit=int(d['nit']), nombre_comercial=d['nombre_comercial'], razon_social=d['razon_social'],
                departamento=d['departamento'], ciudad=d['ciudad'], telefono=int(d['telefono_empresa']),
                email=d['email_empresa'], direccion=d['direccion_empresa'],
            )
            RepresentanteEmpresa.objects.create(usuario=usuario, empresa=empresa, cargo=d['cargo'])
        return usuario

class PerfilForm(forms.ModelForm):
    class Meta:
        model = Usuario
        fields = ['primer_nombre', 'segundo_nombre', 'primer_apellido', 'segundo_apellido',
                  'email', 'telefono', 'direccion']
        labels = {'primer_nombre': 'Primer nombre', 'segundo_nombre': 'Segundo nombre',
                  'primer_apellido': 'Primer apellido', 'segundo_apellido': 'Segundo apellido',
                  'email': 'Correo electrónico', 'telefono': 'Teléfono', 'direccion': 'Dirección'}
        widgets = {'telefono': forms.TextInput(attrs={'inputmode': 'numeric', 'maxlength': 10})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nombre in ('primer_nombre', 'segundo_nombre', 'primer_apellido', 'segundo_apellido'):
            self.fields[nombre].validators.append(LETRAS)
        for nombre in ('segundo_nombre', 'segundo_apellido'):
            self.fields[nombre].widget.attrs['placeholder'] = '—'

    def clean_telefono(self):
        telefono = self.cleaned_data['telefono']
        if not re.fullmatch(r'3\d{9}', str(telefono)):
            raise forms.ValidationError('Debe tener 10 dígitos y comenzar por 3.')
        return telefono
````

---

### `ObrasAIR/usuarios/views.py`

_184 líneas_

````python
from django.contrib.auth import login
from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.db.models import Count
from django.shortcuts import render
from django.urls import reverse, reverse_lazy
from django.views.generic import FormView, TemplateView

from oferta_empleo.models import Empresa, OfertaEmpleo
from postulaciones.models import Postulacion
from .forms import RegistroForm
from .models import Rol, Usuario

from django.contrib import messages
from django.contrib.auth import login, logout
from django.shortcuts import redirect, render
from django.views import View
from django.views.generic import FormView, TemplateView, UpdateView

from .forms import RegistroForm, PerfilForm

from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme


def IndexView(request):
    return render(request, 'usuarios/index.html')


class InicioSesionView(LoginView):
    template_name = 'usuarios/inicio_sesion.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        destino = self.get_redirect_url()
        if destino:
            return destino
        if self.request.user.rol.tipo_rol == 'Administrador':
            return reverse('admin_index')
        return reverse('inicio')


class RegistroView(FormView):
    template_name = 'usuarios/registro.html'
    form_class = RegistroForm
    success_url = reverse_lazy('inicio')

    def form_valid(self, form):
        login(self.request, form.save())
        return super().form_valid(form)


class SoloAdminMixin(UserPassesTestMixin):
    """Solo deja pasar a usuarios con rol Administrador."""
    def test_func(self):
        u = self.request.user
        return u.is_authenticated and u.rol.tipo_rol == 'Administrador'


class AdminIndexView(SoloAdminMixin, TemplateView):
    template_name = 'usuarios/admin/index.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        total = Usuario.objects.count()
        roles = Rol.objects.annotate(total=Count('usuario')).order_by('-total')
        ctx.update(
            total_usuarios=total,
            total_empresas=Empresa.objects.count(),
            ofertas_activas=OfertaEmpleo.objects.filter(activa=True).count(),
            total_postulaciones=Postulacion.objects.count(),
            ofertas=OfertaEmpleo.objects.select_related('empresa').order_by('-fecha_creacion')[:5],
            usuarios=Usuario.objects.select_related('rol').order_by('-id_usuario')[:5],
            empresas=Empresa.objects.annotate(n_ofertas=Count('ofertas')).order_by('-id')[:5],
            por_rol=[
                {'nombre': r.tipo_rol, 'total': r.total, 'pct': round(r.total * 100 / total) if total else 0}
                for r in roles
            ],
        )
        return ctx

class PerfilAdminView(SoloAdminMixin, UpdateView):
    form_class = PerfilForm
    template_name = 'usuarios/admin/perfil.html'
    success_url = reverse_lazy('admin_perfil')

    def get_object(self, queryset=None):
        # Copia nueva del usuario, para que la cabecera no cambie si el formulario tiene errores
        return Usuario.objects.get(pk=self.request.user.pk)

    def form_valid(self, form):
        messages.success(self.request, 'Cambios guardados correctamente.')
        return super().form_valid(form)


class EliminarCuentaView(SoloAdminMixin, View):
    def post(self, request):
        usuario = request.user
        hay_otro_admin = Usuario.objects.filter(
            rol__tipo_rol='Administrador', is_active=True).exclude(pk=usuario.pk).exists()
        if not hay_otro_admin:
            messages.error(request, 'No puedes eliminar la única cuenta de administrador.')
            return redirect('admin_perfil')
        logout(request)
        usuario.delete()
        return redirect('inicio')

SALARIOS = {'bajo': (None, 1500000), 'medio': (1500000, 3000000), 'alto': (3000000, None)}


def IndexView(request):
    ahora = timezone.now()
    activas = OfertaEmpleo.objects.filter(activa=True, empresa__activa=True, fecha_cierre__gte=ahora)
    ofertas = activas.select_related('empresa')

    jornadas = OfertaEmpleo.Jornada.choices
    contratos = OfertaEmpleo.Contrato.choices
    f = {
        'q': request.GET.get('q', '').strip(),
        'ciudad': request.GET.get('ciudad', '').strip(),
        'jornada': request.GET.get('jornada', ''),
        'contratos': request.GET.getlist('contrato'),
        'salario': request.GET.get('salario', ''),
        'orden': request.GET.get('orden', 'recientes'),
    }
    f['jornada_label'] = dict(jornadas).get(f['jornada'], '')

    if f['q']:
        ofertas = ofertas.filter(Q(nombre__icontains=f['q']) | Q(descripcion__icontains=f['q'])
                                 | Q(empresa__nombre_comercial__icontains=f['q']))
    if f['ciudad']:
        ofertas = ofertas.filter(empresa__ciudad__icontains=f['ciudad'])
    if f['jornada'] in dict(jornadas):
        ofertas = ofertas.filter(jornada=f['jornada'])
    validos = [c for c in f['contratos'] if c in dict(contratos)]
    if validos:
        ofertas = ofertas.filter(tipo_contrato__in=validos)
    minimo, maximo = SALARIOS.get(f['salario'], (None, None))
    if minimo:
        ofertas = ofertas.filter(salario__gte=minimo)
    if maximo:
        ofertas = ofertas.filter(salario__lte=maximo)
    ofertas = ofertas.order_by({'salario': '-salario', 'cierre': 'fecha_cierre'}.get(f['orden'], '-fecha_creacion'))

    pagina = Paginator(ofertas, 6).get_page(request.GET.get('page'))
    params = request.GET.copy()
    params.pop('page', None)

    ya_postuladas = set()
    if request.user.is_authenticated:
        ya_postuladas = set(Postulacion.objects.filter(usuario=request.user).values_list('oferta_id', flat=True))

    return render(request, 'usuarios/index.html', {
        'pagina': pagina, 'total': pagina.paginator.count, 'f': f,
        'jornadas': jornadas, 'contratos': contratos,
        'qs': params.urlencode(), 'ya_postuladas': ya_postuladas,
        'total_activas': activas.count(),
        'total_empresas': Empresa.objects.filter(activa=True).count(),
        'total_aspirantes': Usuario.objects.filter(rol__tipo_rol='Aspirante').count(),
    })


class PostularView(View):
    def post(self, request, pk):
        if not request.user.is_authenticated:
            return redirect('login')
        destino = request.POST.get('next', '')
        if not url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}):
            destino = reverse('inicio')

        if request.user.rol.tipo_rol != 'Aspirante':
            messages.error(request, 'Solo los aspirantes pueden postularse a una oferta.')
            return redirect(destino)

        oferta = get_object_or_404(OfertaEmpleo, pk=pk, activa=True, fecha_cierre__gte=timezone.now())
        _, creada = Postulacion.objects.get_or_create(usuario=request.user, oferta=oferta)
        if creada:
            messages.success(request, f'Te postulaste a «{oferta.nombre}». ¡Mucha suerte!')
        else:
            messages.info(request, 'Ya te habías postulado a esta oferta.')
        return redirect(destino)
````

---

### `ObrasAIR/usuarios/urls.py`

_18 líneas_

````python
from django.urls import path
from django.contrib.auth.views import LogoutView
from usuarios.views import (
    IndexView, InicioSesionView, RegistroView,
    AdminIndexView, PerfilAdminView, EliminarCuentaView,
    PostularView
)

urlpatterns = [
    path('', IndexView, name='inicio'),
    path('iniciar-sesion/', InicioSesionView.as_view(), name='login'),
    path('cerrar-sesion/', LogoutView.as_view(), name='logout'),
    path('registro/', RegistroView.as_view(), name='registro'),
    path('panel/', AdminIndexView.as_view(), name='admin_index'),
    path('panel/perfil/', PerfilAdminView.as_view(), name='admin_perfil'),
    path('panel/perfil/eliminar/', EliminarCuentaView.as_view(), name='admin_eliminar_cuenta'),
    path('ofertas/<int:pk>/postular/', PostularView.as_view(), name='postular'),
]
````

---

### `ObrasAIR/usuarios/admin.py`

_3 líneas_

````python
from django.contrib import admin

# Register your models here.
````

---

### `ObrasAIR/usuarios/tests.py`

_3 líneas_

````python
from django.test import TestCase

# Create your tests here.
````

---

### `ObrasAIR/usuarios/migrations/__init__.py`

_0 líneas_

````python

````

---

### `ObrasAIR/usuarios/migrations/0001_initial.py`

_72 líneas_

````python
# Generated by Django 5.0.2 on 2026-11-27 13:05

import django.db.models.deletion
import usuarios.models
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.CreateModel(
            name='Rol',
            fields=[
                ('id_rol', models.AutoField(primary_key=True, serialize=False)),
                ('tipo_rol', models.CharField(choices=[('Administrador', 'Administrador'), ('Representante de empresa', 'Representante de empresa'), ('Aspirante', 'Aspirante')], max_length=30, unique=True)),
                ('estado_rol', models.BooleanField(default=True)),
            ],
            options={
                'verbose_name_plural': 'roles',
                'db_table': 'rol',
            },
        ),
        migrations.CreateModel(
            name='Usuario',
            fields=[
                ('last_login', models.DateTimeField(blank=True, null=True, verbose_name='last login')),
                ('is_superuser', models.BooleanField(default=False, help_text='Designates that this user has all permissions without explicitly assigning them.', verbose_name='superuser status')),
                ('id_usuario', models.BigAutoField(primary_key=True, serialize=False)),
                ('tipo_documento', models.CharField(choices=[('CC', '(CC) Cédula de Ciudadanía'), ('CE', '(CE) Cédula de Extranjería'), ('PA', '(PA) Pasaporte'), ('PPT', '(PPT) Permiso de Protección Temporal'), ('PEP', '(PEP) Permiso Especial de Permanencia')], max_length=5)),
                ('numero_documento', models.BigIntegerField(unique=True)),
                ('primer_nombre', models.CharField(max_length=20)),
                ('segundo_nombre', models.CharField(blank=True, max_length=20, null=True)),
                ('primer_apellido', models.CharField(max_length=20)),
                ('segundo_apellido', models.CharField(blank=True, max_length=20, null=True)),
                ('email', models.EmailField(db_column='email_usuario', max_length=120, unique=True)),
                ('telefono', models.BigIntegerField(db_column='telefono_usuario')),
                ('direccion', models.CharField(db_column='direccion_usuario', max_length=120)),
                ('password', models.CharField(db_column='password_usuario', max_length=200)),
                ('is_active', models.BooleanField(db_column='estado_usuario', default=True)),
                ('is_staff', models.BooleanField(default=False)),
                ('groups', models.ManyToManyField(blank=True, help_text='The groups this user belongs to. A user will get all permissions granted to each of their groups.', related_name='user_set', related_query_name='user', to='auth.group', verbose_name='groups')),
                ('user_permissions', models.ManyToManyField(blank=True, help_text='Specific permissions for this user.', related_name='user_set', related_query_name='user', to='auth.permission', verbose_name='user permissions')),
                ('rol', models.ForeignKey(db_column='usuario_id_rol', on_delete=django.db.models.deletion.PROTECT, to='usuarios.rol')),
            ],
            options={
                'db_table': 'usuario',
            },
            managers=[
                ('objects', usuarios.models.UsuarioManager()),
            ],
        ),
        migrations.CreateModel(
            name='HojaVida',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('archivo', models.FileField(db_column='ruta_archivo', upload_to='hojas_vida/')),
                ('nombre_archivo', models.CharField(max_length=150)),
                ('fecha_subida', models.DateTimeField(auto_now_add=True)),
                ('usuario', models.OneToOneField(db_column='id_usuario', on_delete=django.db.models.deletion.CASCADE, related_name='hoja_vida', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'hoja_vida',
            },
        ),
    ]
````

---

### `ObrasAIR/oferta_empleo/__init__.py`

_0 líneas_

````python

````

---

### `ObrasAIR/oferta_empleo/apps.py`

_6 líneas_

````python
from django.apps import AppConfig


class OfertaEmpleoConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'oferta_empleo'
````

---

### `ObrasAIR/oferta_empleo/models.py`

_66 líneas_

````python
from django.conf import settings
from django.db import models


class Empresa(models.Model):
    nit = models.BigIntegerField(unique=True)
    nombre_comercial = models.CharField(max_length=50)
    razon_social = models.CharField(max_length=150)
    departamento = models.CharField(max_length=40)
    ciudad = models.CharField(max_length=60)
    telefono = models.BigIntegerField()
    email = models.EmailField(max_length=120)
    direccion = models.CharField(max_length=120)
    activa = models.BooleanField(default=True)

    class Meta:
        db_table = 'empresa'

    def __str__(self):
        return self.nombre_comercial


class RepresentanteEmpresa(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='representantes')
    cargo = models.CharField(max_length=50)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = 'representante_empresa'
        constraints = [
            models.UniqueConstraint(fields=['usuario', 'empresa'], name='representante_unico')
        ]


class OfertaEmpleo(models.Model):
    class Jornada(models.TextChoices):
        COMPLETO = 'completo', 'Tiempo completo'
        MEDIO = 'medio', 'Medio tiempo'
        HORAS = 'horas', 'Por horas'

    class Contrato(models.TextChoices):
        FIJO = 'fijo', 'Término fijo'
        INDEFINIDO = 'indefinido', 'Término indefinido'
        SERVICIOS = 'servicios', 'Prestación de servicios'
        OBRA = 'obra', 'Obra o labor'
        APRENDIZAJE = 'aprendizaje', 'Aprendizaje'

    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='ofertas')
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(max_length=400)
    requisitos = models.TextField(max_length=200)
    jornada = models.CharField(max_length=20, choices=Jornada.choices)
    tiempo_horas = models.IntegerField(null=True, blank=True)
    tipo_contrato = models.CharField(max_length=20, choices=Contrato.choices)
    salario = models.BigIntegerField()
    direccion = models.CharField(max_length=125)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_cierre = models.DateTimeField()
    activa = models.BooleanField(default=True)

    class Meta:
        db_table = 'oferta_empleo'

    def __str__(self):
        return self.nombre
````

---

### `ObrasAIR/oferta_empleo/views.py`

_3 líneas_

````python
from django.shortcuts import render

# Create your views here.
````

---

### `ObrasAIR/oferta_empleo/admin.py`

_6 líneas_

````python
from django.contrib import admin
from .models import Empresa, RepresentanteEmpresa, OfertaEmpleo

admin.site.register(Empresa)
admin.site.register(RepresentanteEmpresa)
admin.site.register(OfertaEmpleo)
````

---

### `ObrasAIR/oferta_empleo/tests.py`

_3 líneas_

````python
from django.test import TestCase

# Create your tests here.
````

---

### `ObrasAIR/oferta_empleo/migrations/__init__.py`

_0 líneas_

````python

````

---

### `ObrasAIR/oferta_empleo/migrations/0001_initial.py`

_73 líneas_

````python
# Generated by Django 5.0.2 on 2026-11-27 13:08

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Empresa',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nit', models.BigIntegerField(unique=True)),
                ('nombre_comercial', models.CharField(max_length=50)),
                ('razon_social', models.CharField(max_length=150)),
                ('departamento', models.CharField(max_length=40)),
                ('ciudad', models.CharField(max_length=60)),
                ('telefono', models.BigIntegerField()),
                ('email', models.EmailField(max_length=120)),
                ('direccion', models.CharField(max_length=120)),
                ('activa', models.BooleanField(default=True)),
            ],
            options={
                'db_table': 'empresa',
            },
        ),
        migrations.CreateModel(
            name='OfertaEmpleo',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=120)),
                ('descripcion', models.TextField(max_length=400)),
                ('requisitos', models.TextField(max_length=200)),
                ('jornada', models.CharField(choices=[('completo', 'Tiempo completo'), ('medio', 'Medio tiempo'), ('horas', 'Por horas')], max_length=20)),
                ('tiempo_horas', models.IntegerField(blank=True, null=True)),
                ('tipo_contrato', models.CharField(choices=[('fijo', 'Término fijo'), ('indefinido', 'Término indefinido'), ('servicios', 'Prestación de servicios'), ('obra', 'Obra o labor'), ('aprendizaje', 'Aprendizaje')], max_length=20)),
                ('salario', models.BigIntegerField()),
                ('direccion', models.CharField(max_length=125)),
                ('fecha_creacion', models.DateTimeField(auto_now_add=True)),
                ('fecha_cierre', models.DateTimeField()),
                ('activa', models.BooleanField(default=True)),
                ('empresa', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='ofertas', to='oferta_empleo.empresa')),
            ],
            options={
                'db_table': 'oferta_empleo',
            },
        ),
        migrations.CreateModel(
            name='RepresentanteEmpresa',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('cargo', models.CharField(max_length=50)),
                ('activo', models.BooleanField(default=True)),
                ('empresa', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='representantes', to='oferta_empleo.empresa')),
                ('usuario', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'representante_empresa',
            },
        ),
        migrations.AddConstraint(
            model_name='representanteempresa',
            constraint=models.UniqueConstraint(fields=('usuario', 'empresa'), name='representante_unico'),
        ),
    ]
````

---

### `ObrasAIR/postulaciones/__init__.py`

_0 líneas_

````python

````

---

### `ObrasAIR/postulaciones/apps.py`

_6 líneas_

````python
from django.apps import AppConfig


class PostulacionesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'postulaciones'
````

---

### `ObrasAIR/postulaciones/models.py`

_27 líneas_

````python
from django.conf import settings
from django.db import models


class Postulacion(models.Model):
    class Estado(models.TextChoices):
        ENVIADA = 'enviada', 'Enviada'
        EN_REVISION = 'en_revision', 'En revisión'
        PRESELECCIONADA = 'preseleccionada', 'Preseleccionada'
        ENTREVISTA = 'entrevista', 'Entrevista'
        RECHAZADA = 'rechazada', 'Rechazada'
        CONTRATADO = 'contratado', 'Contratado'
        RETIRADA = 'retirada', 'Retirada'

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name='postulaciones')
    oferta = models.ForeignKey('oferta_empleo.OfertaEmpleo', on_delete=models.CASCADE,
                               related_name='postulaciones')
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.ENVIADA)
    fecha_postulacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'postulacion'
        constraints = [
            models.UniqueConstraint(fields=['usuario', 'oferta'], name='postulacion_unica')
        ]
````

---

### `ObrasAIR/postulaciones/views.py`

_3 líneas_

````python
from django.shortcuts import render

# Create your views here.
````

---

### `ObrasAIR/postulaciones/admin.py`

_4 líneas_

````python
from django.contrib import admin
from .models import Postulacion

admin.site.register(Postulacion)
````

---

### `ObrasAIR/postulaciones/tests.py`

_3 líneas_

````python
from django.test import TestCase

# Create your tests here.
````

---

### `ObrasAIR/postulaciones/migrations/__init__.py`

_0 líneas_

````python

````

---

### `ObrasAIR/postulaciones/migrations/0001_initial.py`

_36 líneas_

````python
# Generated by Django 5.0.2 on 2026-11-27 13:08

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('oferta_empleo', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Postulacion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('estado', models.CharField(choices=[('enviada', 'Enviada'), ('en_revision', 'En revisión'), ('preseleccionada', 'Preseleccionada'), ('entrevista', 'Entrevista'), ('rechazada', 'Rechazada'), ('contratado', 'Contratado'), ('retirada', 'Retirada')], default='enviada', max_length=20)),
                ('fecha_postulacion', models.DateTimeField(auto_now_add=True)),
                ('fecha_actualizacion', models.DateTimeField(auto_now=True)),
                ('oferta', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='postulaciones', to='oferta_empleo.ofertaempleo')),
                ('usuario', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='postulaciones', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'postulacion',
            },
        ),
        migrations.AddConstraint(
            model_name='postulacion',
            constraint=models.UniqueConstraint(fields=('usuario', 'oferta'), name='postulacion_unica'),
        ),
    ]
````

---

### `ObrasAIR/usuarios/templates/usuarios/index.html`

_344 líneas_

````html
{% load static %}
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ObrasAIR | Empleo en construcción</title>
    <link rel="stylesheet" href="{% static 'usuarios/index_style.css' %}">
    <link rel="stylesheet" href="{% static 'usuarios/index_dinamico.css' %}">
</head>
<body>

<nav>
    <div class="wrap">
        <a href="{% url 'inicio' %}" class="logo"><img src="{% static 'usuarios/img/logo.png' %}" alt="" class="logo-img"><span>ObrasAIR</span></a>
        <div class="nav-links">
            <a href="#ofertas">Ofertas de empleo</a>
            {% if not user.is_authenticated %}<a href="#roles">Cómo funciona</a>{% endif %}
        </div>
        <div class="nav-actions">
            {% if user.is_authenticated %}
                {% if user.rol.tipo_rol == 'Administrador' %}
                    <a href="{% url 'admin_index' %}" class="btn btn-ghost">Mi panel</a>
                {% endif %}
                <form method="post" action="{% url 'logout' %}">
                    {% csrf_token %}
                    <button type="submit" class="btn btn-primary">Cerrar sesión</button>
                </form>
            {% else %}
                <a href="{% url 'login' %}" class="btn btn-ghost">Iniciar sesión</a>
                <a href="{% url 'registro' %}" class="btn btn-primary">Registrarse</a>
            {% endif %}
        </div>
    </div>
</nav>

<header class="hero">
    <div class="wrap">
        <h1>Tu próximo trabajo en obra empieza aquí</h1>
        <p class="lead">Maestros de obra, electricistas, plomeros y obreros encuentran vacantes reales en las mejores constructoras de Colombia.</p>
        <div class="hero-stats">
            <div><b>{{ total_activas }}</b><span>ofertas activas</span></div>
            <div><b>{{ total_empresas }}</b><span>empresas</span></div>
            <div><b>{{ total_aspirantes }}</b><span>aspirantes</span></div>
        </div>
    </div>
</header>

<section class="search">
    <div class="wrap">
        <form class="search-card" id="buscar" method="get" action="{% url 'inicio' %}#ofertas">
            <div class="search-row">
                <div class="field">
                    <label for="q">Oficio o cargo</label>
                    <input id="q" name="q" type="text" placeholder="Ej: Maestro de obra" value="{{ f.q }}">
                </div>
                <div class="field">
                    <label for="ciudad">Ciudad</label>
                    <input id="ciudad" name="ciudad" type="text" placeholder="Ej: Bogotá D.C." value="{{ f.ciudad }}">
                </div>
                <div class="field dd">
                    <label id="jornada-label">Jornada</label>
                    <button type="button" class="dd-btn" aria-haspopup="listbox" aria-expanded="false" aria-labelledby="jornada-label">
                        <span class="dd-value">{{ f.jornada_label|default:"Todas" }}</span>
                        <svg viewBox="0 0 24 24"><path d="M6 9l6 6 6-6"/></svg>
                    </button>
                    <ul class="dd-list" role="listbox">
                        <li role="option" data-valor="" aria-selected="{% if not f.jornada_label %}true{% else %}false{% endif %}">Todas</li>
                        {% for valor, etiqueta in jornadas %}
                        <li role="option" data-valor="{{ valor }}" aria-selected="{% if f.jornada == valor %}true{% else %}false{% endif %}">{{ etiqueta }}</li>
                        {% endfor %}
                    </ul>
                    <input type="hidden" name="jornada" value="{{ f.jornada }}">
                </div>
                <button class="btn btn-primary" type="submit">Buscar</button>
            </div>
            <div class="chips">
                Búsquedas populares:
                <a href="{% url 'inicio' %}?q=Maestro+de+obra#ofertas" class="chip">Maestro de obra</a>
                <a href="{% url 'inicio' %}?q=Electricista#ofertas" class="chip">Electricista</a>
                <a href="{% url 'inicio' %}?q=Plomero#ofertas" class="chip">Plomero</a>
                <a href="{% url 'inicio' %}?q=Soldador#ofertas" class="chip">Soldador</a>
                <a href="{% url 'inicio' %}?q=Ayudante#ofertas" class="chip">Ayudante de obra</a>
            </div>
        </form>
    </div>
</section>

<section class="ofertas" id="ofertas">
    <div class="wrap">
        {% for m in messages %}
            <div class="aviso-msg {{ m.tags }}" role="status">{{ m }}</div>
        {% endfor %}

        <div class="section-head">
            <div>
                <h2>Ofertas de empleo</h2>
                <p>{{ total }} {% if total == 1 %}vacante disponible{% else %}vacantes disponibles{% endif %}</p>
            </div>
            <div class="sort">Ordenar por
                <select name="orden" form="buscar" onchange="this.form.submit()">
                    <option value="recientes" {% if f.orden == 'recientes' %}selected{% endif %}>Más recientes</option>
                    <option value="salario" {% if f.orden == 'salario' %}selected{% endif %}>Mayor salario</option>
                    <option value="cierre" {% if f.orden == 'cierre' %}selected{% endif %}>Cierran pronto</option>
                </select>
            </div>
        </div>

        <div class="layout">
            <aside class="filters">
                <h3>Filtrar</h3>
                <fieldset>
                    <legend>Tipo de contrato</legend>
                    {% for valor, etiqueta in contratos %}
                    <label class="check"><input type="checkbox" name="contrato" value="{{ valor }}" form="buscar" {% if valor in f.contratos %}checked{% endif %}> {{ etiqueta }}</label>
                    {% endfor %}
                </fieldset>
                <fieldset>
                    <legend>Salario mensual</legend>
                    <label class="check"><input type="radio" name="salario" value="" form="buscar" {% if not f.salario %}checked{% endif %}> Cualquiera</label>
                    <label class="check"><input type="radio" name="salario" value="bajo" form="buscar" {% if f.salario == 'bajo' %}checked{% endif %}> Hasta $1.500.000</label>
                    <label class="check"><input type="radio" name="salario" value="medio" form="buscar" {% if f.salario == 'medio' %}checked{% endif %}> $1.500.000 a $3.000.000</label>
                    <label class="check"><input type="radio" name="salario" value="alto" form="buscar" {% if f.salario == 'alto' %}checked{% endif %}> Más de $3.000.000</label>
                </fieldset>
                <button class="btn btn-primary" type="submit" form="buscar">Aplicar filtros</button>
                <a href="{% url 'inicio' %}#ofertas" class="limpiar">Quitar filtros</a>
            </aside>

            <div class="grid">
                {% for o in pagina %}
                <article class="card">
                    <div class="card-top">
                        <div class="avatar">{{ o.empresa.nombre_comercial|slice:":2"|upper }}</div>
                        <div>
                            <div class="empresa">{{ o.empresa.nombre_comercial }}</div>
                            <div class="lugar">{{ o.empresa.ciudad }}, {{ o.empresa.departamento }}</div>
                        </div>
                        {% if not user.is_authenticated %}
                        <button type="button" class="save" aria-label="Guardar oferta" data-requiere-login data-oferta="{{ o.nombre }}">♡</button>
                        {% endif %}
                    </div>
                    <h3>{{ o.nombre }}</h3>
                    <div class="salario">${{ o.salario|floatformat:"0g" }} <small>/ mes</small></div>
                    <div class="tags">
                        <span class="tag">{{ o.get_jornada_display }}</span>
                        <span class="tag">{{ o.get_tipo_contrato_display }}</span>
                    </div>
                    <p class="desc">{{ o.descripcion }}</p>
                    <p class="req"><b>Requisitos:</b> {{ o.requisitos }}</p>
                    <div class="card-foot">
                        <div class="fechas">Publicada hace {{ o.fecha_creacion|timesince }}<br>Cierra el {{ o.fecha_cierre|date:"j M Y" }}</div>
                        {% if not user.is_authenticated %}
                            <button type="button" class="btn btn-primary" data-requiere-login data-oferta="{{ o.nombre }}">Postularme</button>
                        {% elif user.rol.tipo_rol == 'Aspirante' %}
                            {% if o.id in ya_postuladas %}
                                <span class="ya-postulado">Ya te postulaste</span>
                            {% else %}
                                <form method="post" action="{% url 'postular' o.id %}">
                                    {% csrf_token %}
                                    <input type="hidden" name="next" value="{{ request.get_full_path }}">
                                    <button type="submit" class="btn btn-primary">Postularme</button>
                                </form>
                            {% endif %}
                        {% endif %}
                    </div>
                </article>
                {% empty %}
                <div class="vacio-ofertas">
                    <h3>No encontramos ofertas con esos criterios</h3>
                    <p>Prueba con otras palabras o quita algunos filtros.</p>
                    <a href="{% url 'inicio' %}#ofertas" class="btn btn-outline">Ver todas las ofertas</a>
                </div>
                {% endfor %}

                {% if pagina.paginator.num_pages > 1 %}
                <div class="paginacion">
                    {% if pagina.has_previous %}<a class="btn btn-outline" href="?{{ qs }}{% if qs %}&{% endif %}page={{ pagina.previous_page_number }}#ofertas">Anterior</a>{% endif %}
                    <span>Página {{ pagina.number }} de {{ pagina.paginator.num_pages }}</span>
                    {% if pagina.has_next %}<a class="btn btn-outline" href="?{{ qs }}{% if qs %}&{% endif %}page={{ pagina.next_page_number }}#ofertas">Siguiente</a>{% endif %}
                </div>
                {% endif %}
            </div>
        </div>
    </div>
</section>

{% if not user.is_authenticated %}
<section class="roles" id="roles">
    <div class="wrap">
        <h2>ObrasAIR es para todos</h2>
        <p class="sub">Si buscas trabajo o necesitas contratar mano de obra calificada, empieza aquí.</p>
        <div class="roles-grid">
            <div class="rol a">
                <div class="ico">👷</div>
                <h3>Soy aspirante</h3>
                <p>Quiero que las empresas del sector construcción vean mi experiencia.</p>
                <ul>
                    <li>Crea tu hoja de vida digital gratis</li>
                    <li>Postúlate a varias vacantes</li>
                    <li>Sigue el estado de cada postulación</li>
                </ul>
                <a href="{% url 'registro' %}" class="btn btn-primary">Crear mi perfil</a>
            </div>
            <div class="rol e">
                <div class="ico">🏗️</div>
                <h3>Soy empresa</h3>
                <p>Necesito personal calificado para mis proyectos, de forma ágil y confiable.</p>
                <ul>
                    <li>Publica vacantes en minutos</li>
                    <li>Revisa las postulaciones recibidas</li>
                    <li>Gestiona preselección y entrevistas</li>
                </ul>
                <a href="{% url 'registro' %}" class="btn btn-light">Registrar empresa</a>
            </div>
        </div>
    </div>
</section>

<section class="cta">
    <div class="wrap">
        <h2>¿Listo para dar el siguiente paso?</h2>
        <p>Regístrate gratis y empieza hoy mismo.</p>
        <div class="btns">
            <a href="{% url 'registro' %}" class="btn btn-light">Crear perfil como aspirante</a>
            <a href="{% url 'login' %}" class="btn btn-ghost">Iniciar sesión</a>
        </div>
    </div>
</section>
{% endif %}

<footer>
    <div class="wrap footer-grid">
        <div class="f-brand">
            <a href="{% url 'inicio' %}" class="logo"><img src="{% static 'usuarios/img/logo.png' %}" alt="" class="logo-img"><span>ObrasAIR</span></a>
            <p>La bolsa de empleo del sector construcción en Colombia. Conectamos maestros de obra, electricistas, plomeros y obreros con las empresas que los necesitan.</p>
            <div class="redes">
                <a href="mailto:obrasair@gmail.com" aria-label="Correo"><svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/></svg></a>
                <a href="https://www.facebook.com/obrasair" target="_blank" aria-label="Facebook"><svg viewBox="0 0 24 24"><path d="M14 8h2V4.5h-2.5C11.2 4.5 10 6 10 8.3V11H7.5v3.5H10V21h3.5v-6.5H16l.5-3.5h-3V8.8c0-.5.2-.8.5-.8z"/></svg></a>
                <a href="https://www.instagram.com/obrasair" target="_blank" aria-label="Instagram"><svg viewBox="0 0 24 24"><rect x="3.5" y="3.5" width="17" height="17" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17" cy="7" r=".6"/></svg></a>
                <a href="https://x.com/obrasair" target="_blank" aria-label="X"><svg viewBox="0 0 24 24"><path d="M4 4l16 16M20 4L4 20"/></svg></a>
            </div>
        </div>
        <div class="f-col">
            <h4>Para aspirantes</h4>
            <ul>
                <li><a href="#ofertas">Buscar ofertas de empleo</a></li>
                <li><a href="{% url 'registro' %}">Crear mi hoja de vida</a></li>
                <li><a href="{% url 'login' %}">Iniciar sesión</a></li>
            </ul>
        </div>
        <div class="f-col">
            <h4>Para empresas</h4>
            <ul>
                <li><a href="{% url 'registro' %}">Registrar mi empresa</a></li>
                <li><a href="{% url 'login' %}">Publicar una oferta</a></li>
                <li><a href="{% url 'login' %}">Revisar postulaciones</a></li>
            </ul>
        </div>
        <div class="f-col">
            <h4>Contacto</h4>
            <ul>
                <li><a href="mailto:obrasair@gmail.com">obrasair@gmail.com</a></li>
                <li>Colombia</li>
                <li><a href="#">Preguntas frecuentes</a></li>
            </ul>
        </div>
    </div>
    <div class="f-bottom">
        <div class="wrap">
            <p>&copy; 2026 ObrasAIR. Todos los derechos reservados.</p>
            <div class="f-legal">
                <a href="#">Términos y condiciones</a>
                <a href="#">Política de privacidad</a>
                <a href="#">Tratamiento de datos</a>
            </div>
        </div>
    </div>
</footer>

{% if not user.is_authenticated %}
<dialog id="modal-login" class="modal-login" aria-labelledby="ml-titulo">
    <div class="ml-top">
        <button type="button" class="ml-cerrar" id="ml-cerrar" aria-label="Cerrar">&times;</button>
        <div class="ml-ico"><svg viewBox="0 0 24 24"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 018 0v3"/></svg></div>
        <h2 id="ml-titulo">Inicia sesión para continuar</h2>
    </div>
    <div class="ml-cuerpo">
        <p id="modal-texto"></p>
        <div class="ml-acc">
            <a href="{% url 'login' %}?next={{ request.get_full_path|urlencode }}" class="btn btn-primary">Iniciar sesión</a>
            <a href="{% url 'registro' %}" class="btn btn-outline">Crear una cuenta gratis</a>
        </div>
        <p class="ml-pie">Es rápido y no tiene costo.</p>
    </div>
</dialog>
{% endif %}

<script>
/* Desplegable personalizado de jornada */
document.querySelectorAll('.dd').forEach(function (dd) {
    var btn = dd.querySelector('.dd-btn');
    var valor = dd.querySelector('.dd-value');
    var input = dd.querySelector('input[type="hidden"]');
    var items = Array.from(dd.querySelectorAll('[role="option"]'));

    function abrir(si) { dd.classList.toggle('open', si); btn.setAttribute('aria-expanded', si); }
    function marcar(li) {
        items.forEach(function (i) { i.setAttribute('aria-selected', i === li); });
        valor.textContent = li.textContent;
        input.value = li.dataset.valor || '';
    }
    btn.addEventListener('click', function () { abrir(!dd.classList.contains('open')); });
    items.forEach(function (li) {
        li.addEventListener('click', function () { marcar(li); abrir(false); btn.focus(); });
    });
    document.addEventListener('click', function (e) { if (!dd.contains(e.target)) abrir(false); });
    dd.addEventListener('keydown', function (e) {
        var actual = items.findIndex(function (i) { return i.getAttribute('aria-selected') === 'true'; });
        if (e.key === 'Escape') { abrir(false); btn.focus(); }
        if (e.key === 'ArrowDown') { e.preventDefault(); marcar(items[Math.min(actual + 1, items.length - 1)]); }
        if (e.key === 'ArrowUp') { e.preventDefault(); marcar(items[Math.max(actual - 1, 0)]); }
    });
});

/* Modal: cualquier elemento con data-requiere-login lo abre */
var modal = document.getElementById('modal-login');
if (modal) {
    var texto = document.getElementById('modal-texto');
    var base = 'Para postularte a una oferta o guardarla necesitas una cuenta en ObrasAIR.';
    document.querySelectorAll('[data-requiere-login]').forEach(function (el) {
        el.addEventListener('click', function (e) {
            e.preventDefault();
            texto.textContent = el.dataset.oferta
                ? 'Para postularte a «' + el.dataset.oferta + '» necesitas iniciar sesión.'
                : base;
            modal.showModal();
        });
    });
    document.getElementById('ml-cerrar').addEventListener('click', function () { modal.close(); });
    modal.addEventListener('click', function (e) { if (e.target === modal) modal.close(); });
}
</script>
</body>
</html>
````

---

### `ObrasAIR/usuarios/templates/usuarios/inicio_sesion.html`

_97 líneas_

````html
{% load static %}
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ObrasAIR | Iniciar sesión</title>
    <link rel="stylesheet" href="{% static 'usuarios/index_style.css' %}">
    <link rel="stylesheet" href="{% static 'usuarios/inicio_sesion.css' %}">
</head>
<body>

<nav>
    <div class="wrap">
        <a href="{% url 'inicio' %}" class="logo"><img src="{% static 'usuarios/img/logo.png' %}" alt="" class="logo-img"><span>ObrasAIR</span></a>
        <div class="nav-actions" style="margin-left:auto">
            <a href="{% url 'inicio' %}" class="btn btn-ghost">Inicio</a>
            <a href="{% url 'registro' %}" class="btn btn-primary">Registrarse</a>
        </div>
    </div>
</nav>

<main class="pagina-auth">
    <div class="auth-card">

        <aside class="auth-lado">
            <h2>Todos los oficios<br>en un solo lugar</h2>
            <p>Vuelve a entrar a tu cuenta para seguir gestionando tus ofertas, postulaciones o tu perfil, justo donde lo dejaste.</p>
            <ul>
                <li>Consulta el estado de tus postulaciones</li>
                <li>Publica o revisa tus ofertas de empleo</li>
                <li>Gestiona los datos de tu perfil</li>
                <li>Todo en un solo lugar, siempre disponible</li>
            </ul>
        </aside>

        <section class="auth-form">
            <div class="auth-form-in">
                <h1>Inicia sesión</h1>
                <p class="sub">Ingresa con tu correo y contraseña para continuar.</p>

                {% if form.errors %}
                    <div class="aviso" role="alert">Correo o contraseña incorrectos.</div>
                {% endif %}

                <form method="post" action="{% url 'login' %}">
                    {% csrf_token %}
                    <input type="hidden" name="next" value="{{ next }}">

                    <div class="campo">
                        <label for="correo">Correo electrónico</label>
                        <input type="email" id="correo" name="username" required autofocus
                               placeholder="nombre@gmail.com" value="{{ form.username.value|default:'' }}">
                    </div>

                    <div class="campo">
                        <label for="clave">Contraseña</label>
                        <div class="pass">
                            <input type="password" id="clave" name="password" required placeholder="••••••••">
                            <button type="button" class="ver" aria-label="Mostrar contraseña">
                                <svg viewBox="0 0 24 24"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>
                            </button>
                        </div>
                    </div>

                    <a href="#" class="olvido">¿Olvidaste tu contraseña?</a>
                    <button type="submit" class="btn btn-primary enviar">Iniciar sesión</button>
                </form>

                <p class="pie">¿No tienes cuenta? <a href="{% url 'registro' %}">Regístrate</a></p>
            </div>
        </section>

    </div>
</main>

<footer class="footer-auth">
    <div class="wrap">
        <p>&copy; 2026 ObrasAIR. Todos los derechos reservados.</p>
        <div class="f-legal">
            <a href="#">Términos y condiciones</a>
            <a href="#">Política de privacidad</a>
        </div>
    </div>
</footer>

<script>
    var ver = document.querySelector('.ver');
    var clave = document.getElementById('clave');
    ver.addEventListener('click', function () {
        var oculto = clave.type === 'password';
        clave.type = oculto ? 'text' : 'password';
        ver.setAttribute('aria-label', oculto ? 'Ocultar contraseña' : 'Mostrar contraseña');
    });
</script>
</body>
</html>
````

---

### `ObrasAIR/usuarios/templates/usuarios/registro.html`

_126 líneas_

````html
{% load static %}
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ObrasAIR | Registro</title>
    <link rel="stylesheet" href="{% static 'usuarios/index_style.css' %}">
    <link rel="stylesheet" href="{% static 'usuarios/inicio_sesion.css' %}">
    <link rel="stylesheet" href="{% static 'usuarios/registro.css' %}">
</head>
<body>

<nav>
    <div class="wrap">
        <a href="{% url 'inicio' %}" class="logo"><img src="{% static 'usuarios/img/logo.png' %}" alt="" class="logo-img"><span>ObrasAIR</span></a>
        <div class="nav-actions" style="margin-left:auto">
            <a href="{% url 'inicio' %}" class="btn btn-ghost">Inicio</a>
            <a href="{% url 'login' %}" class="btn btn-primary">Iniciar sesión</a>
        </div>
    </div>
</nav>

<main class="pagina-auth registro">
    <div class="auth-card">

        <section class="auth-form">
            <div class="auth-form-in">
                <h1>Crea tu cuenta</h1>
                <p class="sub">Regístrate gratis y empieza a usar ObrasAIR hoy mismo.</p>

                <div class="selector-rol">
                    <button type="button" data-rol="Aspirante" class="activo">Soy aspirante</button>
                    <button type="button" data-rol="Representante de empresa">Soy empresa</button>
                </div>

                {% if form.errors %}
                    <div class="aviso" role="alert">Revisa los campos marcados e inténtalo de nuevo.</div>
                {% endif %}

                <form method="post" action="{% url 'registro' %}">
                    {% csrf_token %}
                    {{ form.rol }}

                    <div class="seccion">
                        <h2>Datos personales</h2>
                        <div class="grid-form">
                            {% for campo in form.campos_personales %}
                            <div class="campo{% if campo.name in form.completos %} completo{% endif %}{% if campo.errors %} con-error{% endif %}">
                                <label for="{{ campo.id_for_label }}">{{ campo.label }}{% if not campo.field.required %} <span class="opcional">(opcional)</span>{% endif %}</label>
                                {{ campo }}
                                {% for e in campo.errors %}<span class="error">{{ e }}</span>{% endfor %}
                            </div>
                            {% endfor %}
                        </div>
                    </div>

                    <div class="seccion" id="seccion-empresa" hidden>
                        <h2>Datos de la empresa</h2>
                        <div class="grid-form">
                            {% for campo in form.campos_empresa %}
                            <div class="campo{% if campo.name in form.completos %} completo{% endif %}{% if campo.errors %} con-error{% endif %}">
                                <label for="{{ campo.id_for_label }}">{{ campo.label }}</label>
                                {{ campo }}
                                {% for e in campo.errors %}<span class="error">{{ e }}</span>{% endfor %}
                            </div>
                            {% endfor %}
                        </div>
                    </div>

                    <button type="submit" class="btn btn-primary enviar" id="btn-registro">Crear mi perfil</button>
                </form>

                <p class="pie">¿Ya tienes cuenta? <a href="{% url 'login' %}">Inicia sesión</a></p>
            </div>
        </section>

        <aside class="auth-lado">
            <h2>Todos los oficios<br>en un solo lugar</h2>
            <p id="lateral-texto"></p>
            <ul id="lateral-lista"></ul>
        </aside>

    </div>
</main>

<footer class="footer-auth">
    <div class="wrap">
        <p>&copy; 2026 ObrasAIR. Todos los derechos reservados.</p>
        <div class="f-legal">
            <a href="#">Términos y condiciones</a>
            <a href="#">Política de privacidad</a>
        </div>
    </div>
</footer>

<script>
    var TEXTOS = {
        'Aspirante': {
            texto: 'Crea tu hoja de vida digital y deja que las mejores empresas del sector construcción te encuentren.',
            lista: ['Crea tu hoja de vida digital gratis', 'Postúlate a múltiples vacantes', 'Sé visible para cientos de empresas', 'Recibe notificaciones de nuevas ofertas'],
            boton: 'Crear mi perfil'
        },
        'Representante de empresa': {
            texto: 'Publica tus vacantes y accede a cientos de perfiles de maestros de obra, electricistas y más.',
            lista: ['Publica vacantes fácilmente', 'Accede a perfiles verificados', 'Filtra por oficio, experiencia y zona', 'Gestiona todas tus postulaciones'],
            boton: 'Registrar mi empresa'
        }
    };
    var rol = document.getElementById('id_rol');
    var botones = document.querySelectorAll('.selector-rol button');

    function aplicar(valor) {
        var t = TEXTOS[valor] || TEXTOS['Aspirante'];
        rol.value = valor in TEXTOS ? valor : 'Aspirante';
        botones.forEach(function (b) { b.classList.toggle('activo', b.dataset.rol === rol.value); });
        document.getElementById('seccion-empresa').hidden = rol.value !== 'Representante de empresa';
        document.getElementById('lateral-texto').textContent = t.texto;
        document.getElementById('lateral-lista').innerHTML = t.lista.map(function (i) { return '<li>' + i + '</li>'; }).join('');
        document.getElementById('btn-registro').textContent = t.boton;
    }
    botones.forEach(function (b) { b.addEventListener('click', function () { aplicar(b.dataset.rol); }); });
    aplicar(rol.value);
</script>
</body>
</html>
````

---

### `ObrasAIR/usuarios/templates/usuarios/admin/base_admin.html`

_57 líneas_

````html
{% load static %}
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block titulo %}Panel de administración{% endblock %} | ObrasAIR</title>
    <link rel="stylesheet" href="{% static 'usuarios/index_style.css' %}">
    <link rel="stylesheet" href="{% static 'usuarios/admin.css' %}">
    {% block css %}{% endblock %}
</head>
<body>

<nav>
    <div class="wrap">
        <a href="{% url 'admin_index' %}" class="logo">
            <img src="{% static 'usuarios/img/logo.png' %}" alt="" class="logo-img"><span>ObrasAIR</span>
            <em class="insignia">Administrador</em>
        </a>

        {# Los enlaces con almohadilla son temporales: se cambian por su ruta cuando existan las demás páginas #}
        <div class="nav-links">
            <a href="{% url 'admin_index' %}" class="{% if request.resolver_match.url_name == 'admin_index' %}activo{% endif %}">Inicio</a>
            <a href="#">Ofertas de empleo</a>
            <a href="#">Gestionar usuarios</a>
            <a href="#">Gestionar empresas</a>
            <a href="{% url 'admin_perfil' %}" class="{% if request.resolver_match.url_name == 'admin_perfil' %}activo{% endif %}">Mi perfil</a>
        </div>

        <div class="nav-actions">
            <form method="post" action="{% url 'logout' %}">
                {% csrf_token %}
                <button type="submit" class="btn btn-ghost">Cerrar sesión</button>
            </form>
        </div>
    </div>
</nav>

<header class="banda">
    <div class="wrap">
        <div>
            <h1>{% block banda_titulo %}{% endblock %}</h1>
            <p>{% block banda_texto %}{% endblock %}</p>
        </div>
        <span class="fecha">{% now "l j \d\e F \d\e Y" %}</span>
    </div>
</header>

{% block contenido %}{% endblock %}

<footer class="pie-admin">
    <div class="wrap"><p>&copy; 2026 ObrasAIR. Todos los derechos reservados.</p></div>
</footer>

{% block js %}{% endblock %}
</body>
</html>
````

---

### `ObrasAIR/usuarios/templates/usuarios/admin/index.html`

_112 líneas_

````html
{% extends 'usuarios/admin/base_admin.html' %}

{% block titulo %}Inicio{% endblock %}
{% block banda_titulo %}Hola, {{ user.primer_nombre }}{% endblock %}
{% block banda_texto %}Este es el resumen general de la plataforma ObrasAIR.{% endblock %}


{% block contenido %}
<div class="wrap">

    <section class="kpis">
        <div class="kpi">
            <div class="kpi-ico"><svg viewBox="0 0 24 24"><circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c0-3.6 2.9-6 6.5-6s6.5 2.4 6.5 6"/><path d="M16 4.5a3.5 3.5 0 010 7M18 14.5c2 .6 3.5 2.4 3.5 5.5"/></svg></div>
            <div><b>{{ total_usuarios }}</b><span>Usuarios registrados</span></div>
        </div>
        <div class="kpi">
            <div class="kpi-ico"><svg viewBox="0 0 24 24"><path d="M4 21V5l9-2v18M13 9h7v12M8 8h1M8 12h1M8 16h1M16 13h1M16 17h1M3 21h18"/></svg></div>
            <div><b>{{ total_empresas }}</b><span>Empresas</span></div>
        </div>
        <div class="kpi">
            <div class="kpi-ico"><svg viewBox="0 0 24 24"><rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a2 2 0 012-2h2a2 2 0 012 2v2M3 13h18"/></svg></div>
            <div><b>{{ ofertas_activas }}</b><span>Ofertas activas</span></div>
        </div>
        <div class="kpi">
            <div class="kpi-ico"><svg viewBox="0 0 24 24"><path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 14l2 2 4-4"/></svg></div>
            <div><b>{{ total_postulaciones }}</b><span>Postulaciones</span></div>
        </div>
    </section>

    <div class="cuerpo">

        <div class="col">
            <section class="panel">
                <div class="panel-cab">
                    <div><h2>Ofertas de empleo recientes</h2><p>Últimas publicadas en la plataforma</p></div>
                    <a href="#" class="ver">Ver todas</a>
                </div>
                {% for o in ofertas %}
                <div class="fila">
                    <div class="av">{{ o.empresa.nombre_comercial|slice:":2"|upper }}</div>
                    <div class="info">
                        <b>{{ o.nombre }}</b>
                        <span>{{ o.empresa.nombre_comercial }} en {{ o.empresa.ciudad }}</span>
                    </div>
                    <div class="der">
                        <b>${{ o.salario|floatformat:"0g" }}</b>
                        {% if o.activa %}<span class="estado on">Activa</span>{% else %}<span class="estado off">Inactiva</span>{% endif %}
                    </div>
                </div>
                {% empty %}
                <p class="vacio">Aún no hay ofertas publicadas.</p>
                {% endfor %}
            </section>

            <section class="panel">
                <div class="panel-cab">
                    <div><h2>Usuarios recientes</h2><p>Últimos registros en la plataforma</p></div>
                    <a href="#" class="ver">Ver todos</a>
                </div>
                {% for u in usuarios %}
                <div class="fila">
                    <div class="av redondo">{{ u.primer_nombre|slice:":1" }}{{ u.primer_apellido|slice:":1" }}</div>
                    <div class="info">
                        <b>{{ u.primer_nombre }} {{ u.primer_apellido }}</b>
                        <span>{{ u.rol.tipo_rol }}</span>
                    </div>
                    <div class="der">
                        {% if u.is_active %}<span class="estado on">Activo</span>{% else %}<span class="estado off">Inactivo</span>{% endif %}
                    </div>
                </div>
                {% empty %}
                <p class="vacio">Aún no hay usuarios registrados.</p>
                {% endfor %}
            </section>
        </div>

        <div class="col">
            <section class="panel">
                <div class="panel-cab">
                    <div><h2>Empresas</h2><p>Registradas en la plataforma</p></div>
                </div>
                {% for e in empresas %}
                <div class="fila">
                    <div class="av">{{ e.nombre_comercial|slice:":2"|upper }}</div>
                    <div class="info">
                        <b>{{ e.nombre_comercial }}</b>
                        <span>NIT {{ e.nit }}</span>
                    </div>
                    <div class="der"><b>{{ e.n_ofertas }}</b><span>ofertas</span></div>
                </div>
                {% empty %}
                <p class="vacio">Aún no hay empresas registradas.</p>
                {% endfor %}
                <a href="#" class="btn btn-primary accion">Gestionar empresas</a>
            </section>

            <section class="panel barras">
                <div class="panel-cab">
                    <div><h2>Usuarios por rol</h2><p>Distribución actual</p></div>
                </div>
                {% for r in por_rol %}
                <div class="barra">
                    <div class="barra-top"><span>{{ r.nombre }}</span><b>{{ r.total }}</b></div>
                    <div class="pista"><i style="width: {{ r.pct }}%"></i></div>
                </div>
                {% endfor %}
            </section>
        </div>

    </div>
</div>
{% endblock %}
````

---

### `ObrasAIR/usuarios/templates/usuarios/admin/perfil.html`

_100 líneas_

````html
{% extends 'usuarios/admin/base_admin.html' %}
{% load static %}

{% block titulo %}Mi perfil{% endblock %}
{% block banda_titulo %}Mi perfil{% endblock %}
{% block banda_texto %}Consulta y actualiza los datos de tu cuenta.{% endblock %}

{% block css %}<link rel="stylesheet" href="{% static 'usuarios/perfil.css' %}">{% endblock %}

{% block contenido %}
<div class="wrap">
    <form method="post" id="form-perfil" class="perfil-form{% if form.errors %} editando{% endif %}">
        {% csrf_token %}

        <section class="perfil-card">
            <div class="perfil-avatar">{{ user.primer_nombre|slice:":1" }}{{ user.primer_apellido|slice:":1" }}</div>
            <div class="perfil-id">
                <h2>{{ user.get_full_name }}</h2>
                <div class="chips-perfil">
                    <span class="chip rol">{{ user.rol.tipo_rol }}</span>
                    {% if user.is_active %}<span class="chip on">Activo</span>{% else %}<span class="chip off">Inactivo</span>{% endif %}
                </div>
                <p class="perfil-doc">{{ user.get_tipo_documento_display }} {{ user.numero_documento }}</p>
            </div>

            <div class="perfil-acc acc-ver">
                <button type="button" class="btn btn-primary" id="btn-editar">Editar perfil</button>
                <button type="button" class="btn btn-outline" id="btn-eliminar">Eliminar cuenta</button>
            </div>
            <div class="perfil-acc acc-edit">
                <button type="button" class="btn btn-outline" id="btn-cancelar">Cancelar</button>
                <button type="submit" class="btn btn-primary">Guardar cambios</button>
            </div>
        </section>

        {% for m in messages %}
            <div class="msg {{ m.tags }}" role="status">{{ m }}</div>
        {% endfor %}

        <div class="perfil-cuerpo">
            <section class="panel">
                <div class="panel-cab">
                    <div><h2>Datos personales</h2><p>Puedes editarlos con el botón Editar perfil</p></div>
                </div>
                <div class="campos">
                    {% for campo in form %}
                    <div class="campo{% if campo.name == 'email' or campo.name == 'direccion' %} completo{% endif %}{% if campo.errors %} con-error{% endif %}">
                        <label for="{{ campo.id_for_label }}">{{ campo.label }}</label>
                        {{ campo }}
                        {% for e in campo.errors %}<span class="error">{{ e }}</span>{% endfor %}
                    </div>
                    {% endfor %}
                </div>
            </section>

            <section class="panel">
                <div class="panel-cab">
                    <div><h2>Datos de la cuenta</h2><p>No se pueden modificar</p></div>
                </div>
                <div class="dato"><span>Rol</span><b>{{ user.rol.tipo_rol }}</b></div>
                <div class="dato"><span>Tipo de documento</span><b>{{ user.get_tipo_documento_display }}</b></div>
                <div class="dato"><span>Número de documento</span><b>{{ user.numero_documento }}</b></div>
                <div class="dato"><span>Estado</span><b>{% if user.is_active %}Activo{% else %}Inactivo{% endif %}</b></div>
            </section>
        </div>
    </form>
</div>

<dialog id="modal-eliminar" class="modal">
    <form method="post" action="{% url 'admin_eliminar_cuenta' %}">
        {% csrf_token %}
        <h2>¿Eliminar tu cuenta?</h2>
        <p>Se eliminará tu cuenta de forma permanente. No podrás recuperarla.</p>
        <div class="modal-acc">
            <button type="button" class="btn btn-outline" id="btn-cerrar-modal">Cancelar</button>
            <button type="submit" class="btn btn-peligro">Sí, eliminar</button>
        </div>
    </form>
</dialog>
{% endblock %}

{% block js %}
<script>
    var form = document.getElementById('form-perfil');
    var modal = document.getElementById('modal-eliminar');

    function modoEdicion(activo) {
        form.classList.toggle('editando', activo);
        form.querySelectorAll('.campo input').forEach(function (i) { i.readOnly = !activo; });
        if (activo) form.querySelector('.campo input').focus();
    }

    document.getElementById('btn-editar').addEventListener('click', function () { modoEdicion(true); });
    document.getElementById('btn-cancelar').addEventListener('click', function () { window.location.assign(window.location.pathname); });
    document.getElementById('btn-eliminar').addEventListener('click', function () { modal.showModal(); });
    document.getElementById('btn-cerrar-modal').addEventListener('click', function () { modal.close(); });

    modoEdicion({{ form.errors|yesno:"true,false" }});
</script>
{% endblock %}
````

---

### `ObrasAIR/usuarios/static/usuarios/index_style.css`

_799 líneas_

````css
@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700;800&family=Barlow:wght@400;500;600&display=swap');

:root {
    --navy: #0D1F3C;
    --navy-mid: #1A3560;
    --navy-light: #2B5197;
    --blue-deep: #0072ff;
    --blue: #0EA5E9;
    --blue-pale: #E0F2FE;
    --fog: #EEF2F8;
    --white: #FFFFFF;
    --text: #0D1F3C;
    --text-mid: #455A7A;
    --border: rgba(13, 31, 60, .1);
    --shadow-sm: 0 1px 2px rgba(13, 31, 60, .05), 0 8px 22px -10px rgba(13, 31, 60, .22);
    --shadow-lg: 0 2px 4px rgba(13, 31, 60, .06), 0 22px 40px -14px rgba(13, 31, 60, .32);
}

* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

html {
    scroll-behavior: smooth;
}

body {
    font-family: 'Barlow', sans-serif; 
    color: var(--text);
    background:var(--fog);
    line-height: 1.5;
    overflow-x: hidden;
}

a {
    color: inherit;
    text-decoration: none;
}

ul {
    list-style: none;
}

:focus-visible {
    outline: 3px solid var(--blue);
    outline-offset: 2px;
}

.wrap {
    width: 100%;
    max-width: 1180px;
    margin: 0 auto;
    padding: 0 32px;
}

h1, h2, h3 {
    font-family:'Barlow Condensed', sans-serif;
    line-height: 1.02;
}

nav {
    position: sticky;
    top: 0; z-index: 50;
    background: var(--navy);
    border-bottom: 2px solid var(--blue);
}

nav .wrap {
    height: 68px;
    display: flex;
    align-items: center;
    gap: 36px;
}

.logo {
    display: flex;
    align-items: center;
    gap: 10px; font-family: 'Barlow Condensed', sans-serif;
    font-weight: 800;
    font-size: 27px;
    color: var(--white);
    letter-spacing: .5px;
}

.logo-img {
    height: 38px;
    width: auto;
    display: block;
}

.nav-links {
    display: flex;
    gap: 26px;
    margin-right: auto;
}

.nav-links a {
    color: rgba(255, 255, 255, .72);
    font-weight: 500;
    font-size: 15px;
    padding: 6px 0;
}

.nav-links a:hover {
    color: var(--white);
}

.nav-actions {
    display: flex;
    gap: 10px;
}

.btn {
    display: inline-block;
    font-weight: 600;
    font-size: 15px;
    padding: 10px 22px;
    border-radius: 8px;
    border: 1.5px solid transparent;
    cursor: pointer;
    font-family: inherit;
    transition: transform .15s, background .2s, box-shadow .2s;
}

.btn:hover {
    transform: translateY(-2px);
}

.btn-ghost {
    color: var(--white);
    border-color: rgba(255, 255, 255, .3);
}

.btn-ghost:hover {
    border-color: var(--white);
}

.btn-primary, .btn-light {
    background: linear-gradient(135deg, #00c6ff 0%, #0072ff 100%);
    color: var(--white);
}

.btn-primary:hover, .btn-light:hover {
    opacity: .88;
}

.btn-outline {
    border-color: var(--navy);
    color: var(--navy);
}

.btn-outline:hover {
    background: var(--navy);
    color: var(--white);
}

.hero {
    position: relative;
    padding: 96px 0 170px;
    background:
        linear-gradient(100deg, rgba(13, 31, 60, .9) 0%, rgba(13, 31, 60, .45) 52%, rgba(13, 31, 60, 0) 100%),
        url('img/hero.svg') center / cover no-repeat,
        linear-gradient(135deg, var(--navy) 0%, var(--navy-light) 100%);
    border-radius: 0 0 50% 50% / 0 0 120px 120px;
    overflow: hidden;
}

.hero .wrap {
    position: relative;
    z-index: 2;
}

.hero h1 {
    font-weight: 800;
    font-size: clamp(46px, 6vw, 78px);
    color: var(--white);
    max-width: 680px;
    margin-bottom: 18px;
}

.hero .lead {
    color: rgba(255, 255, 255, .78);
    font-size: 18px;
    max-width: 500px;
}

.hero-stats {
    display: flex;
    gap: 44px;
    margin-top: 34px;
}

.hero-stats div {
    display: flex;
    flex-direction: column;
}

.hero-stats b {
    font: 800 34px 'Barlow Condensed', sans-serif;
    color: var(--white);
}

.hero-stats span {
    font-size: 13.5px;
    color: rgba(255, 255, 255, .62);
}

.search {
    position: relative;
    z-index: 5;
    margin-top: -92px;
}

.search-card {
    background: var(--white);
    border-radius: 18px;
    box-shadow: var(--shadow-lg);
    padding: 22px;
}

.search-row {
	display: grid;
	grid-template-columns: 1.4fr 1fr 1fr auto;
	align-items: stretch;
	gap: 12px;
}

.field {
	display: flex;
	flex-direction: column;
	justify-content: center;
	gap: 4px;
	min-height: 64px;
	background: var(--fog);
	border-radius: 10px;
	padding: 9px 16px;
	border: 1.5px solid transparent;
}

.field:focus-within {
    border-color: var(--blue);
    background: var(--white);
}

.field label {
    font-size: 12px;
    font-weight: 600;
    color: var(--text-mid);
}

.field input,
.field select {
	border: 0;
	background: transparent;
	font: 500 16px 'Barlow', sans-serif;
	color: var(--text);
	outline: none;
	width: 100%;
	height: auto;
	min-height: 0;
}

.field select {
	cursor: pointer;
}

.search-row .btn {
    padding: 0 38px;
    font-size: 17px;
}

.chips {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    margin-top: 16px;
    font-size: 14px;
    color: var(--text-mid);
}

.chip {
    background: var(--blue-pale);
    color: var(--navy-mid);
    padding: 5px 14px;
    border-radius: 99px;
    font-weight: 500;
    font-size: 14px;
    border: 1px solid transparent;
}

.chip:hover {
    border-color: var(--blue);
}

.ofertas {
    padding: 72px 0 64px;
}

.section-head {
    display: flex;
    justify-content: space-between;
    align-items: end;
    gap: 20px;
    margin-bottom: 28px;
    flex-wrap: wrap;
}

.section-head h2 {
    font-weight: 800;
    font-size: clamp(32px, 4vw, 46px);
}

.section-head p {
    color: var(--text-mid);
    margin-top: 6px;
}

.sort {
    font-size: 14px;
    color: var(--text-mid);
}

.sort select {
    font: 600 14px 'Barlow', sans-serif;
    color: var(--navy);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 7px 10px;
    background: var(--white);
    margin-left: 6px;
}

.layout {
    display: grid;
    grid-template-columns: 250px 1fr;
    gap: 28px;
    align-items: start;
}

.filters {
    background: var(--white);
    border-radius: 16px;
    padding: 22px;
    box-shadow: var(--shadow-sm);
    position: sticky;
    top: 92px;
}

.filters h3 {
    font-size: 22px;
    font-weight: 700;
    margin-bottom: 14px;
}

.filters fieldset {
    border: 0;
    margin-bottom: 18px;
    padding-bottom: 18px;
    border-bottom: 1px solid var(--border);
}

.filters fieldset:last-of-type {
    border: 0;
    margin: 0 0 16px;
    padding: 0;
}

.filters legend {
    font-weight: 600;
    font-size: 14px;
    margin-bottom: 8px;
}

.check {
    display: flex;
    align-items: center;
    gap: 9px;
    font-size: 14px;
    color: var(--text-mid);
    padding: 4px 0;
    cursor: pointer;
}

.check input {
    accent-color: var(--blue-deep);
    width: 16px;
    height: 16px;
}

.filters .btn {
    width: 100%;
    text-align: center;
}

.grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 22px;
}

.card {
    background: var(--white);
    border-radius: 16px;
    padding: 24px;
    display: flex;
    flex-direction: column;
    gap: 12px;
    box-shadow: var(--shadow-sm);
    transition: transform .25s, box-shadow .25s;
}

.card:hover {
    transform: translateY(-5px);
    box-shadow: var(--shadow-lg);
}

.card-top {
    display: flex;
    align-items: center;
    gap: 12px;
}

.avatar {
    width: 46px;
    height: 46px;
    flex: none;
    border-radius: 12px;
    background: linear-gradient(135deg, var(--navy-light), var(--blue));
    color: var(--white);
    display: grid;
    place-items: center;
    font: 800 19px 'Barlow Condensed', sans-serif;
}

.empresa {
    font-weight: 600;
    font-size: 15px;
}

.lugar {
    font-size: 13px;
    color: var(--text-mid);
}

.save {
    margin-left: auto;
    background: none;
    border: 0;
    font-size: 20px;
    cursor: pointer;
    color: var(--text-mid);
}

.card h3 {
    font-size: 25px;
    font-weight: 700;
}

.salario {
    font: 800 22px 'Barlow Condensed', sans-serif;
    color: var(--blue-deep);
}

.salario small {
    font: 500 13px 'Barlow', sans-serif;
    color: var(--text-mid);
}

.tags {
    display: flex;
    flex-wrap: wrap;
    gap: 7px;
}

.tag {
    font-size: 12.5px;
    font-weight: 600;
    padding: 4px 11px;
    border-radius: 6px;
    background: var(--fog);
    color: var(--navy-mid);
}

.tag.hot {
    background: var(--blue-pale);
    color: var(--blue-deep);
}

.desc {
    font-size: 14px;
    color: var(--text-mid);
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
}

.req {
    font-size: 13px;
    color: var(--text-mid);
}

.req b {
    color: var(--text);
}

.card-foot {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-top: auto;
    padding-top: 14px;
    border-top: 1px solid var(--border);
}

.fechas {
    font-size: 12.5px;
    color: var(--text-mid);
    line-height: 1.4;
}

.card-foot .btn {
    padding: 8px 18px;
    font-size: 14px;
}

.ver-mas {
    text-align: center;
    margin-top: 8px;
}

.roles {
    background: var(--white);
    padding: 76px 0;
    border-radius: 48px 48px 0 0;
    box-shadow: 0 -18px 40px -26px rgba(13, 31, 60, .25);
}

.roles h2 {
    font-weight: 800;
    font-size: clamp(32px, 4vw, 46px);
    text-align: center;
    margin-bottom: 8px;
}

.roles .sub {
    text-align: center;
    color: var(--text-mid);
    margin-bottom: 36px;
}

.roles-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 24px;
}

.rol {
    border-radius: 20px;
    padding: 34px;
}

.rol.a {
    background: var(--blue-pale);
}

.rol.e {
    background: var(--navy);
    color: var(--white);
}

.rol .ico {
    font-size: 38px;
    margin-bottom: 12px;
}

.rol h3 {
    font-size: 32px;
    font-weight: 800;
    margin-bottom: 8px;
}

.rol > p {
    margin-bottom: 16px;
    max-width: 420px;
    color: var(--text-mid);
}

.rol.e > p {
    color: rgba(255, 255, 255, .72);
}

.rol li {
    padding: 6px 0 6px 26px;
    position: relative;
    font-size: 15px;
}

.rol li::before {
    content: '✓';
    position: absolute;
    left: 0;
    font-weight: 700;
    color: var(--blue-deep);
}

.rol.e li::before {
    color: var(--blue);
}

.rol .btn {
    margin-top: 22px;
}

.cta {
    background: linear-gradient(135deg, var(--navy), var(--navy-light));
    color: var(--white);
    text-align: center;
    padding: 88px 0;
    border-radius: 48px 48px 0 0;
}

.cta h2 {
    font-weight: 800;
    font-size: clamp(38px, 5.5vw, 62px);
    margin-bottom: 12px;
}

.cta p {
    color: rgba(255, 255, 255, .72);
    font-size: 18px;
    margin-bottom: 30px;
}

.cta .btns {
    display: flex;
    gap: 14px;
    justify-content: center;
    flex-wrap: wrap;
}

footer {
    background: #091529;
    color: rgba(255, 255, 255, .65);
    padding-top: 64px;
}

.footer-grid {
    display: grid;
    grid-template-columns: 1.7fr 1fr 1fr 1.2fr;
    gap: 40px;
    padding-bottom: 48px;
}

.f-brand p {
    margin: 16px 0 22px;
    font-size: 14.5px;
    max-width: 340px;
    line-height: 1.65;
}

.f-col h4 {
    font: 700 19px 'Barlow Condensed', sans-serif;
    color: var(--white);
    letter-spacing: .5px;
    margin-bottom: 16px;
}

.f-col li {
    margin-bottom: 10px;
    font-size: 14.5px;
}

.f-col a {
    transition: color .2s;
}

.f-col a:hover {
    color: var(--blue);
}

.redes {
    display: flex;
    gap: 10px;
}

.redes a {
    width: 40px;
    height: 40px;
    border-radius: 50%;
    border: 1px solid rgba(255, 255, 255, .2);
    display: grid;
    place-items: center;
    color: var(--white);
    transition: background .2s, border-color .2s, transform .15s;
}

.redes a:hover {
    background: linear-gradient(135deg, #00c6ff 0%, #0072ff 100%);
    border-color: transparent;
    transform: translateY(-2px);
}

.redes svg {
    width: 18px;
    height: 18px;
    fill: none;
    stroke: currentColor;
    stroke-width: 1.8;
    stroke-linecap: round;
    stroke-linejoin: round;
}

.f-bottom {
    border-top: 1px solid rgba(255, 255, 255, .1);
}

.f-bottom .wrap {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    flex-wrap: wrap;
    padding-top: 20px;
    padding-bottom: 24px;
    font-size: 13.5px;
}

.f-legal {
    display: flex;
    gap: 22px;
    flex-wrap: wrap;
}

.f-legal a:hover {
    color: var(--white);
}

/* RESPONSIVE */
@media (max-width: 960px) {
    .layout, .roles-grid {
        grid-template-columns: 1fr;
    }

    .search-row {
        grid-template-columns: 1fr 1fr;
    }

    .search-row .btn {
        grid-column: 1 / -1;
        padding: 14px;
    }

    .filters {
        position: static;
    }

    .nav-links {
        display: none;
    }

    .nav-actions {
        margin-left: auto;
    }

    .hero {
        border-radius: 0 0 50% 50% / 0 0 70px 70px;
}
}

@media (max-width: 620px) {
    .wrap {
        padding: 0 18px;
    }

    .grid, .search-row {
        grid-template-columns: 1fr;
    }

    .hero-stats {
        gap: 26px;
    }

    .btn {
        padding: 9px 14px;
        font-size: 14px;
    }
}

@media (prefers-reduced-motion: reduce) {
    * {
        transition: none !important;
        scroll-behavior: auto !important;
    }
}
````

---

### `ObrasAIR/usuarios/static/usuarios/index_dinamico.css`

_299 líneas_

````css
/* Complementa index_style.css. Cárgalo después de ese archivo. */

/* Avisos (por ejemplo, al postularse) */
.aviso-msg {
	margin-bottom: 20px;
	padding: 13px 18px;
	border-radius: 12px;
	font-size: 14.5px;
	font-weight: 500;
	background: var(--blue-pale);
	color: var(--navy-mid);
}

.aviso-msg.error {
	background: #FEE2E2;
	color: #B91C1C;
}

/* Buscador y campos */
.search-row {
	display: grid;
	grid-template-columns: 1.4fr 1fr 1fr auto;
	gap: 12px;
}

.field {
	display: flex;
	flex-direction: column;
	gap: 4px;
	background: var(--fog);
	border-radius: 10px;
	padding: 9px 16px;
	border: 1.5px solid transparent;
}

.field input,
.field select {
	border: 0;
	background: transparent;
	font: 500 16px 'Barlow', sans-serif;
	color: var(--text);
	outline: none;
	width: 100%;
	height: auto;
}

.dd {
	position: relative;
}

.dd-btn {
	display: flex;
	align-items: center;
	justify-content: space-between;
	width: 100%;
	min-height: 24px;
	padding: 0;
	border: 0;
	background: transparent;
	color: var(--text);
	font: 500 16px 'Barlow', sans-serif;
	text-align: left;
	cursor: pointer;
}

.dd-btn > svg {
	width: 16px;
	height: 16px;
	flex: 0 0 16px;
	fill: none;
	stroke: currentColor;
	stroke-width: 2;
	stroke-linecap: round;
	stroke-linejoin: round;
	transition: transform .2s;
}

.dd-btn[aria-expanded="true"] > svg {
	transform: rotate(180deg);
}

.dd-list {
	display: none;
	position: absolute;
	top: calc(100% + 6px);
	left: 0;
	right: 0;
	z-index: 20;
	max-height: 220px;
	margin: 0;
	padding: 6px;
	overflow-y: auto;
	list-style: none;
	background: var(--white);
	border: 1px solid #D7E0EC;
	border-radius: 10px;
	box-shadow: var(--shadow-lg);
}

.dd.open .dd-list {
	display: block;
}

.dd-list [role="option"] {
	padding: 9px 10px;
	border-radius: 6px;
	color: var(--text);
	cursor: pointer;
}

.dd-list [role="option"]:hover,
.dd-list [role="option"][aria-selected="true"] {
	background: var(--blue-pale);
}

/* Filtros */
.limpiar {
	display: block;
	text-align: center;
	margin-top: 12px;
	font-size: 13.5px;
	font-weight: 600;
	color: var(--blue-deep);
}

.limpiar:hover {
	text-decoration: underline;
}

.sort select {
	height: auto;
	cursor: pointer;
}

/* Tarjetas */
.ya-postulado {
	font-size: 13px;
	font-weight: 700;
	color: var(--blue-deep);
	background: var(--blue-pale);
	padding: 8px 14px;
	border-radius: 8px;
}

.save:hover {
	color: var(--blue-deep);
}

.card-foot form {
	margin: 0;
}

/* Sin resultados y paginación */
.vacio-ofertas {
	grid-column: 1 / -1;
	text-align: center;
	background: var(--white);
	border-radius: 16px;
	box-shadow: var(--shadow-sm);
	padding: 48px 24px;
}

.vacio-ofertas h3 {
	font-size: 28px;
	font-weight: 800;
	margin-bottom: 8px;
}

.vacio-ofertas p {
	color: var(--text-mid);
	margin-bottom: 20px;
}

.paginacion {
	grid-column: 1 / -1;
	display: flex;
	justify-content: center;
	align-items: center;
	gap: 16px;
	margin-top: 8px;
	font-size: 14px;
	color: var(--text-mid);
}

.paginacion .btn {
	padding: 8px 18px;
	font-size: 14px;
}

/* Modal de inicio de sesión */
.modal-login {
	border: 0;
	border-radius: 20px;
	padding: 0;
	width: min(440px, 92vw);
	margin: auto;
	overflow: hidden;
	box-shadow: var(--shadow-lg);
	color: var(--text);
}

.modal-login::backdrop {
	background: rgba(13, 31, 60, .6);
	backdrop-filter: blur(3px);
}

.modal-login[open] {
	animation: ml-entrada .22s ease;
}

@keyframes ml-entrada {
	from {
		opacity: 0;
		transform: translateY(14px) scale(.98);
	}

	to {
		opacity: 1;
		transform: none;
	}
}

.ml-top {
	position: relative;
	padding: 30px 30px 24px;
	color: var(--white);
	background: linear-gradient(135deg, var(--navy), var(--navy-light));
}

.ml-ico {
	width: 54px;
	height: 54px;
	border-radius: 14px;
	display: grid;
	place-items: center;
	background: rgba(255, 255, 255, .14);
	margin-bottom: 16px;
}

.ml-ico svg {
	width: 26px;
	height: 26px;
	fill: none;
	stroke: var(--white);
	stroke-width: 1.8;
	stroke-linecap: round;
	stroke-linejoin: round;
}

.ml-top h2 {
	font: 800 32px/1.05 'Barlow Condensed', sans-serif;
}

.ml-cerrar {
	position: absolute;
	top: 14px;
	right: 14px;
	width: 34px;
	height: 34px;
	border: 0;
	border-radius: 50%;
	background: rgba(255, 255, 255, .14);
	color: var(--white);
	font-size: 22px;
	line-height: 1;
	cursor: pointer;
	transition: background .2s;
}

.ml-cerrar:hover {
	background: rgba(255, 255, 255, .28);
}

.ml-cuerpo {
	padding: 24px 30px 28px;
}

.ml-cuerpo p {
	color: var(--text-mid);
	font-size: 15px;
	margin-bottom: 22px;
}

.ml-acc {
	display: grid;
	gap: 10px;
}

.ml-acc .btn {
	text-align: center;
	padding: 13px;
	font-size: 16px;
}

.ml-cuerpo .ml-pie {
	text-align: center;
	font-size: 13px;
	margin: 16px 0 0;
}
````

---

### `ObrasAIR/usuarios/static/usuarios/inicio_sesion.css`

_271 líneas_

````css
.pagina-auth {
	position: relative;
	min-height: calc(100dvh - 70px);
	display: grid;
	place-items: center;
	padding: 56px 20px;
}

.pagina-auth::before {
	content: '';
	position: absolute;
	inset: 0 0 auto 0;
	height: 48%;
	background: linear-gradient(135deg, var(--navy) 0%, var(--navy-light) 100%);
	border-radius: 0 0 50% 50% / 0 0 100px 100px;
}

.auth-card {
	position: relative;
	z-index: 1;
	display: flex;
	width: 100%;
	max-width: 1020px;
	min-height: 600px;
	background: var(--white);
	border-radius: 24px;
	overflow: hidden;
	box-shadow: var(--shadow-lg);
}

/* Lado con imagen */
.auth-lado {
	flex: 1 1 44%;
	display: flex;
	flex-direction: column;
	justify-content: center;
	padding: 52px 44px;
	color: var(--white);
	border-radius: 0 56px 56px 0;
	background:
		linear-gradient(160deg, rgba(13, 31, 60, .86) 5%, rgba(13, 31, 60, .4) 100%),
		url('img/login.svg') center / cover no-repeat,
		linear-gradient(135deg, var(--navy), var(--navy-light));
}

.auth-lado h2 {
	font-weight: 800;
	font-size: 38px;
	margin-bottom: 14px;
}

.auth-lado > p {
	color: rgba(255, 255, 255, .78);
	font-size: 15px;
	line-height: 1.65;
	margin-bottom: 22px;
}

.auth-lado li {
	position: relative;
	padding: 9px 0 9px 26px;
	font-size: 14.5px;
	color: rgba(255, 255, 255, .9);
	border-bottom: 1px solid rgba(255, 255, 255, .12);
}

.auth-lado li:last-child {
	border-bottom: 0;
}

.auth-lado li::before {
	content: '✓';
	position: absolute;
	left: 0;
	color: var(--blue);
	font-weight: 700;
}

/* Formulario */
.auth-form {
	flex: 1 1 56%;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: 52px 40px;
}

.auth-form-in {
	width: 100%;
	max-width: 360px;
}

.auth-form h1 {
	font-weight: 800;
	font-size: 36px;
	margin-bottom: 6px;
}

.sub {
	color: var(--text-mid);
	font-size: 15px;
	margin-bottom: 26px;
}

.aviso {
	background: #FEE2E2;
	color: #B91C1C;
	font-size: 14px;
	padding: 12px 16px;
	border-radius: 10px;
	margin-bottom: 18px;
}

.campo {
	display: flex;
	flex-direction: column;
	gap: 6px;
	margin-bottom: 16px;
}

.campo label {
	font-size: 13px;
	font-weight: 600;
}

.campo input {
	width: 100%;
	min-height: 48px;
	padding: 11px 14px;
	border-radius: 10px;
	border: 1.5px solid transparent;
	background: var(--fog);
	font: 500 15px 'Barlow', sans-serif;
	color: var(--text);
	outline: none;
	transition: border-color .2s, background .2s, box-shadow .2s;
}

.campo input::placeholder {
	color: #94A3B8;
}

.campo input:focus {
	border-color: var(--blue);
	background: var(--white);
	box-shadow: 0 0 0 4px rgba(14, 165, 233, .12);
}

.pass {
	position: relative;
}

.pass input {
	padding-right: 50px;
}

.ver {
	position: absolute;
	right: 6px;
	top: 50%;
	transform: translateY(-50%);
	width: 38px;
	height: 38px;
	border: 0;
	background: transparent;
	border-radius: 8px;
	cursor: pointer;
	display: grid;
	place-items: center;
}

.ver:hover {
	background: var(--blue-pale);
}

.ver svg {
	width: 20px;
	height: 20px;
	fill: none;
	stroke: var(--text-mid);
	stroke-width: 1.8;
	stroke-linecap: round;
	stroke-linejoin: round;
}

.olvido {
	display: block;
	text-align: right;
	font-size: 13px;
	font-weight: 600;
	color: var(--blue-deep);
	margin: -4px 0 18px;
}

.olvido:hover {
	text-decoration: underline;
}

.enviar {
	width: 100%;
	padding: 14px;
	font-size: 16px;
}

.pie {
	text-align: center;
	font-size: 14px;
	color: var(--text-mid);
	margin-top: 22px;
}

.pie a {
	color: var(--blue-deep);
	font-weight: 600;
}

.pie a:hover {
	text-decoration: underline;
}

/* Pie de página compacto */
footer.footer-auth {
	padding: 0;
}

footer.footer-auth .wrap {
	display: flex;
	justify-content: space-between;
	align-items: center;
	gap: 14px;
	flex-wrap: wrap;
	padding-top: 22px;
	padding-bottom: 22px;
	font-size: 13.5px;
}

.footer-auth .f-legal {
	display: flex;
	gap: 22px;
}

.footer-auth .f-legal a:hover {
	color: var(--white);
}

@media (max-width: 820px) {
	.auth-card {
		flex-direction: column;
		min-height: 0;
	}

	.auth-form {
		order: 1;
		padding: 40px 24px;
	}

	.auth-lado {
		order: 2;
		border-radius: 40px 40px 0 0;
		padding: 40px 28px;
	}

	.pagina-auth {
		align-items: start;
		padding: 32px 14px 40px;
	}

	.pagina-auth::before {
		border-radius: 0 0 50% 50% / 0 0 60px 60px;
	}
}
````

---

### `ObrasAIR/usuarios/static/usuarios/registro.css`

_143 líneas_

````css
/* Se apoya en index_style.css e inicio_sesion.css. Aquí solo lo propio del registro. */

.registro .auth-card {
	max-width: 1120px;
}

.registro .auth-form {
	flex: 1 1 64%;
	align-items: flex-start;
	padding: 44px;
}

.registro .auth-form-in {
	max-width: none;
}

.registro .auth-lado {
	flex: 1 1 36%;
	border-radius: 56px 0 0 56px;
	padding: 48px 36px;
}

.registro .auth-lado h2 {
	font-size: 34px;
}

/* Selector de tipo de cuenta */
.selector-rol {
	display: flex;
	gap: 8px;
	background: var(--fog);
	padding: 6px;
	border-radius: 12px;
	margin-bottom: 24px;
}

.selector-rol button {
	flex: 1;
	border: 0;
	background: transparent;
	border-radius: 8px;
	padding: 12px;
	font: 600 14.5px 'Barlow', sans-serif;
	color: var(--text-mid);
	cursor: pointer;
	transition: background .2s, color .2s;
}

.selector-rol button.activo {
	background: var(--white);
	color: var(--blue-deep);
	box-shadow: var(--shadow-sm);
}

/* Secciones y campos */
.seccion {
	margin-bottom: 22px;
}

.seccion h2 {
	font: 700 15px 'Barlow Condensed', sans-serif;
	letter-spacing: .6px;
	text-transform: uppercase;
	color: var(--blue-deep);
	margin-bottom: 14px;
}

.grid-form {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 0 16px;
}

.campo.completo {
	grid-column: 1 / -1;
}

.campo label:has(+ input:required)::after,
.campo label:has(+ select:required)::after {
	content: ' *';
	color: #DC2626;
	font-weight: 800;
}

.opcional {
	font-weight: 400;
	color: var(--text-mid);
}

.campo select {
	width: 100%;
	min-height: 48px;
	padding: 11px 40px 11px 14px;
	border-radius: 10px;
	border: 1.5px solid transparent;
	font: 500 15px 'Barlow', sans-serif;
	color: var(--text);
	outline: none;
	cursor: pointer;
	appearance: none;
	background: var(--fog) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23455A7A' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M6 9l6 6 6-6'/%3E%3C/svg%3E") no-repeat right 14px center / 16px;
	transition: border-color .2s, box-shadow .2s;
}

.campo select:focus {
	border-color: var(--blue);
	box-shadow: 0 0 0 4px rgba(14, 165, 233, .12);
}

/* Errores del servidor */
.error {
	color: #B91C1C;
	font-size: 12.5px;
}

.campo.con-error input, .campo.con-error select {
	border-color: #DC2626;
	background: var(--white);
	box-shadow: 0 0 0 3px rgba(220, 38, 38, .1);
}

@media (max-width: 820px) {
	.registro .auth-form {
		order: 1;
		padding: 36px 22px;
	}

	.registro .auth-lado {
		order: 2;
		border-radius: 40px 40px 0 0;
		padding: 40px 28px;
	}
}

@media (max-width: 560px) {
	.grid-form {
		grid-template-columns: 1fr;
	}

	.campo.completo {
		grid-column: auto;
	}
}
````

---

### `ObrasAIR/usuarios/static/usuarios/admin.css`

_371 líneas_

````css
/* Panel de administración. Se apoya en index_style.css (variables, menú y botones). */

/* Menú */
.nav-links {
	gap: 4px;
}

.nav-links a {
	padding: 7px 14px;
	border-radius: 8px;
	font-size: 14px;
	border-bottom: 0;
}

.nav-links a:hover {
	background: rgba(255, 255, 255, .08);
}

.nav-links a.activo {
	color: var(--white);
	background: rgba(14, 165, 233, .22);
}

.insignia {
	font: 700 11px 'Barlow Condensed', sans-serif;
	font-style: normal;
	letter-spacing: 1.5px;
	text-transform: uppercase;
	color: var(--blue);
	background: rgba(14, 165, 233, .12);
	border: 1px solid rgba(14, 165, 233, .4);
	border-radius: 5px;
	padding: 2px 8px;
}

.nav-actions form {
	margin: 0;
}

.nav-actions .btn {
	padding: 8px 18px;
	font-size: 14px;
}

/* Banda superior con corte ovalado */
.banda {
	padding: 54px 0 124px;
	color: var(--white);
	border-radius: 0 0 50% 50% / 0 0 90px 90px;
	background:
		linear-gradient(100deg, rgba(13, 31, 60, .94) 20%, rgba(13, 31, 60, .72) 100%),
		url('img/hero.svg') center / cover no-repeat,
		linear-gradient(135deg, var(--navy), var(--navy-light));
}

.banda .wrap {
	display: flex;
	justify-content: space-between;
	align-items: flex-end;
	gap: 20px;
	flex-wrap: wrap;
}

.banda h1 {
	font-weight: 800;
	font-size: clamp(36px, 4.6vw, 52px);
}

.banda p {
	color: rgba(255, 255, 255, .74);
	margin-top: 8px;
	font-size: 16px;
}

.fecha {
	background: rgba(255, 255, 255, .1);
	border: 1px solid rgba(255, 255, 255, .22);
	border-radius: 99px;
	padding: 7px 18px;
	font-size: 13.5px;
}

/* Indicadores (se superponen a la banda) */
.kpis {
	position: relative;
	z-index: 2;
	margin-top: -78px;
	display: grid;
	grid-template-columns: repeat(4, 1fr);
	gap: 18px;
}

.kpi {
	display: flex;
	align-items: center;
	gap: 16px;
	background: var(--white);
	border-radius: 16px;
	padding: 22px;
	box-shadow: var(--shadow-sm);
	transition: transform .25s, box-shadow .25s;
}

.kpi:hover {
	transform: translateY(-4px);
	box-shadow: var(--shadow-lg);
}

.kpi-ico {
	flex: none;
	width: 54px;
	height: 54px;
	border-radius: 14px;
	display: grid;
	place-items: center;
	background: linear-gradient(135deg, var(--navy-light), var(--blue));
}

.kpi-ico svg {
	width: 26px;
	height: 26px;
	fill: none;
	stroke: var(--white);
	stroke-width: 1.8;
	stroke-linecap: round;
	stroke-linejoin: round;
}

.kpi b {
	display: block;
	font: 800 40px/1 'Barlow Condensed', sans-serif;
}

.kpi span {
	font-size: 13.5px;
	color: var(--text-mid);
}

/* Paneles */
.cuerpo {
	display: grid;
	grid-template-columns: 1fr 360px;
	gap: 22px;
	padding: 28px 0 64px;
	align-items: start;
}

.col {
	display: grid;
	gap: 22px;
}

.panel {
	background: var(--white);
	border-radius: 16px;
	box-shadow: var(--shadow-sm);
	overflow: hidden;
}

.panel-cab {
	display: flex;
	justify-content: space-between;
	align-items: center;
	gap: 12px;
	padding: 20px 24px 14px;
}

.panel-cab h2 {
	font: 800 23px 'Barlow Condensed', sans-serif;
}

.panel-cab p {
	font-size: 13px;
	color: var(--text-mid);
	margin-top: 2px;
}

.ver {
	font-size: 13px;
	font-weight: 600;
	color: var(--blue-deep);
	padding: 6px 14px;
	border-radius: 8px;
	border: 1px solid rgba(0, 114, 255, .25);
	white-space: nowrap;
	transition: background .2s;
}

.ver:hover {
	background: var(--blue-pale);
}

.fila {
	display: flex;
	align-items: center;
	gap: 14px;
	padding: 13px 24px;
	border-top: 1px solid var(--border);
	transition: background .15s;
}

.fila:hover {
	background: #F7F9FC;
}

.av {
	flex: none;
	width: 42px;
	height: 42px;
	border-radius: 11px;
	display: grid;
	place-items: center;
	background: linear-gradient(135deg, var(--navy-light), var(--blue));
	color: var(--white);
	font: 800 15px 'Barlow Condensed', sans-serif;
	letter-spacing: .5px;
}

.av.redondo {
	border-radius: 50%;
}

.info {
	min-width: 0;
	display: flex;
	flex-direction: column;
}

.info b {
	font-weight: 600;
	font-size: 14.5px;
}

.info span {
	font-size: 12.5px;
	color: var(--text-mid);
}

.der {
	margin-left: auto;
	display: flex;
	flex-direction: column;
	align-items: flex-end;
	gap: 4px;
}

.der b {
	font: 800 19px 'Barlow Condensed', sans-serif;
	color: var(--navy-light);
}

.der span:not(.estado) {
	font-size: 12px;
	color: var(--text-mid);
}

.estado {
	font-size: 11.5px;
	font-weight: 700;
	padding: 3px 10px;
	border-radius: 99px;
}

.estado.on {
	background: var(--blue-pale);
	color: var(--blue-deep);
}

.estado.off {
	background: #EEF1F6;
	color: #64748B;
}

.vacio {
	padding: 22px 24px;
	border-top: 1px solid var(--border);
	color: var(--text-mid);
	font-size: 14px;
}

.accion {
	display: block;
	text-align: center;
	margin: 16px 24px 22px;
}

/* Barras de distribución */
.barras {
	padding-bottom: 12px;
}

.barra {
	padding: 9px 24px;
}

.barra-top {
	display: flex;
	justify-content: space-between;
	font-size: 13.5px;
	margin-bottom: 6px;
}

.pista {
	height: 9px;
	background: var(--fog);
	border-radius: 99px;
	overflow: hidden;
}

.pista i {
	display: block;
	height: 100%;
	border-radius: 99px;
	background: linear-gradient(90deg, var(--blue), var(--blue-deep));
}

.pie-admin {
	background: var(--navy);
	color: rgba(255, 255, 255, .55);
	padding: 22px 0;
	font-size: 13.5px;
	text-align: center;
}

@media (max-width: 960px) {
	nav .wrap {
		height: auto;
		flex-wrap: wrap;
		gap: 10px 16px;
		padding-top: 10px;
		padding-bottom: 10px;
	}

	.nav-links {
		display: flex;
		order: 3;
		width: 100%;
		margin: 0;
		overflow-x: auto;
	}

	.nav-links a {
		white-space: nowrap;
	}

	.nav-actions {
		margin-left: auto;
	}

	.kpis {
		grid-template-columns: repeat(2, 1fr);
	}

	.cuerpo {
		grid-template-columns: 1fr;
	}

	.banda {
		border-radius: 0 0 50% 50% / 0 0 60px 60px;
	}
}

@media (max-width: 560px) {
	.kpis {
		grid-template-columns: 1fr;
	}

	.insignia {
		display: none;
	}
}
````

---

### `ObrasAIR/usuarios/static/usuarios/perfil.css`

_263 líneas_

````css
/* Mi perfil. Se apoya en index_style.css y admin.css (banda, paneles, botones). */

.perfil-card {
	position: relative;
	z-index: 2;
	margin-top: -78px;
	display: flex;
	align-items: center;
	gap: 24px;
	flex-wrap: wrap;
	background: var(--white);
	border-radius: 18px;
	box-shadow: var(--shadow-lg);
	padding: 26px 30px;
}

.perfil-avatar {
	flex: none;
	width: 92px;
	height: 92px;
	border-radius: 50%;
	display: grid;
	place-items: center;
	background: linear-gradient(135deg, var(--navy-light), var(--blue));
	color: var(--white);
	font: 800 36px 'Barlow Condensed', sans-serif;
	letter-spacing: 1px;
	box-shadow: 0 12px 26px -12px rgba(14, 165, 233, .8);
}

.perfil-id {
	flex: 1 1 260px;
	min-width: 0;
}

.perfil-id h2 {
	font: 800 34px/1.05 'Barlow Condensed', sans-serif;
	margin-bottom: 10px;
}

.chips-perfil {
	display: flex;
	flex-wrap: wrap;
	gap: 8px;
	margin-bottom: 8px;
}

.chip {
	font-size: 12.5px;
	font-weight: 700;
	padding: 4px 12px;
	border-radius: 99px;
}

.chip.rol {
	background: var(--navy);
	color: var(--white);
}

.chip.on {
	background: var(--blue-pale);
	color: var(--blue-deep);
}

.chip.off {
	background: #EEF1F6;
	color: #64748B;
}

.perfil-doc {
	font-size: 14px;
	color: var(--text-mid);
}

.perfil-acc {
	display: flex;
	gap: 10px;
	flex-wrap: wrap;
	margin-left: auto;
}

.perfil-form:not(.editando) .acc-edit {
	display: none;
}

.perfil-form.editando .acc-ver {
	display: none;
}

.btn-peligro {
	background: #DC2626;
	color: var(--white);
}

.btn-peligro:hover {
	background: #B91C1C;
}

.msg {
	margin-top: 20px;
	padding: 13px 18px;
	border-radius: 12px;
	font-size: 14.5px;
	font-weight: 500;
	background: var(--blue-pale);
	color: var(--navy-mid);
}

.msg.error {
	background: #FEE2E2;
	color: #B91C1C;
}

.perfil-cuerpo {
	display: grid;
	grid-template-columns: 1fr 340px;
	gap: 22px;
	padding: 24px 0 64px;
	align-items: start;
}

/* Campos: de lectura por defecto, editables al pulsar Editar perfil */
.campos {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 2px 18px;
	padding: 8px 24px 22px;
}

.campo {
	display: flex;
	flex-direction: column;
	gap: 6px;
	margin-bottom: 14px;
}

.campo.completo {
	grid-column: 1 / -1;
}

.campo label {
	font-size: 12.5px;
	font-weight: 600;
	color: var(--text-mid);
}

.campo input {
	width: 100%;
	min-height: 46px;
	padding: 10px 14px;
	border-radius: 10px;
	border: 1.5px solid transparent;
	background: var(--fog);
	font: 500 15px 'Barlow', sans-serif;
	color: var(--text);
	outline: none;
	transition: border-color .2s, background .2s, box-shadow .2s;
}

.campo input::placeholder {
	color: #94A3B8;
}

.campo input:focus {
	border-color: var(--blue);
	background: var(--white);
	box-shadow: 0 0 0 4px rgba(14, 165, 233, .12);
}

.perfil-form:not(.editando) .campo input {
	background: transparent;
	padding-left: 0;
	font-weight: 600;
	font-size: 16px;
	pointer-events: none;
	box-shadow: none;
}

.error {
	color: #B91C1C;
	font-size: 12.5px;
}

.campo.con-error input {
	border-color: #DC2626;
	background: var(--white);
}

.dato {
	display: flex;
	justify-content: space-between;
	gap: 14px;
	padding: 14px 24px;
	border-top: 1px solid var(--border);
}

.dato span {
	color: var(--text-mid);
	font-size: 13.5px;
}

.dato b {
	font-weight: 600;
	font-size: 14.5px;
	text-align: right;
}

/* Ventana de confirmación */
.modal {
	border: 0;
	border-radius: 18px;
	padding: 30px;
	width: min(440px, 92vw);
	margin: auto;
	box-shadow: var(--shadow-lg);
	color: var(--text);
}

.modal::backdrop {
	background: rgba(13, 31, 60, .55);
	backdrop-filter: blur(3px);
}

.modal h2 {
	font: 800 29px 'Barlow Condensed', sans-serif;
	margin-bottom: 8px;
}

.modal p {
	color: var(--text-mid);
	margin-bottom: 24px;
}

.modal-acc {
	display: flex;
	gap: 10px;
	justify-content: flex-end;
}

@media (max-width: 960px) {
	.perfil-cuerpo {
		grid-template-columns: 1fr;
	}

	.perfil-acc {
		margin-left: 0;
		width: 100%;
	}
}

@media (max-width: 560px) {
	.campos {
		grid-template-columns: 1fr;
	}

	.campo.completo {
		grid-column: auto;
	}

	.perfil-card {
		padding: 22px;
	}
}
````

---

### `ObrasAIR/usuarios/static/usuarios/img/hero.svg`

_33 líneas_

````xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 700" preserveAspectRatio="xMidYMid slice" xmlns:c2pa="http://c2pa.org/manifest">
<defs>
<linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b2a5c"/><stop offset=".6" stop-color="#1f6fd1"/><stop offset="1" stop-color="#7fd3f7"/></linearGradient>
<radialGradient id="g" cx=".75" cy=".95" r=".65"><stop offset="0" stop-color="#d4f1ff" stop-opacity=".95"/><stop offset="1" stop-color="#d4f1ff" stop-opacity="0"/></radialGradient>
<pattern id="w" width="22" height="26" patternUnits="userSpaceOnUse"><rect x="5" y="6" width="9" height="12" fill="#bfe6ff" opacity=".55"/></pattern>
<pattern id="l" width="26" height="26" patternUnits="userSpaceOnUse"><path d="M0 0L26 26M26 0L0 26" stroke="#08224a" stroke-width="3"/></pattern>
</defs>
<rect width="1600" height="700" fill="url(#s)"/>
<rect width="1600" height="700" fill="url(#g)"/>
<g fill="#5aa6e6" opacity=".35">
<rect x="620" y="430" width="90" height="270"/><rect x="720" y="380" width="70" height="320"/><rect x="800" y="450" width="110" height="250"/><rect x="930" y="340" width="80" height="360"/><rect x="1030" y="420" width="100" height="280"/><rect x="1150" y="360" width="90" height="340"/><rect x="1260" y="440" width="120" height="260"/><rect x="1400" y="390" width="90" height="310"/><rect x="1500" y="430" width="100" height="270"/>
</g>
<g>
<rect x="700" y="500" width="130" height="200" fill="#12356b"/><rect x="700" y="500" width="130" height="200" fill="url(#w)"/>
<rect x="990" y="430" width="120" height="270" fill="#0f2d5c"/><rect x="990" y="430" width="120" height="270" fill="url(#w)"/>
<rect x="1320" y="470" width="140" height="230" fill="#12356b"/><rect x="1320" y="470" width="140" height="230" fill="url(#w)"/>
<rect x="1480" y="520" width="120" height="180" fill="#0f2d5c"/><rect x="1480" y="520" width="120" height="180" fill="url(#w)"/>
</g>
<g stroke="#08224a" stroke-width="7" fill="none">
<path d="M1140 700V370M1215 700V370M1290 700V370"/>
<path d="M1130 640H1300M1130 580H1300M1130 520H1300M1130 460H1300M1130 400H1300"/>
</g>
<g fill="#08224a" stroke="#08224a">
<rect x="1356" y="140" width="22" height="560" fill="url(#l)" stroke-width="4"/>
<path d="M1100 134H1580V146H1100Z"/><path d="M1367 100L1344 134H1390Z"/>
<rect x="1500" y="146" width="40" height="34"/><rect x="1346" y="146" width="44" height="30" fill="#0d3a78"/>
<path d="M1367 100L1110 134M1367 100L1560 134" stroke-width="2"/>
<path d="M1190 146V330" stroke-width="2.5"/><rect x="1180" y="330" width="20" height="14"/>
<rect x="868" y="260" width="18" height="440" fill="url(#l)" stroke-width="4"/>
<path d="M700 255H1010V264H700Z"/><path d="M877 226L860 255H894Z"/><rect x="975" y="264" width="30" height="24"/>
<path d="M740 264V420" stroke-width="2"/><rect x="732" y="420" width="16" height="12"/>
</g>
<rect y="684" width="1600" height="16" fill="#061a3a"/></svg>
````

---

### `ObrasAIR/usuarios/static/usuarios/img/login.svg`

_31 líneas_

````xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 800" preserveAspectRatio="xMidYMid slice" xmlns:c2pa="http://c2pa.org/manifest">
<defs>
<linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#071a3a"/><stop offset=".55" stop-color="#17489a"/><stop offset="1" stop-color="#4aa9e8"/></linearGradient>
<radialGradient id="g" cx=".5" cy="1" r=".75"><stop offset="0" stop-color="#c9ecff" stop-opacity=".85"/><stop offset="1" stop-color="#c9ecff" stop-opacity="0"/></radialGradient>
<pattern id="w" width="28" height="30" patternUnits="userSpaceOnUse"><rect x="7" y="8" width="12" height="14" fill="#bfe6ff" opacity=".5"/></pattern>
<pattern id="l" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M0 0L24 24M24 0L0 24" stroke="#061a3a" stroke-width="2.5"/></pattern>
<pattern id="e" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M0 0H20M0 0V20" stroke="#061a3a" stroke-width="2" fill="none"/></pattern>
</defs>
<rect width="600" height="800" fill="url(#s)"/>
<rect width="600" height="800" fill="url(#g)"/>
<g fill="#8cc6f2" opacity=".28">
<rect x="20" y="520" width="80" height="280"/><rect x="110" y="450" width="70" height="350"/><rect x="190" y="560" width="90" height="240"/><rect x="520" y="480" width="90" height="320"/><rect x="40" y="610" width="120" height="190"/>
</g>
<g>
<rect x="300" y="420" width="200" height="380" fill="#0b2757"/>
<rect x="300" y="420" width="200" height="380" fill="url(#w)"/>
<rect x="150" y="610" width="110" height="190" fill="#0f2f66"/><rect x="150" y="610" width="110" height="190" fill="url(#w)"/>
</g>
<g stroke="#061a3a" stroke-width="7" fill="none">
<path d="M300 420V300M367 420V300M433 420V300M500 420V300"/>
<path d="M296 300H504M296 340H504M296 380H504M296 420H504"/>
</g>
<rect x="268" y="420" width="30" height="380" fill="url(#e)"/>
<g fill="#061a3a" stroke="#061a3a">
<rect x="540" y="130" width="22" height="670" fill="url(#l)" stroke-width="4"/>
<path d="M180 124H640V134H180Z"/><path d="M551 80L530 124H572Z"/>
<rect x="590" y="134" width="44" height="34"/><rect x="540" y="134" width="22" height="26" fill="#0d3a78"/>
<path d="M551 80L190 124M551 80L630 124" stroke-width="2"/>
<path d="M250 134V330" stroke-width="2.5"/><rect x="238" y="330" width="24" height="14"/><rect x="214" y="344" width="72" height="9"/>
</g>
<rect y="780" width="600" height="20" fill="#04142e"/></svg>
````
