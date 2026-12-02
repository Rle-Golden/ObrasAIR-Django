# ObrasAIR — Documento de traspaso completo

> **Propósito:** permitir que un agente de IA (pensado para Claude) trabaje sobre
> este proyecto **sin tener acceso al repositorio**. Aquí está todo: producto,
> arquitectura, configuración, modelo de datos, rutas, formularios, plantillas,
> estilos, estado real, deuda técnica, backlog y **el código fuente completo** en
> el Anexo A.
>
> **Fecha del traspaso:** 1 de diciembre de 2026.
> **Repositorio:** `ObrasAIR-Django` (rama `main`).
> **Ubicación local de referencia:** `C:\Users\ARLEY\OneDrive\Documentos\.github\ObrasAIR-Django`.
> **Nota:** esta versión documenta el estado **después** de los paneles de
> administrador (ofertas, usuarios, empresas y reportes PDF), el panel del
> aspirante (inicio, ofertas, perfil y hoja de vida), el panel de empresa
> (inicio y gestión) y el flujo de **solicitudes de vinculación por NIT**.

---

## 0. Reglas duras para el agente (leer primero)

1. **El proyecto se ejecuta desde `ObrasAIR/`**, la carpeta que contiene
   `manage.py`. La raíz del repo solo tiene `README.md`, `requirements.txt`,
   `AGENTS.md`, este documento y `venv/`.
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
7. **Queda código duplicado en `ObrasAIR/urls.py`** (dos listas `urlpatterns`;
   gana la última) y **en `usuarios/forms.py`** (imports repetidos al inicio; son
   inocuos). El antiguo `IndexView` duplicado de `usuarios/views.py` ya **no**
   existe: hoy hay una sola definición.
8. **No hay API REST.** Son vistas de servidor + plantillas HTML + CSS propio.
9. **La hoja de vida ya funciona**: `MEDIA_URL`/`MEDIA_ROOT` están definidos, hay
   formulario, vistas y plantilla. Solo se aceptan **PDF de hasta 5 MB** y se
   valida la cabecera `%PDF-`. **Postularse ahora exige tener hoja de vida.**
10. **La app `oferta_empleo` ya tiene vistas y URLs propias** para la gestión
    administrativa de ofertas (`/panel/ofertas/`). La vista del aspirante
    (`AspiranteOfertasView`) sigue viviendo en `usuarios/views.py`, pero su
    plantilla está en `oferta_empleo/templates/aspirante/ofertas.html`.
11. **`reportlab` es obligatorio** para el reporte PDF de usuarios. Está en
    `requirements.txt`; si falta, `/panel/usuarios/pdf/` falla con `ImportError`.
12. **`SolicitudVinculo` vive en `oferta_empleo`** y su lógica compartida en
    `oferta_empleo/reglas.py`. Un aspirante con solicitud pendiente **sigue
    siendo `Aspirante`**; solo al aprobarla el representante principal cambia su
    rol. No hay correos: la notificación es el contador de la navbar.
13. **Antes y después de cambiar algo ejecuta** `python manage.py check` y
    `python manage.py makemigrations --check --dry-run`.

---

## 1. Resumen ejecutivo

**ObrasAIR** es una bolsa de empleo para el sector de la construcción en Colombia.
Las empresas publican vacantes y los aspirantes (maestros de obra, electricistas,
plomeros, soldadores, obreros, etc.) se postulan y consultan el estado del proceso.

Es un monolito **Django 5.0.2** con:

- Modelo de usuario personalizado (`usuarios.Usuario`) autenticado **por correo**.
- Tres roles: `Administrador`, `Representante de empresa`, `Aspirante`.
- Landing pública con buscador, filtros, orden y paginación de ofertas.
- Registro público de aspirantes y de empresas. Para empresa el flujo es:
  - se ingresa el NIT (se comprueba por AJAX) y el cargo;
  - si el NIT **no existe**, un botón "Registrar empresa nueva" despliega el
    formulario completo y se crean empresa + representante;
  - si el NIT **existe**, la cuenta se crea como `Aspirante` y se envía una
    `SolicitudVinculo` al representante principal de esa empresa.
- Postulación de aspirantes con restricción de unicidad y **hoja de vida
  obligatoria**.
- Panel del administrador (`/panel/`):
  - métricas generales;
  - gestión de ofertas (filtrar, ver detalle, eliminar);
  - gestión de usuarios (filtrar, activar/inactivar, cambiar rol, **reporte PDF**);
  - gestión de empresas (listar, ver ficha, eliminar);
  - edición de su propio perfil y eliminación de su cuenta.
- Panel del aspirante (`/aspirante/`):
  - inicio con KPIs, postulaciones recientes, ofertas recientes y distribución por
    estado;
  - aviso de solicitud de vinculación pendiente y página
    `/aspirante/vincular-empresa/` para pedir el vínculo a una empresa existente;
  - listado de ofertas con filtros, tarjetas y vista maestro-detalle, con
    postulación en un clic;
  - perfil editable y **carga/reemplazo/eliminación/visualización de hoja de vida
    en PDF**.
- Panel de empresa (`/empresa/`):
  - inicio con KPIs de la empresa, ofertas y postulaciones;
  - gestión de la empresa (`/empresa/gestion/`): edición de datos y bandeja de
    solicitudes de vinculación con aprobar/rechazar (solo el representante
    principal).
- Django admin (`/admin/`) para empresas, representantes, ofertas, postulaciones y
  solicitudes de vinculación.

Lo que **no** existe aún: publicación/edición de ofertas desde el panel de empresa,
página "mis postulaciones" del aspirante (solo el resumen del inicio), cambio de
estado de postulaciones, recuperación de contraseña, páginas legales y pruebas
automatizadas.

---

## 2. Stack técnico y versiones

| Componente | Versión / detalle |
|---|---|
| Python | 3.14.6 en el `venv` local. Django 5.0 soporta oficialmente 3.10–3.12; se recomienda 3.12. |
| Django | 5.0.2 |
| Driver BD | PyMySQL 1.2.4 (con `pymysql.install_as_MySQLdb()`) |
| Base de datos | MySQL/MariaDB, base `obras_air`, charset `utf8mb4` |
| Reportes PDF | `reportlab==5.1.2` (requerido por `/panel/usuarios/pdf/`) |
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

Abrir <http://127.0.0.1:8000/>. La carpeta `ObrasAIR/media/hojas_vida/` se crea
automáticamente al subir la primera hoja de vida.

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
python manage.py check                         # System check identified no issues
python manage.py makemigrations --check --dry-run  # No changes detected
python manage.py showmigrations                # Todas las migraciones con [X]
python manage.py runserver                     # http://127.0.0.1:8000/
```

---

## 4. Estructura completa del repositorio

```
ObrasAIR-Django/                        <- raíz del repo
├── AGENTS.md                           <- guía operativa breve (se autocargan los agentes)
├── TRASPASO_COMPLETO.md                <- ESTE documento
├── README.md                           <- presentación e instalación para humanos
├── requirements.txt                    <- dependencias (incluye reportlab)
├── venv/                               <- entorno virtual (no se versiona)
└── ObrasAIR/                           <- proyecto Django (aquí se ejecutan los comandos)
    ├── manage.py                       <- CLI de Django
    ├── reset_db.py                     <- DESTRUCTIVO: dropea y recrea la BD obras_air
    ├── database_obrasair.sql           <- diseño SQL antiguo, NO usar
    ├── db.sqlite3                      <- resto histórico de SQLite, sin uso
    ├── media/                          <- se crea al subir la primera hoja de vida (no versionar)
    ├── ObrasAIR/                       <- paquete de configuración
    │   ├── __init__.py                 <- parche PyMySQL
    │   ├── settings.py
    │   ├── urls.py                     <- dos listas urlpatterns; gana la última
    │   ├── asgi.py
    │   └── wsgi.py
    ├── usuarios/                       <- APP PRINCIPAL: usuarios, paneles, CV
    │   ├── __init__.py
    │   ├── admin.py                    <- vacío (Usuario/Rol/HojaVida NO están en /admin/)
    │   ├── apps.py
    │   ├── context_processors.py       <- badge de solicitudes pendientes
    │   ├── forms.py                    <- RegistroForm, EmpresaForm, SolicitudVinculoForm, PerfilForm, HojaVidaForm
    │   ├── models.py                   <- Rol, Usuario, HojaVida
    │   ├── urls.py
    │   ├── views.py
    │   ├── tests.py                    <- stub vacío
    │   ├── migrations/
    │   │   ├── __init__.py
    │   │   ├── 0001_initial.py
    │   │   └── 0002_alter_hojavida_archivo.py
    │   ├── static/usuarios/
    │   │   ├── index_style.css
    │   │   ├── index_dinamico.css
    │   │   ├── inicio_sesion.css
    │   │   ├── registro.css
    │   │   ├── admin.css
    │   │   ├── perfil.css
    │   │   ├── gestion.css             <- tablas, filtros, maestro-detalle, modales
    │   │   ├── aspirante.css           <- KPIs, paneles, hoja de vida
    │   │   ├── empresa.css             <- panel de empresa y gestión
    │   │   └── img/
    │   │       ├── logo.png            <- binario (76 KB), no incluido en el anexo
    │   │       ├── hero.svg
    │   │       └── login.svg
    │   └── templates/usuarios/
    │       ├── index.html
    │       ├── inicio_sesion.html
    │       ├── registro.html
    │       ├── admin/
    │       │   ├── base_admin.html
    │       │   ├── index.html
    │       │   ├── perfil.html
    │       │   ├── empresas.html
    │       │   ├── empresa_detalle.html
    │       │   └── usuarios.html
    │       ├── aspirante/
    │       │   ├── base_aspirante.html
    │       │   ├── index.html
    │       │   ├── perfil.html
    │       │   └── vincular_empresa.html   <- solicitud de vínculo a empresa existente
    │       └── empresa/
    │           ├── base_empresa.html
    │           ├── index.html
    │           └── gestion.html            <- datos de la empresa + solicitudes
    ├── oferta_empleo/                  <- ofertas: modelos + vistas/URLs de admin + plantillas
    │   ├── __init__.py
    │   ├── admin.py                    <- registra Empresa, RepresentanteEmpresa, OfertaEmpleo, SolicitudVinculo
    │   ├── apps.py
    │   ├── models.py
    │   ├── reglas.py                   <- vínculo activo, representante principal, solicitudes
    │   ├── views.py                    <- AdminOfertasView, AdminOfertaEliminarView
    │   ├── urls.py                     <- /panel/ofertas/
    │   ├── tests.py                    <- stub vacío
    │   ├── migrations/
    │   │   ├── __init__.py
    │   │   ├── 0001_initial.py
    │   │   └── 0002_solicitudvinculo.py
    │   └── templates/
    │       ├── aspirante/ofertas.html          <- ofertas del aspirante
    │       └── oferta_empleo/admin/ofertas.html <- ofertas del administrador
    └── postulaciones/                  <- solo modelos (la acción vive en usuarios.views)
        ├── __init__.py
        ├── admin.py
        ├── apps.py
        ├── models.py
        ├── views.py                    <- vacío
        ├── tests.py                    <- stub vacío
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
| `TEMPLATES` | backend Django, `DIRS: []`, `APP_DIRS: True`, procesadores estándar + `usuarios.context_processors.solicitudes_pendientes` | Las plantillas viven en cada app; `oferta_empleo` aporta las suyas. El procesador propio agrega `solicitudes_pendientes` (contador para el badge de la navbar de empresa). |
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
| `MEDIA_URL` | `'/media/'` | Definido. |
| `MEDIA_ROOT` | `BASE_DIR / 'media'` | Definido. |

**No definidos:** `STATIC_ROOT`, `STATICFILES_DIRS`, `LOGGING`, `EMAIL_*`,
`SESSION_*`, `CSRF_TRUSTED_ORIGINS`, `AUTHENTICATION_BACKENDS` (se usa el
`ModelBackend` por defecto, que funciona con `USERNAME_FIELD='email'`).

**Servido de archivos multimedia:** `ObrasAIR/urls.py` **no** agrega
`static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)`. No hace falta para
el flujo actual porque la hoja de vida se sirve con `FileResponse` desde
`HojaVidaVerView`. Si en el futuro se usa `hoja.archivo.url`, habrá que agregar esa
ruta en `DEBUG`.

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
Usuario (1) ──── (N) SolicitudVinculo (N) ──── (1) Empresa
Usuario (1) ──── (N) SolicitudVinculo [respondido_por]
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
| `archivo` | `FileField` | `ruta_archivo` | `upload_to=ruta_hoja_vida`, `max_length=250` |
| `nombre_archivo` | `CharField(150)` | `nombre_archivo` | |
| `fecha_subida` | `DateTimeField` | `fecha_subida` | `auto_now_add` |

`ruta_hoja_vida(instance, filename)` (definida en `usuarios/models.py`) devuelve
`hojas_vida/<usuario_id>/<uuid4_hex>.pdf`; ignora el nombre original. Requiere
`import uuid` (ya agregado). La ruta se guarda en `ruta_archivo`.

**Migración:** `usuarios.0002_alter_hojavida_archivo` cambió el largo de la columna
a 250. Ya está aplicada en la BD de desarrollo.

La hoja de vida se usa en:

- `AspirantePerfilView` (contexto `hoja_vida`),
- `HojaVidaSubirView`, `HojaVidaEliminarView`, `HojaVidaVerView`,
- `PostularView` (bloquea la postulación si no existe).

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

`activo` **sí se usa**: un vínculo con `activo=False` no cuenta para el panel ni
para `primer_representante()`.

### 6.7 `oferta_empleo.SolicitudVinculo` → tabla `solicitud_vinculo`

Petición de un aspirante para vincularse a una empresa ya registrada.

| Campo | Tipo | Restricciones |
|---|---|---|
| `id` | `BigAutoField` | PK |
| `usuario` | `ForeignKey(Usuario)` | `CASCADE`, `related_name='solicitudes_vinculo'` |
| `empresa` | `ForeignKey(Empresa)` | `CASCADE`, `related_name='solicitudes'` |
| `cargo` | `CharField(50)` | cargo solicitado en la empresa |
| `estado` | `CharField(20)` | `pendiente` / `aprobada` / `rechazada`, default `pendiente` |
| `fecha_solicitud` | `DateTimeField` | `auto_now_add` |
| `fecha_respuesta` | `DateTimeField` | `null`, `blank` |
| `respondido_por` | `ForeignKey(Usuario)` | `SET_NULL`, `null`, `blank`, `related_name='solicitudes_respondidas'` |

`ordering = ['-fecha_solicitud']`; índice `(usuario, empresa)`.

**No hay restricción única de "una pendiente por usuario/empresa"** porque MySQL
no soporta índices parciales. Se valida en código: `RegistroForm` y
`SolicitudVinculoForm` rechazan una segunda solicitud pendiente, y el flujo de
aprobación crea/actualiza el `RepresentanteEmpresa`.

### 6.8 `oferta_empleo.OfertaEmpleo` → tabla `oferta_empleo`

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

### 6.9 `postulaciones.Postulacion` → tabla `postulacion`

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

Hay una migración inicial por app y una migración extra en `usuarios` y otra en
`oferta_empleo`. Orden de dependencias:

1. `usuarios.0001_initial` depende de `auth.0012_alter_user_first_name_max_length`.
   Crea `rol`, `usuario` (con M2M de permisos/grupos) y `hoja_vida`.
2. `usuarios.0002_alter_hojavida_archivo` altera `hoja_vida.archivo` a
   `max_length=250`.
3. `oferta_empleo.0001_initial` depende de `settings.AUTH_USER_MODEL`. Crea
   `empresa`, `oferta_empleo`, `representante_empresa` y la restricción
   `representante_unico`.
4. `oferta_empleo.0002_solicitudvinculo` crea `solicitud_vinculo`, su FK a
   `usuario` (dos veces: solicitante y `respondido_por`) y su índice.
5. `postulaciones.0001_initial` depende de `oferta_empleo.0001_initial` y de
   `AUTH_USER_MODEL`. Crea `postulacion` y `postulacion_unica`.

Consecuencia: **`usuarios` debe migrarse antes que las otras dos**, y cualquier
cambio en `Usuario` impacta a ambas. `makemigrations --check --dry-run` debe decir
`No changes detected`.

---

## 8. Autenticación, roles y permisos

- Login por **email** (`USERNAME_FIELD='email'`); el campo del formulario se llama
  `username` (requisito de `AuthenticationForm`).
- Contraseñas hasheadas con el hasher por defecto de Django (PBKDF2).
- `destino_por_rol(usuario)` (en `usuarios/views.py`) decide el destino:
  - `Administrador` → `admin_index` (`/panel/`);
  - `Aspirante` → `aspirante_index` (`/aspirante/`);
  - `Representante de empresa` → `empresa_index` (`/empresa/`).
  - **Ojo:** la función está definida dos veces en el archivo; la segunda
    definición (la que mapea empresa a `/empresa/`) es la que gana.
- `InicioSesionView.get_success_url()`: respeta `next` seguro; si no, usa
  `destino_por_rol`.
- `RegistroView.form_valid()`: guarda, hace `login()` y redirige con
  `destino_por_rol`. Si el registro generó una `SolicitudVinculo`, muestra un
  mensaje informativo indicando que queda pendiente de aprobación.
- `SoloAdminMixin` (`UserPassesTestMixin`) exige
  `user.is_authenticated and user.rol.tipo_rol == 'Administrador'`. Anónimos son
  redirigidos a `LOGIN_URL` con `?next=`; autenticados sin permiso reciben **403**.
- `SoloAspiranteMixin` exige `user.rol.tipo_rol == 'Aspirante'` (mismas reglas de
  redirección/403).
- `SoloRepresentanteMixin` exige `user.rol.tipo_rol == 'Representante de empresa'`
  (mismas reglas). No comprueba que el vínculo siga activo: eso lo valida cada
  vista con `vinculo_activo()`.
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
    path('', include('oferta_empleo.urls')),
]
```

| Ruta | Nombre | Vista | Método | Acceso | Plantilla |
|---|---|---|---|---|---|
| `/` | `inicio` | `usuarios.views.IndexView` | GET | Público | `usuarios/index.html` |
| `/iniciar-sesion/` | `login` | `InicioSesionView` | GET/POST | Público | `usuarios/inicio_sesion.html` |
| `/cerrar-sesion/` | `logout` | `LogoutView` | POST | Autenticado | — (redirige) |
| `/registro/` | `registro` | `RegistroView` | GET/POST | Público | `usuarios/registro.html` |
| `/registro/comprobar-nit/` | `comprobar_nit` | `ComprobarNitView` | GET | Público | — (JSON) |
| `/ofertas/<int:pk>/postular/` | `postular` | `PostularView` | POST | Autenticado + Aspirante + CV | — (redirige) |
| `/panel/` | `admin_index` | `AdminIndexView` | GET | Administrador | `usuarios/admin/index.html` |
| `/panel/perfil/` | `admin_perfil` | `PerfilAdminView` | GET/POST | Administrador | `usuarios/admin/perfil.html` |
| `/panel/perfil/eliminar/` | `admin_eliminar_cuenta` | `EliminarCuentaView` | POST | Administrador | — (redirige) |
| `/panel/ofertas/` | `admin_ofertas` | `oferta_empleo.views.AdminOfertasView` | GET | Administrador | `oferta_empleo/admin/ofertas.html` |
| `/panel/ofertas/<int:pk>/eliminar/` | `admin_oferta_eliminar` | `AdminOfertaEliminarView` | POST | Administrador | — (redirige) |
| `/panel/empresas/` | `admin_empresas` | `EmpresasAdminView` | GET | Administrador | `usuarios/admin/empresas.html` |
| `/panel/empresas/<int:pk>/` | `admin_empresa_detalle` | `EmpresaDetalleView` | GET | Administrador | `usuarios/admin/empresa_detalle.html` |
| `/panel/empresas/<int:pk>/eliminar/` | `admin_empresa_eliminar` | `EmpresaEliminarView` | POST | Administrador | — (redirige) |
| `/panel/usuarios/` | `admin_usuarios` | `UsuariosAdminView` | GET | Administrador | `usuarios/admin/usuarios.html` |
| `/panel/usuarios/pdf/` | `admin_usuarios_pdf` | `UsuariosPdfView` | GET | Administrador | — (PDF) |
| `/panel/usuarios/<int:pk>/estado/` | `admin_usuario_estado` | `UsuarioEstadoView` | POST | Administrador | — (redirige) |
| `/panel/usuarios/<int:pk>/rol/` | `admin_usuario_rol` | `UsuarioRolView` | POST | Administrador | — (redirige) |
| `/aspirante/` | `aspirante_index` | `AspiranteIndexView` | GET | Aspirante | `usuarios/aspirante/index.html` |
| `/aspirante/ofertas/` | `aspirante_ofertas` | `AspiranteOfertasView` | GET | Aspirante | `aspirante/ofertas.html` (en `oferta_empleo`) |
| `/aspirante/vincular-empresa/` | `aspirante_vincular_empresa` | `AspiranteVincularEmpresaView` | GET/POST | Aspirante | `usuarios/aspirante/vincular_empresa.html` |
| `/aspirante/perfil/` | `aspirante_perfil` | `AspirantePerfilView` | GET/POST | Aspirante | `usuarios/aspirante/perfil.html` |
| `/aspirante/perfil/eliminar/` | `aspirante_eliminar_cuenta` | `AspiranteEliminarCuentaView` | POST | Aspirante | — (redirige) |
| `/aspirante/hoja-de-vida/` | `aspirante_hoja_vida_ver` | `HojaVidaVerView` | GET | Aspirante | — (PDF) |
| `/aspirante/hoja-de-vida/subir/` | `aspirante_hoja_vida_subir` | `HojaVidaSubirView` | POST | Aspirante | — (redirige) |
| `/aspirante/hoja-de-vida/eliminar/` | `aspirante_hoja_vida_eliminar` | `HojaVidaEliminarView` | POST | Aspirante | — (redirige) |
| `/empresa/` | `empresa_index` | `EmpresaIndexView` | GET | Representante de empresa | `usuarios/empresa/index.html` |
| `/empresa/gestion/` | `empresa_gestion` | `EmpresaGestionView` | GET/POST | Representante de empresa | `usuarios/empresa/gestion.html` |
| `/empresa/solicitudes/<int:pk>/responder/` | `empresa_solicitud_responder` | `SolicitudResponderView` | POST | Representante **principal** | — (redirige) |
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
| `contrato` | múltiple | `getlist('contrato')`; se validan contra `OfertaEmpleo.Contrato.choices`. |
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
| `total_aspirantes` | count de usuarios con rol `Aspirante` (incluye inactivos) |

### 9.2 `InicioSesionView(LoginView)`

- `template_name = 'usuarios/inicio_sesion.html'`
- `redirect_authenticated_user = True` (si ya está logueado, no muestra el login).
- `get_success_url()`: respeta `next` seguro; si no, `destino_por_rol`.

### 9.3 `RegistroView(FormView)`

- `form_class = RegistroForm`.
- `form_valid`: `form.save()`, `login()` y redirección con `destino_por_rol`.
- Si `form.solicitud_pendiente` no es `None` (se pidió vínculo a una empresa ya
  existente), agrega un `messages.info` con el nombre de la empresa y la nota de
  que queda pendiente de aprobación; si no, el mensaje de éxito de siempre.

**`ComprobarNitView`** (endpoint **público** que usa el registro y la página de
vínculo del aspirante para saber si un NIT existe mientras se escribe):

- Lee `nit` de la query string; si no cumple `\d{5,12}` responde
  `{"valido": false}`.
- Si no existe: `{"valido": true, "existe": false}`.
- Si existe: `{"valido": true, "existe": true, "activa": <bool>,
  "nombre": <nombre_comercial>}`.
- **El servidor revalida siempre en el submit**; este endpoint es solo ayuda
  visual (no confiar en él para permisos ni para crear datos).

### 9.4 `AdminIndexView(SoloAdminMixin, TemplateView)`

Contexto:

| Variable | Contenido |
|---|---|
| `total_usuarios` | `Usuario.objects.count()` |
| `total_empresas` | `Empresa.objects.count()` |
| `ofertas_activas` | `OfertaEmpleo.objects.filter(activa=True).count()` (no mira vencimiento) |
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
4. **Si no tiene hoja de vida** → mensaje de error con `extra_tags='sin_hoja_vida'`
   y redirige al destino (la plantilla de ofertas del aspirante abre un modal que
   lleva al perfil).
5. `get_object_or_404(OfertaEmpleo, pk=pk, activa=True, fecha_cierre__gte=now)`.
6. `get_or_create(usuario=request.user, oferta=oferta)`.
7. Mensaje de éxito (`'Te postulaste a «…». ¡Mucha suerte!'`) o informativo
   (`'Ya te habías postulado a esta oferta.'`).
8. Redirige al destino.

No comprueba `empresa.activa` (solo la landing lo hace).

### 9.8 `oferta_empleo.views.AdminOfertasView(SoloAdminMixin, TemplateView)`

`template_name = 'oferta_empleo/admin/ofertas.html'`. Lista **todas** las ofertas
(activas, vencidas e inactivas) con `select_related('empresa')`,
`prefetch_related('empresa__representantes__usuario')` y
`annotate(n_post=Count('postulaciones'))`, orden `-fecha_creacion`.

Filtros GET: `q` (nombre, empresa, ciudad), `estado`
(`activas` = activa y no vencida; `vencidas` = activa y vencida; `inactivas` =
`activa=False`), `jornada`, `contrato` y `empresa` (id numérico). Paginación de
**10**. Contexto: `pagina`, `total`, `f`, `hay_filtros`, `qs`, `ahora`,
`jornadas`, `contratos`, `empresas`.

### 9.9 `AdminOfertaEliminarView(SoloAdminMixin, View)`

Solo `POST`. `get_object_or_404(OfertaEmpleo, pk=pk)`, guarda el nombre, borra
(CASCADE elimina sus postulaciones), muestra mensaje de éxito y redirige a
`next` si es seguro o a `admin_ofertas`.

### 9.10 `EmpresasAdminView(SoloAdminMixin, TemplateView)`

`template_name = 'usuarios/admin/empresas.html'`. Lista empresas con
`annotate(n_ofertas=Count('ofertas', distinct=True), n_postulaciones=Count('ofertas__postulaciones', distinct=True))`
y `prefetch_related('representantes__usuario')`, orden `-id`. Busca `q` en
`nombre_comercial`, `razon_social`, `ciudad`, `email` y, si `q` es numérico, en
`nit`. Paginación de **10**. Contexto: `pagina`, `total`, `q`, `qs`.

### 9.11 `EmpresaDetalleView(SoloAdminMixin, DetailView)`

`model = Empresa`, `template_name = 'usuarios/admin/empresa_detalle.html'`,
`context_object_name = 'empresa'`. Agrega `representantes`
(`select_related('usuario')`), `ofertas` (anotadas con `n_post`, orden
`-fecha_creacion`), `n_ofertas` y `n_postulaciones`.

### 9.12 `EmpresaEliminarView(SoloAdminMixin, View)`

Solo `POST`. Borra la empresa (CASCADE elimina sus ofertas y postulaciones), pero
**no** borra las cuentas de sus representantes. Mensaje de éxito y redirección a
`admin_empresas`.

### 9.13 `UsuariosAdminView(SoloAdminMixin, TemplateView)`

`template_name = 'usuarios/admin/usuarios.html'`, 10 por página. Usa el helper
`filtrar_usuarios(get)`:

- `q`: nombres, apellidos, email o `numero_documento` (`icontains`).
- `estado`: `activos` / `inactivos`.
- `rol`: validado contra `Rol.Tipo.values`.
- `empresa`: id numérico; filtra por usuarios que son representantes de esa
  empresa.

Convierte la página a lista y agrega a cada usuario el atributo
`nombres_empresas` (helper `empresas_de`). Contexto: `pagina`, `total`, `f`, `qs`,
`hay_filtros`, `roles` (choices) y `empresas` (solo las que tienen al menos un
representante, anotadas con `n_rep`).

### 9.14 `UsuarioEstadoView(SoloAdminMixin, View)`

Solo `POST`. Alterna `is_active`. Antes llama a `motivo_bloqueo(request, usuario)`:

- no puedes cambiar tu propia cuenta;
- si el usuario es administrador activo y es el único que queda, no se puede
  inactivar.

Muestra mensaje de éxito/error y vuelve con `volver(request)` (usa `next` seguro o
`admin_usuarios`).

### 9.15 `UsuarioRolView(SoloAdminMixin, View)`

Solo `POST`. Lee `rol` del POST; debe estar en `Rol.Tipo.values`. Si es el mismo,
mensaje informativo. Si no, aplica `motivo_bloqueo` y asigna el nuevo `Rol`.
Vuelve con `volver(request)`.

### 9.16 `UsuariosPdfView(SoloAdminMixin, View)`

GET. Reutiliza `filtrar_usuarios(request.GET)`, arma filas con
`sigla_documento(u)` y `empresas_de`, y genera un PDF horizontal A4 con
`reportlab` (`construir_pdf`). Responde `application/pdf` con
`Content-Disposition: inline; filename="reporte_usuarios_<fecha>.pdf"`.

### 9.17 `AspiranteIndexView(SoloAspiranteMixin, TemplateView)`

`template_name = 'usuarios/aspirante/index.html'`. Contexto:

- `total_postulaciones`, `en_proceso` (enviada, en_revision, preseleccionada,
  entrevista), `contratado`;
- `ofertas_disponibles` (activas, de empresa activa, no vencidas);
- `por_estado` (lista `{nombre, total, pct}`);
- `mis_postulaciones` (últimas 5, con `select_related('oferta__empresa')`);
- `ofertas` (5 activas a las que no se ha postulado);
- `tiene_hoja_vida`;
- `solicitud_pendiente` (primera `SolicitudVinculo` en estado `pendiente` del
  usuario, o `None`).

### 9.18 `AspiranteOfertasView(SoloAspiranteMixin, TemplateView)`

`template_name = 'aspirante/ofertas.html'` (se resuelve desde
`oferta_empleo/templates/aspirante/ofertas.html`). Lista ofertas activas, de
empresa activa y no vencidas, con `select_related('empresa')`.

Filtros GET: `q` (nombre, descripción, empresa, ciudad), `jornada`, `contrato`,
`salario` (`bajo`/`medio`/`alto`) y `orden` (`recientes`, `salario`, `cierre`).
Paginación de **6**. Contexto: `pagina`, `total`, `f`, `jornadas`, `contratos`,
`qs`, `ya_postuladas` (set), `hay_filtros` (solo q/jornada/contrato/salario) y
`tiene_hoja_vida`.

### 9.19 `AspirantePerfilView(SoloAspiranteMixin, UpdateView)`

`form_class = PerfilForm`, `template_name = 'usuarios/aspirante/perfil.html'`,
`success_url = reverse_lazy('aspirante_perfil')`. `get_object()` devuelve
`Usuario.objects.get(pk=request.user.pk)`. Agrega `hoja_vida` al contexto.
`form_valid()` muestra `'Cambios guardados correctamente.'`.

### 9.20 `AspiranteEliminarCuentaView(SoloAspiranteMixin, View)`

Solo `POST`. Borra el archivo de la hoja de vida (si existe), hace `logout()` y
elimina el usuario (CASCADE borra `HojaVida` y `Postulacion`). Redirige a `inicio`.

### 9.21 Vistas de hoja de vida

- `HojaVidaSubirView` (POST): valida `HojaVidaForm`; si falla, copia los errores a
  `messages` y vuelve a `aspirante_perfil`. Si pasa, borra el archivo anterior,
  crea/actualiza la `HojaVida` con `nombre_archivo` (máximo 150) y
  `fecha_subida=timezone.now()`, y muestra éxito.
- `HojaVidaVerView` (GET): `get_object_or_404(HojaVida, usuario=request.user)` y
  devuelve `FileResponse(..., content_type='application/pdf',
  filename=nombre_archivo)`. Si el archivo no está en disco → `Http404`.
- `HojaVidaEliminarView` (POST): borra archivo y registro, muestra éxito.

### 9.22 `AspiranteVincularEmpresaView(SoloAspiranteMixin, FormView)`

Permite que un aspirante **ya registrado** pida vincularse a una empresa existente
sin volver a registrarse.

- `form_class = SolicitudVinculoForm`; `get_form_kwargs()` pasa `usuario`.
- Contexto extra: `solicitud_pendiente` (para avisar que ya hay una en curso) y
  `solicitudes_previas` (últimas 5 respondidas, para mostrar el historial).
- `form_valid`: crea la solicitud y redirige a `aspirante_index` con
  `messages.info`.

### 9.23 `EmpresaIndexView(SoloRepresentanteMixin, TemplateView)`

`template_name = 'usuarios/empresa/index.html'`. Resuelve las empresas del usuario
con `representantes__activo=True` (sin filtrar por empresa activa) y calcula:

- `empresa` = `empresas.first()` (la primera por orden de PK);
- `ofertas_activas`, `total_postulaciones`, `por_revisar`, `contratados`;
- `por_estado` (`{nombre, total, pct}`);
- `postulaciones_recientes` (5) y `mis_ofertas` (5 con `n_post`).

La plantilla además usa el `solicitudes_pendientes` del context processor.

### 9.24 `EmpresaGestionView(SoloRepresentanteMixin, View)`

`template_name = 'usuarios/empresa/gestion.html'`. Es **GET y POST**:

- GET: muestra los datos de la empresa (`EmpresaForm(instance=...)`) y, solo si el
  usuario es el **representante principal**, la bandeja de solicitudes pendientes.
- POST: guarda los cambios de la empresa (cualquier representante activo puede
  editar los datos); redirige a `empresa_gestion` con `messages.success`.
- Si el usuario no tiene `vinculo_activo()`, muestra un aviso y no pinta formulario.
- Contexto: `empresa`, `vinculo`, `form`, `solicitudes`, `puede_responder`,
  `total_pendientes`.

### 9.25 `SolicitudResponderView(SoloRepresentanteMixin, View)`

Solo `POST`, con `accion` = `aprobar` | `rechazar`.

1. Si no hay `vinculo_activo()` → error y `empresa_index`.
2. Si el usuario no es el representante principal → error y `empresa_gestion`.
3. `get_object_or_404(SolicitudVinculo, pk=pk, empresa=empresa,
   estado='pendiente')`.
4. **Aprobar** (en `transaction.atomic`): `update_or_create` del
   `RepresentanteEmpresa` con `cargo` de la solicitud y `activo=True`; cambia el rol
   del solicitante a `Representante de empresa`; marca la solicitud `aprobada`, con
   `fecha_respuesta` y `respondido_por`. Si la cuenta del solicitante está inactiva,
   rechaza la operación con un mensaje.
5. **Rechazar:** marca `rechazada` con `fecha_respuesta` y `respondido_por`; el
   usuario **sigue siendo Aspirante** y puede volver a solicitar el vínculo.
6. Redirige a `empresa_gestion`.

### 9.26 Reglas compartidas (`oferta_empleo/reglas.py`)

Se crearon para no importar `usuarios.views` desde un context processor (import
circular):

| Función | Qué hace |
|---|---|
| `vinculo_activo(usuario)` | `RepresentanteEmpresa` activo más antiguo del usuario, con empresa activa (`select_related('empresa')`). |
| `primer_representante(empresa)` | `RepresentanteEmpresa` activo más antiguo cuya **cuenta** también está activa. Es el "representante principal". |
| `es_representante_principal(usuario, empresa)` | Compara `primer_representante().usuario_id` con el usuario. |
| `solicitudes_pendientes_de(usuario)` | Solicitudes pendientes de su empresa solo si es el principal; si no, `none()`. |

**Fallback:** si el primer representante se inactiva (cuenta o vínculo), el
siguiente más antiguo activo pasa a ser el principal y ve las solicitudes.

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
- **Vínculo por NIT:** `nit` (`required=False`) y `cargo`.
- **Empresa nueva (obligatorios solo si el NIT no existe):** `nombre_comercial`,
  `razon_social`, `departamento`, `ciudad`, `email_empresa`, `telefono_empresa`,
  `direccion_empresa`.

Atributos de instancia que usa la plantilla:

| Atributo | Significado |
|---|---|
| `mostrar_empresa_nueva` | `True` si el NIT enviado no existe (para abrir el panel en el render servidor). |
| `empresa_encontrada` | `Empresa` existente encontrada en la validación, o `None`. |
| `solicitud_pendiente` | `SolicitudVinculo` creada al guardar, o `None`. |

Métodos auxiliares: `campos_personales()` y `campos_empresa_nueva()` (devuelven los
`BoundField` en el orden que pintan las plantillas).

Validaciones:

- `clean_email`: pasa a minúsculas y rechaza duplicados case-insensitive →
  `Ya existe una cuenta con este correo.`
- `clean_numero_documento`: rechaza duplicados →
  `Este documento ya está registrado.`
- `clean()`:
  - contraseñas deben coincidir → `Las contraseñas no coinciden.` (error en
    `confirmar_password`);
  - `validate_password` de Django (mínimo 8, no numérica, no común, no similar);
  - si es empresa, delega en `_validar_empresa()`.
- `_validar_empresa(d)`:
  - `nit` vacío → `Ingresa el NIT de la empresa.`;
  - `cargo` vacío → `Indica tu cargo en la empresa.`;
  - si el NIT existe: guarda `empresa_encontrada`; si `activa=False` →
    `Esta empresa está inactiva. Contacta a un administrador.`;
  - si no existe: `mostrar_empresa_nueva = True` y exige los campos de empresa
    nueva con el mensaje `Este campo es obligatorio para registrar la empresa.`
- `save()` (`@transaction.atomic`):
  - busca `Empresa` por NIT;
  - si **existe** → crea el `Usuario` con rol **Aspirante** y una
    `SolicitudVinculo` pendiente; no toca la empresa;
  - si **no existe** → crea `Usuario` con rol `Representante de empresa`,
    `Empresa` (`get_or_create` por NIT) y `RepresentanteEmpresa(activo=True)`;
  - caso borde: si otro registro creó la empresa mientras se validaba, degrada al
    usuario a `Aspirante` y crea la solicitud.
- `DEPARTAMENTOS`: lista fija de 33 valores (32 departamentos + `Bogotá D.C.`).
- `completos = {'direccion', 'razon_social', 'direccion_empresa'}`: solo controla
  qué campos ocupan toda la fila en la plantilla.

### 10.2 `EmpresaForm` (`ModelForm` de `Empresa`)

- Campos: `nombre_comercial`, `razon_social`, `departamento`, `ciudad`, `telefono`,
  `email`, `direccion` (el **NIT no se edita**).
- `departamento` se redefine como `ChoiceField` con `DEPARTAMENTOS`.
- `clean_telefono`: exige `3\d{9}` → `Debe tener 10 dígitos y comenzar por 3.`
- `completos = {'razon_social', 'direccion'}` para la plantilla de gestión.

### 10.3 `SolicitudVinculoForm` (`forms.Form`)

Formulario del aspirante ya registrado que pide el vínculo.

- Campos: `nit` (validador `NUMEROS`) y `cargo`.
- `clean_nit`: busca la empresa; si no existe → `No existe una empresa con este
  NIT.`; si está inactiva → `Esta empresa está inactiva. Contacta a un
  administrador.`
- `clean()`: rechaza si ya hay una solicitud **pendiente** (`Ya tienes una
  solicitud pendiente para esta empresa.`) o si ya es representante activo
  (`Ya eres representante de esta empresa.`).
- `save()`: crea la `SolicitudVinculo`.

### 10.4 `PerfilForm` (`ModelForm` de `Usuario`)

- Campos: `primer_nombre`, `segundo_nombre`, `primer_apellido`,
  `segundo_apellido`, `email`, `telefono`, `direccion`.
- Agrega `LETRAS` a los cuatro campos de nombre.
- Placeholder `—` para segundo nombre/apellido.
- `clean_telefono`: exige `3\d{9}` → `Debe tener 10 dígitos y comenzar por 3.`
- No permite editar rol, documento, estado ni contraseña.

### 10.5 `HojaVidaForm` (`forms.Form`)

- Campo `archivo` (`FileField`).
- `clean_archivo`:
  - extensión `.pdf` (case-insensitive) → `El archivo debe ser un PDF.`;
  - tamaño máximo 5 MB → `El archivo supera los 5 MB.`;
  - lee los primeros 5 bytes y exige `%PDF-` → `El archivo no parece un PDF válido.`;
  - vuelve a `seek(0)` antes de devolver el archivo.

---

## 11. Plantillas: contrato de contexto y comportamiento

### 11.1 `usuarios/index.html` (landing)

Secciones: nav, hero, buscador (`#buscar`), listado (`#ofertas`), bloques de roles y
CTA (solo anónimos), footer, modal de login y `<script>`.

Detalles importantes:

- **Nav:** un administrador autenticado ve "Mi panel"; todos los autenticados ven
  "Cerrar sesión". Un aspirante autenticado **no** tiene enlace directo a
  `/aspirante/` desde la landing (solo llega por el login o la URL); es un pendiente
  de UX.
- El formulario de búsqueda tiene `id="buscar"`; los checkbox/radio/select de
  filtros y el orden están **fuera** del `<form>` pero lo referencian con el
  atributo `form="buscar"`.
- La jornada es un `<select>` normal dentro de `.field.dd` (ya no hay listbox
  personalizado).
- Los chips de "búsquedas populares" son enlaces con `?q=...#ofertas`.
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

### 11.2 `usuarios/inicio_sesion.html`

- `input name="username"` (el email) y `name="password"`.
- `next` oculto.
- Error genérico: "Correo o contraseña incorrectos."
- Botón para mostrar/ocultar contraseña (JS).
- "¿Olvidaste tu contraseña?" apunta a `#` (no implementado).

### 11.3 `usuarios/registro.html`

- Dos botones `.selector-rol` con `data-rol` (`Aspirante`,
  `Representante de empresa`) que actualizan el `HiddenInput` `id_rol`.
- `#seccion-empresa` se muestra/oculta según el rol.
- **Bloque "Datos de la empresa" en dos pasos:**
  - siempre visibles: `nit` + `cargo`, con `#nit-estado` (`aria-live`) y ayuda;
  - `#panel-empresa-nueva` (oculto) aparece cuando el NIT no existe y contiene el
    botón "Registrar empresa nueva";
  - ese botón despliega `#campos-empresa-nueva` (los campos de la empresa) y se
    oculta a sí mismo;
  - el JS llama a `{% url 'comprobar_nit' %}?nit=` con *debounce* de 400 ms y en
    `blur`; si la empresa existe, pinta `✓ Empresa encontrada: <nombre>` y cambia
    el texto del botón de envío a "Enviar solicitud de vinculación";
  - si el servidor devuelve errores con NIT nuevo, `data-mostrar-nueva="1"` hace
    que el panel se abra al cargar;
  - los campos de empresa nueva llevan `required` solo cuando están visibles.
- Itera `form.campos_personales` y `form.campos_empresa_nueva`.
- Textos laterales por rol en el objeto JS `TEXTOS`.
- Al enviar, el servidor revalida el rol y el NIT (el hidden y el fetch son solo
  ayuda visual).

### 11.4 `usuarios/admin/base_admin.html`

- Bloques: `titulo`, `css`, `banda_titulo`, `banda_texto`, `contenido`, `js`.
- Navbar con enlaces reales: Inicio, Ofertas de empleo, Gestionar usuarios,
  Gestionar empresas, Mi perfil. Marca el activo con
  `request.resolver_match.url_name` (la ficha de empresa también activa "Gestionar
  empresas").
- Muestra la fecha con `{% now "l j \d\e F \d\e Y" %}`; con `en-us` sale mezclado
  (día/mes en inglés, "de" en español).

### 11.5 `usuarios/admin/index.html`

- 4 KPIs: usuarios, empresas, ofertas activas, postulaciones.
- Paneles: ofertas recientes, usuarios recientes, empresas (con `n_ofertas`),
  barras de usuarios por rol (`style="width: {{ r.pct }}%"`).
- "Ver todas" y "Gestionar empresas" siguen siendo `href="#"` aunque las páginas ya
  existen.

### 11.6 `usuarios/admin/perfil.html`

- Formulario con `{% csrf_token %}`; itera `form` e imprime errores por campo.
- Estado inicial en modo lectura: JS pone `readOnly` a los inputs.
- "Editar perfil" activa `.editando`; "Cancelar" recarga la página.
- "Eliminar cuenta" abre `<dialog id="modal-eliminar">` que hace POST a
  `admin_eliminar_cuenta`.
- `modoEdicion({{ form.errors|yesno:"true,false" }})`: si hubo errores, arranca en
  edición.

### 11.7 `usuarios/admin/empresas.html`

- Barra `.herramientas` con contador y buscador (`q` por nombre/NIT/ciudad).
- Tabla: empresa (nombre + razón social), NIT, ubicación, representantes, número de
  ofertas y acciones ("Ver datos", "Eliminar").
- "Eliminar" abre un modal que advierte cuántas ofertas y postulaciones se
  borrarán; **no** elimina las cuentas de los representantes.
- Paginación de 10.

### 11.8 `usuarios/admin/empresa_detalle.html`

- Ficha con datos de la empresa y estado.
- Panel de representantes (nombre, cargo, correo).
- Panel de actividad (ofertas publicadas, postulaciones recibidas).
- Tabla de ofertas publicadas con jornada, contrato, fecha, postulaciones y estado.
- Botón "Eliminar empresa" con modal que hace POST a `admin_empresa_eliminar`.

### 11.9 `usuarios/admin/usuarios.html`

- Filtros: `q` (nombre, correo, documento), estado (activos/inactivos), rol y
  empresa; los selects se autoenvían.
- Botón "Generar reporte PDF" que conserva los filtros (`?{{ qs }}`) y abre en otra
  pestaña.
- Tabla: usuario (avatar + nombre + correo), documento, rol (`.rol-tag`), empresa(s),
  estado y acciones.
- "Cambiar rol" abre un modal con un `<select>` de roles y POST a
  `admin_usuario_rol`.
- "Activar/Inactivar" abre un modal de confirmación y POST a
  `admin_usuario_estado`.
- La propia cuenta muestra "Tu cuenta" y no permite cambiarse.
- Paginación de 10.

### 11.10 `oferta_empleo/templates/oferta_empleo/admin/ofertas.html`

- Filtros: búsqueda, estado (activas/vencidas/inactivas), jornada, contrato y
  empresa; autoenvío al cambiar.
- Vista de tarjetas (`#vista-tarjetas`) y vista maestro-detalle (`#vista-maestro`):
  lista a la izquierda y detalle a la derecha.
- Cada oferta muestra estado (Activa/Vencida/Inactiva), salario, jornada, contrato
  y número de postulaciones.
- El detalle incluye un botón "Ver empresa" que abre un modal con los datos de la
  empresa y sus representantes, y "Eliminar oferta" con confirmación.
- El formulario de eliminación incluye `next` con la ruta actual.

### 11.11 `usuarios/aspirante/base_aspirante.html`

- Bloques: `titulo`, `css`, `banda_titulo`, `banda_texto`, `contenido`, `js`.
- Carga `index_style.css`, `admin.css` y `aspirante.css`.
- Navbar: Inicio, Ofertas de empleo, Postulaciones (`#`, pendiente), Mi perfil.
- Insignia "Aspirante" y botón de cerrar sesión (POST).

### 11.12 `usuarios/aspirante/index.html`

- 4 KPIs: mis postulaciones, en proceso, contratado, ofertas disponibles.
- Aviso si no tiene hoja de vida (enlace al perfil).
- Aviso de **solicitud de vinculación pendiente** (con el nombre de la empresa) o,
  si no tiene, un aviso con enlace a `aspirante_vincular_empresa`.
- Panel "Mis postulaciones" (últimas 5, con estado y fecha); "Ver todas" es `#`.
- Panel "Ofertas recientes" (5 ofertas no postuladas) con formulario de postulación.
- Panel de barras "Estado de tus postulaciones".
- Panel "Mi perfil" con nombre, correo, teléfono y enlace al perfil.

### 11.13 `usuarios/aspirante/perfil.html`

- Tarjeta de perfil con avatar, rol, estado, estado de la hoja de vida y documento.
- Modo lectura/edición por JS (`#btn-editar`, `#btn-cancelar`).
- Formulario de datos personales (`PerfilForm`).
- Panel de hoja de vida:
  - si existe: nombre, fecha, "Ver archivo" (abre `aspirante_hoja_vida_ver`) y
    "Eliminar" (modal → `aspirante_hoja_vida_eliminar`);
  - si no existe: aviso;
  - formulario de subida (`enctype="multipart/form-data"` → `aspirante_hoja_vida_subir`)
    con validación JS de extensión y tamaño (5 MB) antes de habilitar el botón.
- Modal de eliminación de cuenta → `aspirante_eliminar_cuenta`.

### 11.14 `oferta_empleo/templates/aspirante/ofertas.html`

- Filtros: búsqueda, jornada, contrato, salario y orden; autoenvío al cambiar.
- Tarjetas (`#vista-tarjetas`) y maestro-detalle (`#vista-maestro`).
- Marca "Postulado" si la oferta está en `ya_postuladas`.
- En el detalle, si no se ha postulado, formulario POST a `postular` con `next`
  (incluye `#of-<pk>`); si no tiene hoja de vida, el formulario lleva
  `data-sin-hv` y el JS abre el modal `#modal-hv` que invita a subirla.
- Paginación de 6.
- Al recargar con `#of-<pk>` abre esa oferta seleccionada.

### 11.15 `usuarios/empresa/base_empresa.html`

- Bloques: `titulo`, `css`, `banda_titulo`, `banda_texto`, `contenido`, `js`.
- Carga `index_style.css`, `admin.css` y `empresa.css`.
- Navbar: Inicio, Ofertas de empleo (`#`), Postulaciones (`#`),
  **Gestión de la empresa** (real, con `badge` si `solicitudes_pendientes`), Mi
  perfil (`#`).
- Insignia "Empresa" y botón de cerrar sesión (POST).

### 11.16 `usuarios/empresa/index.html`

- KPIs: ofertas activas, postulaciones, por revisar, contratados.
- Aviso si no hay empresa vinculada.
- Aviso con enlace a `empresa_gestion` si el usuario es el principal y hay
  solicitudes pendientes.
- Paneles de postulaciones recientes, mis ofertas y distribución por estado.
- "Gestionar empresa" enlaza a `empresa_gestion`.

### 11.17 `usuarios/empresa/gestion.html`

- Formulario `EmpresaForm` para editar los datos de la empresa (NIT en solo
  lectura) con botón "Guardar cambios".
- Barra lateral de **solicitudes pendientes** (solo representante principal):
  avatar, nombre, cargo, fecha, "Ver datos", "Aprobar" y "Rechazar".
- Un `<dialog>` por solicitud con documento, correo, teléfono, dirección, fecha y
  cargo solicitado (**sin hoja de vida**).
- Si no es el principal, muestra un aviso y oculta la bandeja, pero mantiene el
  formulario de datos.

---

## 12. Estilos

Sin framework. Nueve hojas, todas bajo `usuarios/static/usuarios/`:

| Archivo | Rol |
|---|---|
| `index_style.css` | Base compartida: variables de color, tipografía, `.wrap`, `.btn`, nav, footer, tarjetas, mensajes. |
| `index_dinamico.css` | Landing: buscador, chips, filtros, grid de ofertas, paginación, modal. |
| `inicio_sesion.css` | Layout de autenticación (`.pagina-auth`, `.auth-card`, `.auth-lado`). |
| `registro.css` | Selector de rol, secciones del formulario, grid de campos, estados del NIT (`.nit-estado`, `.empresa-nueva`, `.ayuda`) y errores. |
| `admin.css` | Panel: `.banda`, `.kpis`, `.panel`, `.fila`, `.estado`, `.barra`, `.insignia`. |
| `perfil.css` | Tarjeta de perfil, chips, modo lectura/edición (`.editando`), modal. |
| `gestion.css` | Tablas (`.tabla`, `.tabla-panel`, `.tabla-wrap`), filtros, maestro-detalle, modales de empresa/oferta, reporte PDF. |
| `aspirante.css` | KPIs, paneles, filas, barras, hoja de vida (`.hv`, `.hv-form`, `.subir`) y tarjeta de vínculo (`.vinculo-card`). |
| `empresa.css` | Panel de empresa: `.badge`, `.gestion-empresa`, `.solicitud`, `.lista-solicitudes`, `.contador`, formulario de empresa y datos del modal. |

Convenciones: clases en español, iconos SVG inline, sin imágenes de fondo
externas, uso intensivo de variables CSS. El código completo está en el Anexo A.

---

## 13. Estado funcional real

### Funciona (verificado con `manage.py check` y peticiones de prueba)

- Landing pública con búsqueda, filtros combinables, orden y paginación.
- Registro de aspirante (crea usuario, inicia sesión, redirige a `/aspirante/`).
- Registro de empresa en dos pasos:
  - NIT nuevo → crea usuario + empresa + representante (transaccional) y cae en
    `/empresa/`;
  - NIT existente → crea usuario `Aspirante` + `SolicitudVinculo` pendiente.
- Endpoint público `GET /registro/comprobar-nit/?nit=` (JSON).
- Panel de empresa: inicio con métricas y `/empresa/gestion/` con edición de datos
  y bandeja de solicitudes.
- Aprobación/rechazo de solicitudes por el representante principal, con cambio de
  rol al aprobar y posibilidad de reintentar tras un rechazo.
- Aspirante registrado puede pedir el vínculo desde
  `/aspirante/vincular-empresa/`.
- Login/logout por email; redirección por rol (empresa → `/empresa/`).
- Postulación de aspirante, con bloqueo de duplicados, validación de oferta
  activa/no vencida y **exigencia de hoja de vida**.
- Panel de administrador con métricas reales y listados.
- Gestión de ofertas desde `/panel/ofertas/` (filtros, detalle, eliminar).
- Gestión de empresas desde `/panel/empresas/` (buscar, ficha, eliminar).
- Gestión de usuarios desde `/panel/usuarios/` (filtros, activar/inactivar,
  cambiar rol, reporte PDF).
- Edición del perfil del administrador y borrado de su cuenta (protegido si es el
  último admin).
- Panel del aspirante: inicio, ofertas, perfil y hoja de vida (subir, ver,
  reemplazar, eliminar).
- Django admin con `Empresa`, `RepresentanteEmpresa`, `OfertaEmpleo`,
  `Postulacion` y `SolicitudVinculo`.

### No funciona / no existe

- Publicar/editar/cerrar ofertas desde el panel de empresa (solo lectura por ahora).
- Ver postulantes de una oferta desde el panel de empresa.
- Página "mis postulaciones" del aspirante (solo el resumen del inicio).
- Cambio de estado de una postulación (nadie pasa de `enviada`).
- Recuperación de contraseña (`href="#"`).
- Páginas legales, FAQ y algunos "Ver todas"/"Gestionar empresas" (`href="#"`).
- Enlace al panel del aspirante desde la landing.
- Tests automatizados.
- Notificación por correo de las solicitudes (solo hay badge/bandeja in-app).
- Uso de `Rol.estado_rol` (`RepresentanteEmpresa.activo` ya se usa).
- Registro/gestión de `Usuario`, `Rol` y `HojaVida` desde `/admin/`.
- Servido directo de `/media/` (la CV se sirve por vista).

---

## 14. Deuda técnica, rarezas y trampas

1. **Duplicados en `ObrasAIR/urls.py`**: dos listas `urlpatterns`; gana la última.
2. **`usuarios/forms.py`** repite imports al inicio (inocuo, pero conviene limpiar).
3. **`usuarios/admin.py` vacío**: el usuario personalizado no se administra desde
   `/admin/`.
4. **`db.sqlite3` versionado y sin uso**.
5. **`database_obrasair.sql` desactualizado**: usa `nit_empresa` como FK,
   `estado_oferta`, `hoja_vida` por `numero_documento`, enums con etiquetas
   largas, etc. No coincide con las migraciones.
6. **`__pycache__` versionado** (incluso con conflictos `UU` en `.pyc`) y **sin
   `.gitignore` en la raíz** (solo dentro de `venv/`).
7. **Secretos hardcodeados**: `SECRET_KEY`, contraseña de BD, `DEBUG=True`,
   `ALLOWED_HOSTS=[]`.
8. **`LANGUAGE_CODE='en-us'`** con UI en español: separadores de miles con coma,
   fechas y `{% now %}` en inglés.
9. **Borrado lógico inconsistente**: `Empresa.activa`, `OfertaEmpleo.activa` y
   `RepresentanteEmpresa.activo` se usan; `Rol.estado_rol` no.
10. **`PostularView` no valida `empresa.activa`** (solo `activa` y `fecha_cierre`).
11. **Borrar un administrador deja empresas/ofertas huérfanas**.
12. **Borrar una empresa no borra a sus representantes**: quedan cuentas sin
    empresa.
13. **`total_aspirantes`** cuenta aspirantes inactivos también.
14. **`tiempo_horas`** no se valida contra `jornada`.
15. **Sin validación de `fecha_cierre` futura** (no hay formulario de oferta aún).
16. **`AdminIndexView.ofertas_activas`** no descuenta las vencidas.
17. **`/media/` no está enrutado**: si se usa `archivo.url`, da 404 en desarrollo.
18. **`reportlab`** debe estar instalado; si no, el PDF falla.
19. **Python 3.14 vs Django 5.0**: soporte oficial hasta 3.12.
20. **Repositorio a medio commitear**: ver §19.
21. **`tests.py` vacíos** en las tres apps.
22. **Sin `requirements` de sistema** (MySQL/MariaDB debe instalarse aparte).
23. **`AspiranteOfertasView` vive en `usuarios` pero su plantilla en
    `oferta_empleo`**: funciona por `APP_DIRS`, pero es una ubicación mixta.
24. **La navbar del aspirante tiene "Postulaciones" como `#`**.
25. **No hay índice único parcial para `SolicitudVinculo`** (MySQL no lo soporta):
    la regla "una pendiente por usuario/empresa" se valida en los formularios; una
    inserción concurrente por fuera de ellos podría duplicarla.
26. **El context processor consulta la BD en cada render** para usuarios con rol
    empresa (2–3 queries por página). Aceptable hoy; cachear si crece.
27. **`primer_representante` depende del orden de `id`** (antigüedad de creación). Si
    se reordena o se borra el vínculo del principal, cambia quién aprueba.
28. **Aprobar una solicitud no valida que el solicitante no haya cambiado de rol**
    por otra vía: el `update_or_create` del representante y el cambio de rol son
    idempotentes, pero conviene revisarlo si se agregan más flujos.

---

## 15. Backlog priorizado con guía de implementación

### P1. Ofertas desde el panel de empresa

El panel ya existe (`/empresa/`, `/empresa/gestion/`) y ya edita datos de la
empresa; falta publicar/gestionar ofertas y ver postulantes.

Pasos sugeridos:

1. Rutas nuevas: `/empresa/ofertas/`, `/empresa/ofertas/nueva/`,
   `/empresa/ofertas/<pk>/editar/`, `/empresa/ofertas/<pk>/postulaciones/`.
2. `OfertaForm(ModelForm)` con `empresa` excluida; en `form_valid` asignar
   `self.object.empresa = vinculo_activo(request.user).empresa`.
3. Listado con `empresa.ofertas.annotate(n=Count('postulaciones'))`.
4. Vista de postulantes por oferta con `select_related('usuario')` y formulario
   para cambiar `estado`.
5. Reutilizar `base_empresa.html` y `empresa.css`; reemplazar los `#` de la navbar.

### P1. "Mis postulaciones" del aspirante

- Ruta `/aspirante/postulaciones/`, mixin de rol `Aspirante`.
- Query: `request.user.postulaciones.select_related('oferta', 'oferta__empresa')`.
- Mostrar estado con badge y permitir "Retirar" (`estado='retirada'`) solo si el
  estado no es final (`contratado`, `rechazada`, `retirada`).
- Enlazar desde la navbar del aspirante (hoy es `#`) y desde el panel de inicio.

### P2. Gestión de estados de postulación

- Definir transiciones permitidas (p. ej. `enviada → en_revision →
  preseleccionada → entrevista → contratado`, con `rechazada`/`retirada` como
  salidas).
- Formulario `ModelForm` limitado a `estado`, validado en `clean_estado`.
- Registrar `fecha_actualizacion` automáticamente (`auto_now` ya lo hace).

### P2. Servido de media y validaciones adicionales

- Agregar en `ObrasAIR/urls.py` (solo `DEBUG`):
  `+ static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)`.
- Limitar intentos de login y validar tamaño/tipo también en el servidor (ya se
  hace en `HojaVidaForm`).

### P3. Calidad y limpieza

- Unificar `urlpatterns` en `ObrasAIR/urls.py`.
- Limpiar imports duplicados de `usuarios/forms.py`.
- Registrar `Usuario`, `Rol` y `HojaVida` en `usuarios/admin.py` con
  `UserAdmin`-like (`list_display`, `search_fields`, `list_filter`).
- Añadir `.gitignore` (`venv/`, `__pycache__/`, `*.pyc`, `db.sqlite3`, `media/`,
  `.env`).
- Mover secretos a variables de entorno.
- `LANGUAGE_CODE='es-CO'`, `TIME_ZONE='America/Bogota'` (revisar formatos).
- Reemplazar los `href="#"` restantes (FAQ, legales, "Ver todas").
- Escribir tests: registro aspirante, registro empresa, login por email,
  postulación duplicada/sin CV, permisos de paneles, filtros, PDF.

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
5. **Registro aspirante:** crear cuenta; debe iniciar sesión y caer en
   `/aspirante/`.
6. **Registro empresa:** elegir "Soy empresa", escribir un NIT que **no exista** y
   usar "Registrar empresa nueva"; verificar en `/admin/` que existen `Empresa` y
   `RepresentanteEmpresa` y que la cuenta cae en `/empresa/`.
7. **Vínculo por NIT:** con un NIT **existente**, registrarse como empresa; la
   cuenta debe quedar `Aspirante`, con aviso en `/aspirante/`, y aparecer en la
   bandeja de `/empresa/gestion/` del representante principal (badge en la navbar).
8. **Aprobar solicitud:** el representante principal aprueba; el solicitante pasa a
   `Representante de empresa`, puede entrar a `/empresa/` y ya no a `/aspirante/`.
9. **Rechazar solicitud:** el solicitante sigue `Aspirante`, ve el estado en
   `/aspirante/vincular-empresa/` y puede volver a solicitarlo.
10. **Segundo representante:** un representante que no es el principal no ve la
    bandeja ni el badge, y un POST suyo de aprobación no cambia nada.
11. **Registro empresa inactiva:** un NIT de empresa con `activa=False` debe mostrar
    error y no crear cuenta.
12. **Editar empresa:** desde `/empresa/gestion/`, cambiar nombre/ciudad/teléfono;
    un teléfono inválido debe marcar el campo.
13. **Duplicados:** intentar registrar el mismo email/documento/NIT → mensajes de
    error.
14. **Contraseña débil:** `12345678` → error del validador.
15. **Login:** con email y contraseña; admin → `/panel/`, aspirante → `/aspirante/`,
    empresa → `/empresa/`.
16. **Postulación sin CV:** como aspirante sin hoja de vida, postularse → modal
    "Primero sube tu hoja de vida".
17. **Subir CV:** desde `/aspirante/perfil/`; probar PDF válido, archivo no PDF y
    archivo > 5 MB.
18. **Ver CV:** "Ver archivo" abre el PDF en otra pestaña.
19. **Postulación:** con CV, postularse; el botón cambia a "Postulado" tras
    recargar.
20. **Doble postulación:** repetir el POST → mensaje "Ya te habías postulado".
21. **Empresa intenta postularse:** mensaje de error, no se crea registro.
22. **Panel admin:** KPIs y listados coinciden con la BD; barras por rol suman.
23. **Ofertas admin:** filtrar por estado/jornada/contrato/empresa; abrir detalle;
    eliminar una oferta.
24. **Empresas admin:** buscar, abrir ficha, eliminar empresa (verificar que no
    borra usuarios).
25. **Usuarios admin:** activar/inactivar, cambiar rol, intentar cambiarse a sí
    mismo (debe bloquear), generar PDF con filtros.
26. **Perfil admin:** editar nombre/teléfono; validar teléfono inválido; guardar.
27. **Borrar cuenta admin:** con un solo admin debe impedirlo; con dos, permitirlo.
28. **Logout:** el botón hace POST y vuelve a `/`.
29. **`/admin/`:** un usuario normal no entra; el superusuario sí.
30. **Oferta vencida:** con `fecha_cierre` pasada no aparece en la landing ni se
    puede postular.
31. **Oferta inactiva o de empresa inactiva:** no aparece.
32. **Responsive:** revisar landing, login, registro, paneles y ofertas en móvil.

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
- Hay **muchos cambios sin commitear**. Archivos nuevos sin seguimiento:
  `ObrasAIR/oferta_empleo/urls.py`, `ObrasAIR/oferta_empleo/reglas.py`,
  `ObrasAIR/oferta_empleo/templates/`,
  `ObrasAIR/oferta_empleo/migrations/0002_solicitudvinculo.py`,
  `ObrasAIR/usuarios/context_processors.py`,
  `ObrasAIR/usuarios/migrations/0002_alter_hojavida_archivo.py`,
  `ObrasAIR/usuarios/static/usuarios/gestion.css`,
  `ObrasAIR/usuarios/static/usuarios/empresa.css`,
  `ObrasAIR/usuarios/templates/usuarios/admin/empresas.html`,
  `ObrasAIR/usuarios/templates/usuarios/admin/empresa_detalle.html`,
  `ObrasAIR/usuarios/templates/usuarios/admin/usuarios.html`,
  `ObrasAIR/usuarios/templates/usuarios/aspirante/perfil.html`,
  `ObrasAIR/usuarios/templates/usuarios/aspirante/vincular_empresa.html` y
  `ObrasAIR/usuarios/templates/usuarios/empresa/`.
- Modificados: `settings.py`, `ObrasAIR/urls.py`, `usuarios/models.py`,
  `usuarios/forms.py`, `usuarios/urls.py`, `usuarios/views.py`,
  `oferta_empleo/models.py`, `oferta_empleo/admin.py`, `oferta_empleo/views.py`,
  `usuarios/static/usuarios/registro.css`,
  `usuarios/static/usuarios/aspirante.css`,
  `usuarios/templates/usuarios/index.html`, `usuarios/templates/usuarios/registro.html`,
  `usuarios/templates/usuarios/admin/base_admin.html`,
  `usuarios/templates/usuarios/aspirante/base_aspirante.html`,
  `usuarios/templates/usuarios/aspirante/index.html`, `requirements.txt`, `AGENTS.md`,
  `README.md` y este documento.
- `__pycache__/*.pyc` aparecen versionados y algunos en conflicto (`UU`).
- No hay `.gitignore` en la raíz.
- Recomendación: hacer un commit de "estado actual" antes de refactorizar, y otro
  aparte para limpieza.

---

## 20. Glosario

| Término | Significado |
|---|---|
| Aspirante | Persona que busca empleo y se postula. |
| Representante de empresa | Usuario vinculado a una empresa; puede gestionar sus datos y (a futuro) sus ofertas. |
| Representante principal | `RepresentanteEmpresa` activo más antiguo (cuenta activa) de la empresa; es quien aprueba o rechaza los vínculos. |
| Solicitud de vinculación | `SolicitudVinculo` que envía un aspirante para ser representante de una empresa existente. |
| Oferta | Vacante publicada por una empresa. |
| Postulación | Vínculo único entre un aspirante y una oferta, con estado. |
| Hoja de vida | PDF del aspirante (obligatorio para postularse). |
| Panel | Dashboard propio: `/panel/` (admin) o `/aspirante/` (aspirante). |
| Soft delete | `activa`/`activo`/`estado_*` en lugar de borrar filas. |

---

# Anexo A — Código fuente completo
> Los bloques siguientes son **copia literal** de los archivos del repositorio en
> la fecha del traspaso. Si el repo cambia, este anexo queda desactualizado.
> No se incluyen binarios (`logo.png`, `db.sqlite3`) ni `__pycache__`.
> En los SVG se omitió el bloque `<metadata>` (firma C2PA en base64).
> Las vallas usan cuatro backticks para no chocar con los bloques Markdown del
> propio README.

### Índice de archivos

- `AGENTS.md`
- `README.md`
- `requirements.txt`
- `ObrasAIR/manage.py`
- `ObrasAIR/reset_db.py`
- `ObrasAIR/database_obrasair.sql`
- `ObrasAIR/ObrasAIR/__init__.py`
- `ObrasAIR/ObrasAIR/settings.py`
- `ObrasAIR/ObrasAIR/urls.py`
- `ObrasAIR/ObrasAIR/asgi.py`
- `ObrasAIR/ObrasAIR/wsgi.py`
- `ObrasAIR/usuarios/__init__.py`
- `ObrasAIR/usuarios/apps.py`
- `ObrasAIR/usuarios/admin.py`
- `ObrasAIR/usuarios/context_processors.py`
- `ObrasAIR/usuarios/models.py`
- `ObrasAIR/usuarios/forms.py`
- `ObrasAIR/usuarios/views.py`
- `ObrasAIR/usuarios/urls.py`
- `ObrasAIR/usuarios/tests.py`
- `ObrasAIR/usuarios/migrations/__init__.py`
- `ObrasAIR/usuarios/migrations/0001_initial.py`
- `ObrasAIR/usuarios/migrations/0002_alter_hojavida_archivo.py`
- `ObrasAIR/usuarios/templates/usuarios/index.html`
- `ObrasAIR/usuarios/templates/usuarios/inicio_sesion.html`
- `ObrasAIR/usuarios/templates/usuarios/registro.html`
- `ObrasAIR/usuarios/templates/usuarios/admin/base_admin.html`
- `ObrasAIR/usuarios/templates/usuarios/admin/index.html`
- `ObrasAIR/usuarios/templates/usuarios/admin/perfil.html`
- `ObrasAIR/usuarios/templates/usuarios/admin/empresas.html`
- `ObrasAIR/usuarios/templates/usuarios/admin/empresa_detalle.html`
- `ObrasAIR/usuarios/templates/usuarios/admin/usuarios.html`
- `ObrasAIR/usuarios/templates/usuarios/aspirante/base_aspirante.html`
- `ObrasAIR/usuarios/templates/usuarios/aspirante/index.html`
- `ObrasAIR/usuarios/templates/usuarios/aspirante/perfil.html`
- `ObrasAIR/usuarios/templates/usuarios/aspirante/vincular_empresa.html`
- `ObrasAIR/usuarios/templates/usuarios/empresa/base_empresa.html`
- `ObrasAIR/usuarios/templates/usuarios/empresa/index.html`
- `ObrasAIR/usuarios/templates/usuarios/empresa/gestion.html`
- `ObrasAIR/usuarios/static/usuarios/index_style.css`
- `ObrasAIR/usuarios/static/usuarios/index_dinamico.css`
- `ObrasAIR/usuarios/static/usuarios/inicio_sesion.css`
- `ObrasAIR/usuarios/static/usuarios/registro.css`
- `ObrasAIR/usuarios/static/usuarios/admin.css`
- `ObrasAIR/usuarios/static/usuarios/perfil.css`
- `ObrasAIR/usuarios/static/usuarios/gestion.css`
- `ObrasAIR/usuarios/static/usuarios/aspirante.css`
- `ObrasAIR/usuarios/static/usuarios/empresa.css`
- `ObrasAIR/usuarios/static/usuarios/img/hero.svg`
- `ObrasAIR/usuarios/static/usuarios/img/login.svg`
- `ObrasAIR/oferta_empleo/__init__.py`
- `ObrasAIR/oferta_empleo/apps.py`
- `ObrasAIR/oferta_empleo/admin.py`
- `ObrasAIR/oferta_empleo/models.py`
- `ObrasAIR/oferta_empleo/reglas.py`
- `ObrasAIR/oferta_empleo/views.py`
- `ObrasAIR/oferta_empleo/urls.py`
- `ObrasAIR/oferta_empleo/tests.py`
- `ObrasAIR/oferta_empleo/migrations/__init__.py`
- `ObrasAIR/oferta_empleo/migrations/0001_initial.py`
- `ObrasAIR/oferta_empleo/migrations/0002_solicitudvinculo.py`
- `ObrasAIR/oferta_empleo/templates/oferta_empleo/admin/ofertas.html`
- `ObrasAIR/oferta_empleo/templates/aspirante/ofertas.html`
- `ObrasAIR/postulaciones/__init__.py`
- `ObrasAIR/postulaciones/apps.py`
- `ObrasAIR/postulaciones/admin.py`
- `ObrasAIR/postulaciones/models.py`
- `ObrasAIR/postulaciones/views.py`
- `ObrasAIR/postulaciones/tests.py`
- `ObrasAIR/postulaciones/migrations/__init__.py`
- `ObrasAIR/postulaciones/migrations/0001_initial.py`
- `ObrasAIR/usuarios/static/usuarios/img/logo.png` (binario, omitido)
- `ObrasAIR/db.sqlite3` (binario, omitido)

### `AGENTS.md`

````text
# Contexto del proyecto ObrasAIR (para agentes de IA)

> Documento de traspaso. Describe qué es el proyecto, cómo se ejecuta, cómo está
> organizado y qué trampas tiene. **No es código**: si algo aquí contradice al
> código, manda el código (y conviene actualizar este archivo).
>
> 📦 **Documento completo y autocontenido:** [`TRASPASO_COMPLETO.md`](TRASPASO_COMPLETO.md).
> Incluye todo el detalle (modelo de datos, rutas, formularios, plantillas,
> backlog y **el código fuente íntegro de los 71 archivos de texto**), pensado
> para que un agente trabaje sin acceso al repositorio. Este `AGENTS.md` es solo
> el resumen que se carga automáticamente en cada sesión.

---

## 1. Qué es ObrasAIR

Bolsa de empleo para el sector de la construcción en Colombia. Las empresas
publican vacantes y los aspirantes (maestros de obra, electricistas, plomeros,
obreros, etc.) se postulan y siguen el estado de su proceso.

Es un proyecto **Django 5.0.2** monolítico, sin API REST, con vistas de servidor
y plantillas HTML + CSS propios (no hay Bootstrap ni framework JS). Toda la
interfaz está en **español (Colombia)**.

### Roles (`usuarios.Rol.Tipo`)

| Rol | Valor exacto en BD | Qué hace hoy |
|---|---|---|
| Administrador | `Administrador` | Panel `/panel/`: métricas, ofertas, usuarios (con PDF), empresas y su perfil |
| Representante de empresa | `Representante de empresa` | Panel `/empresa/` (inicio y gestión) y `/empresa/gestion/`: edita datos y responde solicitudes de vínculo. Aún no publica ofertas |
| Aspirante | `Aspirante` | Panel `/aspirante/`: inicio, ofertas, perfil, hoja de vida y solicitud de vínculo a empresa |

Los valores de rol se comparan con **strings literales** en vistas y plantillas
(`'Administrador'`, `'Aspirante'`, `'Representante de empresa'`). Si se renombran,
hay que buscar todas las comparaciones.

---

## 2. Cómo se ejecuta

```
ObrasAIR-Django/                        <- raíz del repo
├── AGENTS.md                           <- este documento
├── TRASPASO_COMPLETO.md                <- documento completo (autocontenido)
├── README.md                           <- presentación e instalación manual
├── requirements.txt                    <- dependencias (Django, PyMySQL, reportlab, ...)
├── venv/                               <- entorno virtual Python 3.14.6 (no se versiona)
└── ObrasAIR/                           <- proyecto Django (aquí se ejecutan los comandos)
    ├── manage.py
    ├── reset_db.py                     <- DESTRUCTIVO: dropea y recrea la BD obras_air
    ├── database_obrasair.sql           <- diseño SQL antiguo, NO coincide con los modelos
    ├── db.sqlite3                      <- resto histórico de SQLite, sin uso
    ├── media/                          <- hojas de vida subidas (se crea sola; no versionar)
    ├── ObrasAIR/                       <- paquete de configuración
    │   ├── __init__.py                 <- parche PyMySQL (no borrar)
    │   ├── settings.py
    │   ├── urls.py                     <- dos listas urlpatterns; gana la última
    │   ├── asgi.py
    │   └── wsgi.py
    ├── usuarios/                       <- APP PRINCIPAL: usuarios, paneles, hoja de vida
    │   ├── admin.py                    <- vacío: Usuario/Rol/HojaVida NO están en /admin/
    │   ├── context_processors.py       <- badge de solicitudes pendientes
    │   ├── forms.py                    <- RegistroForm, EmpresaForm, SolicitudVinculoForm, PerfilForm, HojaVidaForm
    │   ├── models.py                   <- Rol, Usuario (AUTH_USER_MODEL), HojaVida
    │   ├── urls.py                     <- rutas de landing, auth, paneles admin/aspirante/empresa
    │   ├── views.py                    <- casi toda la lógica
    │   ├── migrations/                 <- 0001_initial + 0002_alter_hojavida_archivo
    │   ├── static/usuarios/            <- 9 CSS + img/ (logo.png, hero.svg, login.svg)
    │   └── templates/usuarios/
    │       ├── index.html, inicio_sesion.html, registro.html
    │       ├── admin/                  <- base_admin, index, perfil, empresas,
    │       │                              empresa_detalle, usuarios
    │       ├── aspirante/              <- base_aspirante, index, perfil, vincular_empresa
    │       └── empresa/                <- base_empresa, index, gestion
    ├── oferta_empleo/                  <- modelos + vistas/URLs de admin + plantillas
    │   ├── models.py                   <- Empresa, RepresentanteEmpresa, SolicitudVinculo, OfertaEmpleo
    │   ├── reglas.py                   <- vínculo activo, representante principal, solicitudes
    │   ├── views.py                    <- AdminOfertasView, AdminOfertaEliminarView
    │   ├── urls.py                     <- /panel/ofertas/
    │   ├── migrations/                 <- 0001_initial + 0002_solicitudvinculo
    │   └── templates/
    │       ├── aspirante/ofertas.html
    │       └── oferta_empleo/admin/ofertas.html
    └── postulaciones/                  <- solo modelos (la acción vive en usuarios.views)
        ├── models.py                   <- Postulacion
        └── migrations/0001_initial.py
```

**Importante:** todos los comandos se ejecutan dentro de `ObrasAIR/`
(la carpeta que contiene `manage.py`), no en la raíz del repo.

```powershell
# Desde la raíz del repo
.\venv\Scripts\Activate.ps1
cd ObrasAIR

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

### Base de datos

- Motor real: **MySQL/MariaDB** vía `PyMySQL` (`settings.py` → `django.db.backends.mysql`).
- Base: `obras_air`, usuario `root`, contraseña `admin123`, host `localhost:3306`,
  charset `utf8mb4`.
- `ObrasAIR/ObrasAIR/__init__.py` hace `pymysql.install_as_MySQLdb()` y **falsea
  `pymysql.version_info` a 2.2.1** para pasar la validación de versión de Django.
  No borrar esas líneas.
- `ObrasAIR/db.sqlite3` **no se usa** (resto de cuando el proyecto arrancó con
  SQLite). No cambiar `DATABASES` a sqlite por comodidad.
- `reset_db.py` **borra y recrea** la base `obras_air` (pide contraseña por consola).
  Es destructivo: no ejecutarlo sin confirmación del usuario.
- `database_obrasair.sql` es un **diseño SQL antiguo y desactualizado**: los
  nombres de columnas y las claves foráneas NO coinciden con los modelos. La
  fuente de verdad del esquema son **las migraciones de Django**, no ese `.sql`.

### Dependencias

`requirements.txt` (raíz): Django 5.0.2, PyMySQL 1.2.4, **reportlab 5.1.2**
(reportes PDF), asgiref, sqlparse, tzdata y `cryptography`/`cffi`/`pycparser`
(necesarias para `caching_sha2_password` de MySQL moderno).

Nota: `venv` corre **Python 3.14.6**, pero Django 5.0 solo soporta oficialmente
3.10–3.12. Hoy funciona; si aparecen rarezas, considerar fijar Python 3.12.

---

## 3. Modelo de datos (fuente de verdad: migraciones)

### `usuarios`

- **`Rol`** → tabla `rol`. `id_rol`, `tipo_rol` (único, choices), `estado_rol`.
- **`Usuario`** → tabla `usuario`. Modelo de usuario **personalizado**
  (`AUTH_USER_MODEL = 'usuarios.Usuario'`), basado en `AbstractBaseUser` +
  `PermissionsMixin`.
  - Login por **email** (`USERNAME_FIELD = 'email'`, columna `email_usuario`).
  - `id_usuario` (BigAuto), `tipo_documento` (CC/CE/PA/PPT/PEP),
    `numero_documento` (único), `rol` (FK PROTECT, columna `usuario_id_rol`).
  - Nombres/apellidos, `telefono`, `direccion`, `password` (columna
    `password_usuario`), `is_active` (columna `estado_usuario`), `is_staff`.
  - Manager `UsuarioManager`: `create_user` asigna rol **Aspirante** por defecto;
    `create_superuser` asigna rol **Administrador** y `is_staff=True`.
- **`HojaVida`** → tabla `hoja_vida`. OneToOne con `Usuario`
  (`related_name='hoja_vida'`), `archivo` (`upload_to=ruta_hoja_vida`,
  `max_length=250`, columna `ruta_archivo`), `nombre_archivo`, `fecha_subida`.
  `ruta_hoja_vida` guarda en `hojas_vida/<usuario_id>/<uuid4>.pdf` y usa `uuid`.
  **Ya hay formulario, vistas y plantilla; es obligatoria para postularse.**

### `oferta_empleo`

- **`Empresa`** → `empresa`. `nit` (único), `nombre_comercial`, `razon_social`,
  `departamento`, `ciudad`, `telefono`, `email`, `direccion`, `activa`.
- **`RepresentanteEmpresa`** → `representante_empresa`. FK `usuario`, FK `empresa`
  (`related_name='representantes'`), `cargo`, `activo`. Único `(usuario, empresa)`.
  `activo` ya se usa: solo los vínculos activos cuentan para el panel y para
  elegir al representante principal.
- **`SolicitudVinculo`** → `solicitud_vinculo`. FK `usuario`
  (`related_name='solicitudes_vinculo'`), FK `empresa`
  (`related_name='solicitudes'`), `cargo`, `estado`
  (`pendiente`/`aprobada`/`rechazada`), `fecha_solicitud`, `fecha_respuesta`,
  `respondido_por` (FK `Usuario`, `SET_NULL`). **No** hay índice único de
  pendientes: MySQL no soporta índices parciales y se valida en los formularios.
- **`OfertaEmpleo`** → `oferta_empleo`. FK `empresa` (`related_name='ofertas'`),
  `nombre`, `descripcion`, `requisitos`, `jornada` (`completo`/`medio`/`horas`),
  `tiempo_horas` (opcional), `tipo_contrato`
  (`fijo`/`indefinido`/`servicios`/`obra`/`aprendizaje`), `salario`,
  `direccion`, `fecha_creacion` (auto), `fecha_cierre`, `activa`.

### `postulaciones`

- **`Postulacion`** → `postulacion`. FK `usuario` (`related_name='postulaciones'`),
  FK `oferta` (`related_name='postulaciones'`), `estado`
  (`enviada`/`en_revision`/`preseleccionada`/`entrevista`/`rechazada`/`contratado`/`retirada`,
  por defecto `enviada`), `fecha_postulacion`, `fecha_actualizacion`.
  Único `(usuario, oferta)` → no se puede postular dos veces.

---

## 4. Rutas y vistas

`ObrasAIR/ObrasAIR/urls.py` incluye `admin/`, `usuarios.urls` y
`oferta_empleo.urls`. `postulaciones` no tiene `urls.py` ni vistas propias.

| URL | Nombre | Vista | Acceso |
|---|---|---|---|
| `/` | `inicio` | `IndexView` (función) | Público |
| `/iniciar-sesion/` | `login` | `InicioSesionView` | Público |
| `/cerrar-sesion/` | `logout` | `LogoutView` (POST) | Autenticado |
| `/registro/` | `registro` | `RegistroView` | Público |
| `/registro/comprobar-nit/` | `comprobar_nit` | `ComprobarNitView` (JSON) | Público |
| `/ofertas/<pk>/postular/` | `postular` | `PostularView` (POST) | Aspirante + CV |
| `/panel/` | `admin_index` | `AdminIndexView` | Administrador |
| `/panel/perfil/` | `admin_perfil` | `PerfilAdminView` | Administrador |
| `/panel/perfil/eliminar/` | `admin_eliminar_cuenta` | `EliminarCuentaView` (POST) | Administrador |
| `/panel/ofertas/` | `admin_ofertas` | `oferta_empleo.views.AdminOfertasView` | Administrador |
| `/panel/ofertas/<pk>/eliminar/` | `admin_oferta_eliminar` | `AdminOfertaEliminarView` (POST) | Administrador |
| `/panel/empresas/` | `admin_empresas` | `EmpresasAdminView` | Administrador |
| `/panel/empresas/<pk>/` | `admin_empresa_detalle` | `EmpresaDetalleView` | Administrador |
| `/panel/empresas/<pk>/eliminar/` | `admin_empresa_eliminar` | `EmpresaEliminarView` (POST) | Administrador |
| `/panel/usuarios/` | `admin_usuarios` | `UsuariosAdminView` | Administrador |
| `/panel/usuarios/pdf/` | `admin_usuarios_pdf` | `UsuariosPdfView` | Administrador |
| `/panel/usuarios/<pk>/estado/` | `admin_usuario_estado` | `UsuarioEstadoView` (POST) | Administrador |
| `/panel/usuarios/<pk>/rol/` | `admin_usuario_rol` | `UsuarioRolView` (POST) | Administrador |
| `/aspirante/` | `aspirante_index` | `AspiranteIndexView` | Aspirante |
| `/aspirante/ofertas/` | `aspirante_ofertas` | `AspiranteOfertasView` | Aspirante |
| `/aspirante/vincular-empresa/` | `aspirante_vincular_empresa` | `AspiranteVincularEmpresaView` | Aspirante |
| `/aspirante/perfil/` | `aspirante_perfil` | `AspirantePerfilView` | Aspirante |
| `/aspirante/perfil/eliminar/` | `aspirante_eliminar_cuenta` | `AspiranteEliminarCuentaView` (POST) | Aspirante |
| `/aspirante/hoja-de-vida/` | `aspirante_hoja_vida_ver` | `HojaVidaVerView` | Aspirante |
| `/aspirante/hoja-de-vida/subir/` | `aspirante_hoja_vida_subir` | `HojaVidaSubirView` (POST) | Aspirante |
| `/aspirante/hoja-de-vida/eliminar/` | `aspirante_hoja_vida_eliminar` | `HojaVidaEliminarView` (POST) | Aspirante |
| `/empresa/` | `empresa_index` | `EmpresaIndexView` | Representante de empresa |
| `/empresa/gestion/` | `empresa_gestion` | `EmpresaGestionView` (GET/POST) | Representante de empresa |
| `/empresa/solicitudes/<pk>/responder/` | `empresa_solicitud_responder` | `SolicitudResponderView` (POST) | Representante **principal** |
| `/admin/` | — | Django admin | `is_staff` |

### Comportamiento clave

- **`IndexView`**: lista ofertas con `activa=True`, `empresa__activa=True` y
  `fecha_cierre >= ahora`. Filtros por texto (`q` en nombre/descripción/empresa),
  ciudad, jornada, tipo de contrato (múltiple) y rango salarial
  (`bajo` < 1.5M, `medio` 1.5–3M, `alto` > 3M). Orden: recientes / salario /
  cierre. Paginación de 6. Calcula `ya_postuladas` para el usuario.
- **`InicioSesionView` / `RegistroView`**: redirigen con `destino_por_rol`:
  Administrador → `/panel/`, Aspirante → `/aspirante/`, empresa → `/empresa/`.
  Respetan `next` si es seguro.
- **`RegistroForm`**: un solo formulario para aspirante y empresa; el rol se elige
  con un `HiddenInput` que cambia por JS (`registro.html`). Si el rol es
  `Representante de empresa`:
  - el bloque de empresa pide **NIT + cargo** y consulta
    `/registro/comprobar-nit/` mientras se escribe;
  - si el NIT **no existe**, "Registrar empresa nueva" despliega el formulario de
    empresa y se crean `Usuario` + `Empresa` + `RepresentanteEmpresa` en una
    transacción;
  - si el NIT **existe**, el usuario se crea como `Aspirante` y se crea una
    `SolicitudVinculo` pendiente; la aprobación la hace el representante
    principal.
  Valida documento (5–12 dígitos), celular (10 dígitos empezando en 3), solo
  letras en nombres, email único (case-insensitive) y usa los validadores de
  contraseña de Django. Al registrarse, inicia sesión automáticamente.
- **`ComprobarNitView`**: solo GET público; devuelve `{valido, existe, activa,
  nombre}`. Es ayuda visual: el submit revalida todo.
- **`EmpresaGestionView`**: GET/POST; cualquier representante activo edita los
  datos de la empresa, pero solo el representante principal ve y responde
  solicitudes.
- **`SolicitudResponderView`**: aprobar crea/activa el `RepresentanteEmpresa` y
  cambia el rol del solicitante a `Representante de empresa`; rechazar lo deja
  como `Aspirante` y permite reintentar.
- **`SoloAdminMixin` / `SoloAspiranteMixin` / `SoloRepresentanteMixin`**:
  `UserPassesTestMixin` que exigen `rol.tipo_rol`. Anónimos van al login;
  autenticados sin permiso reciben 403.
- **Representante principal**: el `RepresentanteEmpresa` activo más antiguo (por
  `id`) cuya cuenta también está activa. Si se inactiva, pasa el siguiente. Vive
  en `oferta_empleo/reglas.py` junto con `vinculo_activo()`,
  `es_representante_principal()` y `solicitudes_pendientes_de()`.
- **Badge de solicitudes**: `usuarios/context_processors.py` agrega
  `solicitudes_pendientes` a todas las plantillas; solo cuenta si el usuario es
  representante principal.

### Panel de administración (`/panel/`)

- `usuarios/admin/base_admin.html`: layout con navbar real (Inicio, Ofertas,
  Usuarios, Empresas, Mi perfil).
- `usuarios/admin/index.html`: KPIs (usuarios, empresas, ofertas activas,
  postulaciones), últimas 5 ofertas/usuarios/empresas y distribución por rol.
- `usuarios/admin/perfil.html`: edición de datos personales con modo
  lectura/edición por JS y modal para eliminar la cuenta.
- `usuarios/admin/empresas.html` y `empresa_detalle.html`: listado con búsqueda,
  ficha con representantes, actividad y ofertas; eliminación con confirmación
  (no borra las cuentas de los representantes).
- `usuarios/admin/usuarios.html`: filtros (texto, estado, rol, empresa), tabla,
  activar/inactivar, cambiar rol y **reporte PDF** con los filtros aplicados.
- `oferta_empleo/templates/oferta_empleo/admin/ofertas.html`: filtros por estado
  (activas/vencidas/inactivas), jornada, contrato y empresa; tarjetas o
  maestro-detalle; modal de empresa y eliminación de oferta.

El **Django admin** (`/admin/`) solo tiene registrados `Empresa`,
`RepresentanteEmpresa`, `OfertaEmpleo`, `Postulacion` y `SolicitudVinculo`.
`usuarios/admin.py` está **vacío**, así que `Usuario`, `Rol` y `HojaVida` no se
gestionan desde `/admin/`.

### Panel de empresa (`/empresa/`)

- `usuarios/empresa/base_empresa.html`: layout con navbar (Inicio, Ofertas `#`,
  Postulaciones `#`, **Gestión de la empresa** con badge de pendientes, Mi perfil
  `#`) e insignia "Empresa".
- `usuarios/empresa/index.html`: KPIs de la empresa, postulaciones recientes,
  ofertas y distribución por estado; aviso con enlace a la gestión si hay
  solicitudes.
- `usuarios/empresa/gestion.html`: edición de los datos de la empresa (`EmpresaForm`,
  NIT en solo lectura) y bandeja lateral de solicitudes con "Ver datos",
  "Aprobar" y "Rechazar". El modal muestra datos personales y el cargo solicitado
  (sin hoja de vida). Solo el representante principal ve la bandeja.
- Los enlaces de Ofertas, Postulaciones y Mi perfil siguen en `#`.

### Panel del aspirante (`/aspirante/`)

- `usuarios/aspirante/base_aspirante.html`: layout con navbar (Inicio, Ofertas,
  Postulaciones `#`, Mi perfil) e insignia "Aspirante".
- `usuarios/aspirante/index.html`: KPIs, postulaciones recientes, ofertas
  recientes, distribución por estado, resumen de perfil y aviso de solicitud de
  vínculo pendiente.
- `usuarios/aspirante/vincular_empresa.html`: formulario NIT + cargo para pedir el
  vínculo a una empresa existente, con comprobación AJAX e historial reciente.
- `usuarios/aspirante/perfil.html`: datos personales editables, hoja de vida
  (subir/reemplazar/ver/eliminar) y eliminación de cuenta.
- `oferta_empleo/templates/aspirante/ofertas.html`: filtros, tarjetas y
  maestro-detalle; postulación con modal si falta la hoja de vida.

---

## 5. Plantillas y estáticos

Plantillas en `usuarios/templates/usuarios/` y en
`oferta_empleo/templates/` (no hay carpeta global; `APP_DIRS=True`):

- `usuarios/index.html`: landing + buscador + filtros + listado + modal de login.
- `usuarios/inicio_sesion.html`: login con mostrar/ocultar contraseña.
- `usuarios/registro.html`: registro con selector aspirante/empresa y flujo de
  NIT (vínculo o empresa nueva).
- `usuarios/admin/*`: panel del administrador.
- `usuarios/aspirante/*`: panel del aspirante (incluye `vincular_empresa.html`).
- `usuarios/empresa/*`: panel de empresa (`base_empresa`, `index`, `gestion`).
- `oferta_empleo/admin/ofertas.html` y `oferta_empleo/aspirante/ofertas.html`.

Estáticos en `usuarios/static/usuarios/`: `index_style.css` (base),
`index_dinamico.css`, `inicio_sesion.css`, `registro.css`, `admin.css`,
`perfil.css`, `gestion.css`, `aspirante.css`, `empresa.css` y `img/` (`logo.png`,
`hero.svg`, `login.svg`).

Convenciones visuales: CSS plano con variables, clases en español
(`.campo`, `.btn`, `.panel`, `.fila`), iconos SVG inline, sin dependencias
externas. `STATIC_URL = 'static/'` (sin barra inicial) y no hay
`STATICFILES_DIRS`.

---

## 6. Estado actual: qué funciona y qué falta

**Funciona**

- Landing con búsqueda, filtros, orden y paginación.
- Registro de aspirantes y de empresas, incluido el flujo por NIT (vínculo a
  empresa existente con solicitud pendiente, o empresa nueva).
- Login/logout por email y redirección por rol.
- Postulación de aspirantes (con anti-duplicados y hoja de vida obligatoria).
- Panel de administrador: métricas, ofertas, usuarios (con PDF), empresas,
  edición/borrado de su cuenta.
- Panel de aspirante: inicio, ofertas, perfil, hoja de vida (PDF ≤ 5 MB) y
  solicitud de vínculo a una empresa.
- Panel de empresa: inicio y gestión (editar datos y aprobar/rechazar
  solicitudes de vínculo).
- Django admin para empresas, representantes, ofertas, postulaciones y
  solicitudes.

**Pendiente / incompleto** (no prometer que existe)

- Publicar/editar/cerrar ofertas y ver postulantes desde el panel de empresa.
- Página **"mis postulaciones"** del aspirante (hoy solo el resumen del inicio y
  el enlace `#` de la navbar).
- **Gestión de postulaciones** por parte de la empresa (cambiar `estado`).
- Recuperación de contraseña, páginas legales/FAQ y algunos enlaces `#`
  ("Ver todas" del inicio admin, "Postulaciones" del aspirante, ofertas/perfil de
  la navbar de empresa).
- Enlace al panel del aspirante desde la landing.
- Notificación por correo de solicitudes (solo badge/bandeja in-app).
- Servido directo de `/media/` (la CV se sirve por `HojaVidaVerView`).
- Tests: los tres `tests.py` son stubs vacíos.
- `Rol.estado_rol` no se usa (`RepresentanteEmpresa.activo` sí).

---

## 7. Trampas conocidas (leer antes de editar)

1. **Duplicados en `ObrasAIR/urls.py`.** Hay dos listas `urlpatterns`; gana la
   última. No "arreglar" borrando a ciegas: la primera es código muerto y la
   segunda es la real. Si se limpia, hacerlo en un commit aparte y probar todo.
2. **`usuarios/forms.py` repite imports** al inicio (inocuo). No afecta.
3. **Nombres de columnas personalizados.** Muchos campos usan `db_column`
   (`email_usuario`, `password_usuario`, `estado_usuario`, `usuario_id_rol`,
   `id_usuario`, `ruta_archivo`). Cambiar el nombre del campo sin migración
   rompe la BD. Cualquier cambio de modelo exige `makemigrations` + `migrate`.
4. **`db.sqlite3` es basura histórica.** No lo uses ni lo borres sin avisar.
5. **`database_obrasair.sql` no refleja el esquema real.** No lo uses para
   escribir consultas ni migraciones.
6. **`__pycache__` y `db.sqlite3` están versionados** y no hay `.gitignore` en la
   raíz (solo dentro de `venv/`). Algunos `.pyc` están en conflicto (`UU`).
7. **Credenciales y `SECRET_KEY` hardcodeadas**, `DEBUG=True`,
   `ALLOWED_HOSTS=[]`. No apto para producción tal cual.
8. **`LANGUAGE_CODE='en-us'` y `TIME_ZONE='UTC'`** con interfaz en español. Por
   eso los números usan separador anglosajón (`floatformat:"0g"` →
   `3,000,000`). Si se cambia a `es-CO`, revisar formatos de fecha/precio.
9. **`Empresa.activa`, `OfertaEmpleo.activa` y `RepresentanteEmpresa.activo`**
   son borrado lógico; la landing filtra por empresa y oferta, y el panel de
   empresa solo considera vínculos activos. No basta con `activa=True`.
10. **`reportlab` es obligatorio** para `/panel/usuarios/pdf/`. Ya está en
    `requirements.txt`.
11. **`HojaVida.archivo` requiere `uuid`** (ya importado). Si se toca
    `ruta_hoja_vida`, mantener el `import uuid`.
12. **`PostularView` exige hoja de vida**; si se prueba la postulación sin CV,
    redirige con el mensaje `sin_hoja_vida` (no crea la postulación).
13. **`AspiranteOfertasView` vive en `usuarios/views.py`** pero su plantilla en
    `oferta_empleo/templates/aspirante/ofertas.html` (funciona por `APP_DIRS`).
14. **La app `usuarios` sigue concentrando la lógica.** `oferta_empleo` ya tiene
    las vistas de admin de ofertas y las reglas de empresa; `postulaciones` sigue
    solo con modelos.
15. **El repo está a medio commitear**: hay archivos nuevos y modificados. Revisar
    `git status` antes de trabajar y no hacer `git add -A` a ciegas (arrastraría
    `__pycache__`, `db.sqlite3` y `venv`).
16. **Rama única `main`.** No hay flujo de ramas definido.
17. **Un aspirante con solicitud pendiente NO es representante**: sigue con rol
    `Aspirante` hasta que lo aprueben. No cambiar el rol al crear la solicitud.
18. **No hay índice único de solicitudes pendientes** (MySQL no soporta índices
    parciales). La regla "una pendiente por usuario/empresa" se valida en
    `RegistroForm` y `SolicitudVinculoForm`; si se agrega otro punto de entrada,
    repetir la validación.
19. **`destino_por_rol` está definida dos veces** en `usuarios/views.py`; gana la
    segunda (empresa → `/empresa/`). Si se edita, tocar la definición final.
20. **El context processor `solicitudes_pendientes` consulta la BD en cada render**
    de un usuario con rol empresa (2–3 queries). Es aceptable hoy; si crece,
    cachear o moverlo a las vistas que lo usan.
21. **`primer_representante()` depende del orden de `id`** y de
    `usuario.is_active`. Si se inactiva al principal, el siguiente activo pasa a
    aprobar; no hay campo "principal" explícito.

---

## 8. Convenciones de trabajo

- Código, comentarios, textos de UI, mensajes y nombres de tablas/columnas en
  **español**.
- Vistas basadas en clases cuando hay formularios/login
  (`FormView`, `LoginView`, `UpdateView`, `TemplateView`); funciones para la
  landing y acciones simples (`IndexView` es función; `PostularView` es `View`).
- Formularios en `forms.py` de cada app; plantillas por app en
  `templates/<app>/`.
- CSS propio por página, sin frameworks; reutilizar clases existentes antes de
  inventar nuevas.
- Mensajes al usuario con `django.contrib.messages`.
- Seguridad: `{% csrf_token %}` en todos los POST, validar `next` con
  `url_has_allowed_host_and_scheme`, no confiar en el rol enviado por el cliente
  (el `rol` del registro sí viene del cliente, pero está limitado a dos choices).

---

## 9. Comandos útiles

```powershell
# Desde ObrasAIR/
python manage.py check
python manage.py makemigrations
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py showmigrations
python manage.py shell
python manage.py createsuperuser
python manage.py runserver
python manage.py test

# Recrear la base desde cero (DESTRUCTIVO, pide contraseña)
python reset_db.py
```

---

## 10. Prompt corto para arrancar una sesión de IA

> Estás en el repo **ObrasAIR-Django**: bolsa de empleo de construcción en
> Colombia, Django 5.0.2 + MySQL/MariaDB vía PyMySQL, usuario personalizado por
> email con roles Administrador / Representante de empresa / Aspirante. La mayor
> parte de la lógica está en la app `usuarios`; `oferta_empleo` tiene las
> vistas/URLs de administración de ofertas, el modelo `SolicitudVinculo` y las
> reglas de empresa (`reglas.py`); `postulaciones` solo tiene modelos. Hay panel
> de administrador (`/panel/`), panel de aspirante (`/aspirante/`) y panel de
> empresa (`/empresa/`, con `/empresa/gestion/`). La hoja de vida en PDF es
> obligatoria para postularse. El registro de empresa pide NIT + cargo: si el NIT
> existe se crea una solicitud de vínculo que aprueba el representante principal;
> si no existe, se crea la empresa. Ejecuta los comandos desde `ObrasAIR/` con el
> `venv` de la raíz. La fuente de verdad del esquema son las migraciones (ignora
> `database_obrasair.sql` y `db.sqlite3`). No toques `pymysql.version_info` en
> `ObrasAIR/__init__.py`. Antes de cambiar algo, lee `AGENTS.md` completo y revisa
> `git status`; hay código duplicado en `ObrasAIR/urls.py` (gana la última lista).
````

### `README.md`

````text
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
| **Administrador** | Gestiona ofertas, usuarios y empresas, y consulta métricas desde su panel. | ✅ Implementado |
| **Representante de empresa** | Registra su empresa, edita sus datos y aprueba solicitudes de vínculo desde `/empresa/`. | ✅ Panel de gestión (ofertas pendientes) |
| **Aspirante** | Busca ofertas, se postula, sube su hoja de vida y puede pedir vínculo a una empresa. | ✅ Implementado |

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
| `/registro/` | Registro de aspirantes y empresas (NIT: vínculo o empresa nueva) | Público |
| `/iniciar-sesion/` | Inicio de sesión (con correo y contraseña) | Público |
| `/cerrar-sesion/` | Cierre de sesión (POST) | Autenticado |
| `/panel/` | Panel del administrador con métricas | Solo Administrador |
| `/panel/ofertas/` | Gestión de ofertas publicadas | Solo Administrador |
| `/panel/usuarios/` | Gestión de usuarios y reporte PDF | Solo Administrador |
| `/panel/empresas/` | Gestión de empresas registradas | Solo Administrador |
| `/panel/perfil/` | Edición del perfil del administrador | Solo Administrador |
| `/aspirante/` | Panel del aspirante (inicio) | Solo Aspirante |
| `/aspirante/ofertas/` | Ofertas disponibles para postularse | Solo Aspirante |
| `/aspirante/vincular-empresa/` | Solicitar vínculo a una empresa existente | Solo Aspirante |
| `/aspirante/perfil/` | Perfil y hoja de vida del aspirante | Solo Aspirante |
| `/empresa/` | Panel de la empresa (métricas e inicio) | Solo Representante de empresa |
| `/empresa/gestion/` | Datos de la empresa y solicitudes de vínculo | Solo Representante de empresa |
| `/admin/` | Django admin (empresas, representantes, ofertas, postulaciones, solicitudes) | Usuarios `is_staff` |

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
    ├── usuarios/          # App principal: usuarios, paneles, hoja de vida
    ├── oferta_empleo/     # Empresas, ofertas, solicitudes de vínculo y reglas
    └── postulaciones/     # Modelo de Postulacion (sin vistas propias)
```

Para el detalle archivo por archivo, el modelo de datos completo y las trampas del
proyecto, consulta [`AGENTS.md`](AGENTS.md).

## Estado del proyecto

**Implementado**

- Landing con búsqueda por texto, filtros (ciudad, jornada, contrato, salario),
  orden y paginación.
- Registro de aspirantes y de empresas. En el registro de empresa se ingresa el
  NIT: si la empresa ya existe se envía una solicitud de vínculo que aprueba su
  representante principal; si no existe, se crea la empresa y su representante.
- Inicio y cierre de sesión por correo electrónico.
- Postulación de aspirantes con prevención de duplicados y hoja de vida
  obligatoria.
- Panel de administrador: métricas, gestión de ofertas, usuarios (activar/inactivar,
  cambiar rol y **reporte PDF**) y empresas.
- Edición y eliminación de la cuenta del administrador.
- Panel de aspirante: inicio, ofertas, perfil, hoja de vida en PDF (subir, ver,
  reemplazar y eliminar) y solicitud de vínculo a una empresa.
- Panel de empresa: inicio con métricas y gestión (editar datos de la empresa y
  aprobar/rechazar solicitudes de vínculo).
- Django admin para empresas, representantes, ofertas, postulaciones y
  solicitudes de vínculo.

**Pendiente**

- Publicar, editar y cerrar ofertas y revisar postulantes desde el panel de
  empresa.
- Página "mis postulaciones" del aspirante (hoy solo el resumen del inicio).
- Gestión del estado de las postulaciones por parte de la empresa.
- Recuperación de contraseña, páginas legales y algunos enlaces del panel/footer.
- Notificación por correo de las solicitudes (hoy solo badge y bandeja in-app).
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
- Las hojas de vida se guardan en `ObrasAIR/media/hojas_vida/` (se crea sola) y se
  sirven mediante una vista protegida, no directamente por `/media/`.
- El reporte PDF de usuarios usa `reportlab`, incluido en `requirements.txt`.
````

### `requirements.txt`

````text
asgiref==3.13.0
cffi==2.1.1
cryptography==50.0.2
Django==5.0.2
pycparser==3.12
PyMySQL==1.2.4
reportlab==5.1.2
sqlparse==0.6.1
tzdata==2026.6
````

### `ObrasAIR/manage.py`

````text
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

### `ObrasAIR/reset_db.py`

````text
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

### `ObrasAIR/database_obrasair.sql`

````text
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

### `ObrasAIR/ObrasAIR/__init__.py`

````text
import pymysql

pymysql.version_info = (2, 2, 1, "final", 0)
pymysql.install_as_MySQLdb()
````

### `ObrasAIR/ObrasAIR/settings.py`

````text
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
                'usuarios.context_processors.solicitudes_pendientes',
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

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
````

### `ObrasAIR/ObrasAIR/urls.py`

````text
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
    path('', include('oferta_empleo.urls')),
]
````

### `ObrasAIR/ObrasAIR/asgi.py`

````text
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

### `ObrasAIR/ObrasAIR/wsgi.py`

````text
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

### `ObrasAIR/usuarios/__init__.py`

> Archivo vacío.

### `ObrasAIR/usuarios/apps.py`

````text
from django.apps import AppConfig


class UsuariosConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'usuarios'
````

### `ObrasAIR/usuarios/admin.py`

````text
from django.contrib import admin

# Register your models here.
````

### `ObrasAIR/usuarios/context_processors.py`

````text
"""Context processors compartidos por las plantillas."""

from oferta_empleo.reglas import solicitudes_pendientes_de


def solicitudes_pendientes(request):
    """Badge del panel de empresa: solicitudes que puede responder el usuario."""
    usuario = getattr(request, 'user', None)
    rol = getattr(usuario, 'rol', None)
    if (not usuario or not usuario.is_authenticated
            or not rol or rol.tipo_rol != 'Representante de empresa'):
        return {'solicitudes_pendientes': 0}
    return {'solicitudes_pendientes': solicitudes_pendientes_de(usuario).count()}
````

### `ObrasAIR/usuarios/models.py`

````text
import uuid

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


def ruta_hoja_vida(instance, filename):
    return f'hojas_vida/{instance.usuario_id}/{uuid.uuid4().hex}.pdf'


class HojaVida(models.Model):
    usuario = models.OneToOneField(Usuario, on_delete=models.CASCADE,
                                   related_name='hoja_vida', db_column='id_usuario')
    archivo = models.FileField(upload_to=ruta_hoja_vida, max_length=250, db_column='ruta_archivo')
    nombre_archivo = models.CharField(max_length=150)
    fecha_subida = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'hoja_vida'
````

### `ObrasAIR/usuarios/forms.py`

````text
from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.validators import RegexValidator
from django.db import transaction

from oferta_empleo.models import Empresa, RepresentanteEmpresa, SolicitudVinculo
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
    nit = forms.CharField(label='NIT de la empresa', required=False, validators=[NUMEROS],
                          widget=forms.TextInput(attrs={**NUM, 'maxlength': 12}))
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
    NOMBRES_EMPRESA_NUEVA = ['nombre_comercial', 'razon_social', 'departamento', 'ciudad',
                             'email_empresa', 'telefono_empresa', 'direccion_empresa']
    completos = {'direccion', 'razon_social', 'direccion_empresa'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.mostrar_empresa_nueva = False
        self.empresa_encontrada = None
        self.solicitud_pendiente = None

    def campos_personales(self):
        return [self[n] for n in self.NOMBRES_PERSONALES]

    def campos_empresa_nueva(self):
        return [self[n] for n in self.NOMBRES_EMPRESA_NUEVA]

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
            self._validar_empresa(d)
        return d

    def _validar_empresa(self, d):
        """Valida el NIT: si existe se pide vinculación; si no, se registra la empresa."""
        if 'nit' in self.errors:
            return  # El validador del campo ya explicó el problema.
        nit = d.get('nit')
        if not nit:
            self.add_error('nit', 'Ingresa el NIT de la empresa.')
            return
        if not d.get('cargo'):
            self.add_error('cargo', 'Indica tu cargo en la empresa.')

        empresa = Empresa.objects.filter(nit=int(nit)).first()
        if empresa:
            self.empresa_encontrada = empresa
            if not empresa.activa:
                self.add_error('nit', 'Esta empresa está inactiva. Contacta a un administrador.')
            return

        self.mostrar_empresa_nueva = True
        for nombre in self.NOMBRES_EMPRESA_NUEVA:
            if nombre not in self.errors and not d.get(nombre):
                self.add_error(nombre, 'Este campo es obligatorio para registrar la empresa.')

    @transaction.atomic
    def save(self):
        d = self.cleaned_data
        self.solicitud_pendiente = None

        empresa_existente = None
        if d['rol'] == 'Representante de empresa':
            empresa_existente = Empresa.objects.filter(nit=int(d['nit'])).first()

        # Quien pide vincularse a una empresa existente queda como Aspirante
        # hasta que el representante principal apruebe la solicitud.
        tipo_rol = 'Aspirante' if empresa_existente else d['rol']
        rol, _ = Rol.objects.get_or_create(tipo_rol=tipo_rol)

        usuario = Usuario.objects.create_user(
            email=d['email'], password=d['password'], rol=rol,
            tipo_documento=d['tipo_documento'], numero_documento=int(d['numero_documento']),
            primer_nombre=d['primer_nombre'], segundo_nombre=d['segundo_nombre'] or None,
            primer_apellido=d['primer_apellido'], segundo_apellido=d['segundo_apellido'] or None,
            telefono=int(d['telefono']), direccion=d['direccion'],
        )
        if d['rol'] == 'Representante de empresa':
            if empresa_existente:
                self.solicitud_pendiente = SolicitudVinculo.objects.create(
                    usuario=usuario, empresa=empresa_existente, cargo=d['cargo'])
            else:
                empresa, creada = Empresa.objects.get_or_create(
                    nit=int(d['nit']),
                    defaults={
                        'nombre_comercial': d['nombre_comercial'],
                        'razon_social': d['razon_social'],
                        'departamento': d['departamento'],
                        'ciudad': d['ciudad'],
                        'telefono': int(d['telefono_empresa']),
                        'email': d['email_empresa'],
                        'direccion': d['direccion_empresa'],
                    },
                )
                if creada:
                    RepresentanteEmpresa.objects.create(
                        usuario=usuario, empresa=empresa, cargo=d['cargo'], activo=True)
                else:
                    # Otro registro creó la empresa mientras tanto: se envía solicitud.
                    rol_aspirante, _ = Rol.objects.get_or_create(tipo_rol='Aspirante')
                    usuario.rol = rol_aspirante
                    usuario.save(update_fields=['rol'])
                    self.solicitud_pendiente = SolicitudVinculo.objects.create(
                        usuario=usuario, empresa=empresa, cargo=d['cargo'])
        return usuario


class EmpresaForm(forms.ModelForm):
    """Datos de la empresa que puede editar su representante (el NIT no se toca)."""

    departamento = forms.ChoiceField(
        label='Departamento',
        choices=[('', 'Selecciona...')] + [(d, d) for d in DEPARTAMENTOS],
    )
    completos = {'razon_social', 'direccion'}

    class Meta:
        model = Empresa
        fields = ['nombre_comercial', 'razon_social', 'departamento', 'ciudad',
                  'telefono', 'email', 'direccion']
        labels = {
            'nombre_comercial': 'Nombre comercial',
            'razon_social': 'Razón social',
            'departamento': 'Departamento',
            'ciudad': 'Ciudad',
            'telefono': 'Teléfono',
            'email': 'Correo electrónico',
            'direccion': 'Dirección',
        }
        widgets = {
            'telefono': forms.TextInput(attrs={'inputmode': 'numeric', 'maxlength': 10}),
        }

    def clean_telefono(self):
        telefono = self.cleaned_data['telefono']
        if not re.fullmatch(r'3\d{9}', str(telefono)):
            raise forms.ValidationError('Debe tener 10 dígitos y comenzar por 3.')
        return telefono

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

class SolicitudVinculoForm(forms.Form):
    """Un aspirante ya registrado pide vincularse a una empresa existente."""

    nit = forms.CharField(label='NIT de la empresa', validators=[NUMEROS],
                          widget=forms.TextInput(attrs={**NUM, 'maxlength': 12}))
    cargo = forms.CharField(label='Tu cargo en la empresa', min_length=2, max_length=50,
                            widget=forms.TextInput(attrs={'placeholder': 'Ej. Gerente de Talento Humano'}))

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.usuario = usuario
        self.empresa = None

    def clean_nit(self):
        nit = self.cleaned_data['nit']
        self.empresa = Empresa.objects.filter(nit=int(nit)).first()
        if not self.empresa:
            raise forms.ValidationError('No existe una empresa con este NIT.')
        if not self.empresa.activa:
            raise forms.ValidationError('Esta empresa está inactiva. Contacta a un administrador.')
        return nit

    def clean(self):
        d = super().clean()
        if not self.empresa or not self.usuario:
            return d
        if SolicitudVinculo.objects.filter(
                usuario=self.usuario, empresa=self.empresa,
                estado=SolicitudVinculo.Estado.PENDIENTE).exists():
            self.add_error('nit', 'Ya tienes una solicitud pendiente para esta empresa.')
        elif RepresentanteEmpresa.objects.filter(
                usuario=self.usuario, empresa=self.empresa, activo=True).exists():
            self.add_error('nit', 'Ya eres representante de esta empresa.')
        return d

    def save(self):
        return SolicitudVinculo.objects.create(
            usuario=self.usuario, empresa=self.empresa, cargo=self.cleaned_data['cargo'])


class HojaVidaForm(forms.Form):
    archivo = forms.FileField(label='Hoja de vida')

    def clean_archivo(self):
        archivo = self.cleaned_data['archivo']
        if not archivo.name.lower().endswith('.pdf'):
            raise forms.ValidationError('El archivo debe ser un PDF.')
        if archivo.size > 5 * 1024 * 1024:
            raise forms.ValidationError('El archivo supera los 5 MB.')
        if archivo.read(5) != b'%PDF-':
            raise forms.ValidationError('El archivo no parece un PDF válido.')
        archivo.seek(0)
        return archivo
````

### `ObrasAIR/usuarios/views.py`

````text
import re
from io import BytesIO
from xml.sax.saxutils import escape

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import DetailView, FormView, TemplateView, UpdateView

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from oferta_empleo.models import Empresa, OfertaEmpleo, RepresentanteEmpresa, SolicitudVinculo
from oferta_empleo.reglas import es_representante_principal, vinculo_activo
from postulaciones.models import Postulacion
from .forms import EmpresaForm, HojaVidaForm, PerfilForm, RegistroForm, SolicitudVinculoForm
from .models import HojaVida, Rol, Usuario


SALARIOS = {'bajo': (None, 1500000), 'medio': (1500000, 3000000), 'alto': (3000000, None)}


def destino_por_rol(usuario):
    nombres = {'Administrador': 'admin_index', 'Aspirante': 'aspirante_index'}
    return reverse(nombres.get(usuario.rol.tipo_rol, 'inicio'))


class SoloAdminMixin(UserPassesTestMixin):
    def test_func(self):
        u = self.request.user
        return u.is_authenticated and u.rol.tipo_rol == 'Administrador'


class SoloAspiranteMixin(UserPassesTestMixin):
    def test_func(self):
        u = self.request.user
        return u.is_authenticated and u.rol.tipo_rol == 'Aspirante'


class InicioSesionView(LoginView):
    template_name = 'usuarios/inicio_sesion.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        return self.get_redirect_url() or destino_por_rol(self.request.user)


class RegistroView(FormView):
    template_name = 'usuarios/registro.html'
    form_class = RegistroForm

    def form_valid(self, form):
        usuario = form.save()
        login(self.request, usuario)
        if form.solicitud_pendiente:
            messages.info(
                self.request,
                f'Tu solicitud para vincularte a «{form.solicitud_pendiente.empresa.nombre_comercial}» '
                'fue enviada. Queda pendiente de aprobación por el representante principal.'
            )
        else:
            messages.success(self.request, '¡Tu cuenta fue creada correctamente!')
        return redirect(destino_por_rol(usuario))


class ComprobarNitView(View):
    """Consulta pública usada por el registro para saber si un NIT ya existe."""

    def get(self, request):
        nit = request.GET.get('nit', '').strip()
        if not re.fullmatch(r'\d{5,12}', nit):
            return JsonResponse({'valido': False})
        empresa = Empresa.objects.filter(nit=int(nit)).first()
        if not empresa:
            return JsonResponse({'valido': True, 'existe': False})
        return JsonResponse({
            'valido': True,
            'existe': True,
            'activa': empresa.activa,
            'nombre': empresa.nombre_comercial,
        })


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

        if not hasattr(request.user, 'hoja_vida'):
            messages.error(request, 'Antes de postularte debes subir tu hoja de vida.', extra_tags='sin_hoja_vida')
            return redirect(destino)

        oferta = get_object_or_404(OfertaEmpleo, pk=pk, activa=True, fecha_cierre__gte=timezone.now())
        _, creada = Postulacion.objects.get_or_create(usuario=request.user, oferta=oferta)
        if creada:
            messages.success(request, f'Te postulaste a «{oferta.nombre}». ¡Mucha suerte!')
        else:
            messages.info(request, 'Ya te habías postulado a esta oferta.')
        return redirect(destino)


class EmpresasAdminView(SoloAdminMixin, TemplateView):
    template_name = 'usuarios/admin/empresas.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        q = self.request.GET.get('q', '').strip()

        empresas = (Empresa.objects
                    .annotate(n_ofertas=Count('ofertas', distinct=True),
                              n_postulaciones=Count('ofertas__postulaciones', distinct=True))
                    .prefetch_related('representantes__usuario')
                    .order_by('-id'))
        if q:
            filtro = (Q(nombre_comercial__icontains=q) | Q(razon_social__icontains=q)
                      | Q(ciudad__icontains=q) | Q(email__icontains=q))
            if q.isdigit():
                filtro |= Q(nit__icontains=q)
            empresas = empresas.filter(filtro)

        pagina = Paginator(empresas, 10).get_page(self.request.GET.get('page'))
        params = self.request.GET.copy()
        params.pop('page', None)
        ctx.update(pagina=pagina, total=pagina.paginator.count, q=q, qs=params.urlencode())
        return ctx


class EmpresaDetalleView(SoloAdminMixin, DetailView):
    model = Empresa
    template_name = 'usuarios/admin/empresa_detalle.html'
    context_object_name = 'empresa'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        empresa = self.object
        ofertas = empresa.ofertas.annotate(n_post=Count('postulaciones')).order_by('-fecha_creacion')
        ctx.update(
            representantes=empresa.representantes.select_related('usuario'),
            ofertas=ofertas,
            n_ofertas=ofertas.count(),
            n_postulaciones=Postulacion.objects.filter(oferta__empresa=empresa).count(),
        )
        return ctx


class EmpresaEliminarView(SoloAdminMixin, View):
    def post(self, request, pk):
        empresa = get_object_or_404(Empresa, pk=pk)
        nombre = empresa.nombre_comercial
        empresa.delete()
        messages.success(request, f'La empresa «{nombre}» fue eliminada.')
        return redirect('admin_empresas')


def filtrar_usuarios(get):
    f = {
        'q': get.get('q', '').strip(),
        'estado': get.get('estado', ''),
        'rol': get.get('rol', ''),
        'empresa': get.get('empresa', ''),
    }
    usuarios = Usuario.objects.select_related('rol').order_by('primer_nombre', 'primer_apellido')

    if f['q']:
        usuarios = usuarios.filter(
            Q(primer_nombre__icontains=f['q']) | Q(segundo_nombre__icontains=f['q']) |
            Q(primer_apellido__icontains=f['q']) | Q(segundo_apellido__icontains=f['q']) |
            Q(email__icontains=f['q']) | Q(numero_documento__icontains=f['q'])
        )
    if f['estado'] == 'activos':
        usuarios = usuarios.filter(is_active=True)
    elif f['estado'] == 'inactivos':
        usuarios = usuarios.filter(is_active=False)
    if f['rol'] in Rol.Tipo.values:
        usuarios = usuarios.filter(rol__tipo_rol=f['rol'])
    if f['empresa'].isdigit():
        ids = RepresentanteEmpresa.objects.filter(empresa_id=f['empresa']).values_list('usuario_id', flat=True)
        usuarios = usuarios.filter(pk__in=ids)
    return usuarios, f


def empresas_de(usuarios):
    mapa = {}
    vinculos = RepresentanteEmpresa.objects.filter(usuario_id__in=[u.pk for u in usuarios]).select_related('empresa')
    for v in vinculos:
        mapa.setdefault(v.usuario_id, []).append(v.empresa.nombre_comercial)
    return mapa


def motivo_bloqueo(request, usuario):
    if usuario.pk == request.user.pk:
        return 'No puedes cambiar tu propia cuenta.'
    es_admin = usuario.rol.tipo_rol == Rol.Tipo.ADMIN
    admins_activos = Usuario.objects.filter(rol__tipo_rol=Rol.Tipo.ADMIN, is_active=True).count()
    if es_admin and usuario.is_active and admins_activos <= 1:
        return 'Debe quedar al menos un administrador activo.'
    return None


def volver(request):
    destino = request.POST.get('next', '')
    if url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}):
        return redirect(destino)
    return redirect('admin_usuarios')


class UsuariosAdminView(SoloAdminMixin, TemplateView):
    template_name = 'usuarios/admin/usuarios.html'
    por_pagina = 10

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        usuarios, f = filtrar_usuarios(self.request.GET)

        pagina = Paginator(usuarios, self.por_pagina).get_page(self.request.GET.get('page'))
        pagina.object_list = list(pagina.object_list)
        mapa = empresas_de(pagina.object_list)
        for u in pagina.object_list:
            u.nombres_empresas = mapa.get(u.pk, [])

        params = self.request.GET.copy()
        params.pop('page', None)

        ctx.update({
            'pagina': pagina,
            'total': usuarios.count(),
            'f': f,
            'qs': params.urlencode(),
            'hay_filtros': any(f.values()),
            'roles': Rol.Tipo.choices,
            'empresas': Empresa.objects.annotate(n_rep=Count('representantes'))
                               .filter(n_rep__gt=0).order_by('nombre_comercial'),
        })
        return ctx


class UsuarioEstadoView(SoloAdminMixin, View):
    def post(self, request, pk):
        usuario = get_object_or_404(Usuario.objects.select_related('rol'), pk=pk)
        error = motivo_bloqueo(request, usuario)
        if error:
            messages.error(request, error)
        else:
            usuario.is_active = not usuario.is_active
            usuario.save(update_fields=['is_active'])
            estado = 'activada' if usuario.is_active else 'inactivada'
            messages.success(request, f'La cuenta de {usuario.get_full_name()} fue {estado}.')
        return volver(request)


class UsuarioRolView(SoloAdminMixin, View):
    def post(self, request, pk):
        usuario = get_object_or_404(Usuario.objects.select_related('rol'), pk=pk)
        nuevo = request.POST.get('rol', '')
        if nuevo not in Rol.Tipo.values:
            messages.error(request, 'Elige un rol válido.')
        elif nuevo == usuario.rol.tipo_rol:
            messages.success(request, f'{usuario.get_full_name()} ya tenía ese rol.')
        else:
            error = motivo_bloqueo(request, usuario)
            if error:
                messages.error(request, error)
            else:
                usuario.rol = get_object_or_404(Rol, tipo_rol=nuevo)
                usuario.save(update_fields=['rol'])
                messages.success(request, f'{usuario.get_full_name()} ahora es {nuevo}.')
        return volver(request)


def sigla_documento(usuario):
    texto = usuario.get_tipo_documento_display()
    return texto[1:texto.index(')')] if texto.startswith('(') and ')' in texto else texto


def construir_pdf(filas, filtros_texto, fecha, total):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=landscape(A4), title='Reporte de usuarios', author='ObrasAIR',
        leftMargin=1.5 * cm, rightMargin=1.5 * cm, topMargin=1.5 * cm, bottomMargin=1.6 * cm,
    )
    navy, fog = colors.HexColor('#0D1F3C'), colors.HexColor('#F7F9FC')
    titulo = ParagraphStyle('t', fontName='Helvetica-Bold', fontSize=20, textColor=navy, leading=24)
    normal = ParagraphStyle('n', fontName='Helvetica', fontSize=9.5, textColor=colors.HexColor('#455A7A'), leading=13)
    celda = ParagraphStyle('c', fontName='Helvetica', fontSize=8.5, leading=11, textColor=navy)
    cabeza = ParagraphStyle('h', parent=celda, fontName='Helvetica-Bold', textColor=colors.white)

    historia = [
        Paragraph('Reporte de usuarios', titulo),
        Spacer(1, 4),
        Paragraph(f'ObrasAIR - Generado el {fecha:%d/%m/%Y a las %H:%M}', normal),
        Paragraph(f'<b>Filtros:</b> {escape(filtros_texto)}', normal),
        Paragraph(f'<b>Total:</b> {total} usuario{"" if total == 1 else "s"}', normal),
        Spacer(1, 12),
    ]

    encabezados = ['Usuario', 'Documento', 'Correo', 'Rol', 'Empresa', 'Estado']
    datos = [[Paragraph(h, cabeza) for h in encabezados]]
    for fila in filas:
        datos.append([Paragraph(escape(str(x)), celda) for x in fila])

    tabla = Table(datos, colWidths=[6 * cm, 3.6 * cm, 6.4 * cm, 4 * cm, 4.5 * cm, 2.2 * cm], repeatRows=1)
    tabla.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), navy),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, fog]),
        ('LINEBELOW', (0, 0), (-1, -1), 0.4, colors.HexColor('#DCE3EE')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
    ]))
    historia.append(tabla)
    if not filas:
        historia += [Spacer(1, 14), Paragraph('No hay usuarios con estos filtros.', normal)]

    def pie(canvas, documento):
        canvas.saveState()
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(colors.HexColor('#64748B'))
        canvas.drawString(1.5 * cm, 0.9 * cm, 'ObrasAIR - Reporte de usuarios')
        canvas.drawRightString(landscape(A4)[0] - 1.5 * cm, 0.9 * cm, f'Página {documento.page}')
        canvas.restoreState()

    doc.build(historia, onFirstPage=pie, onLaterPages=pie)
    return buffer.getvalue()


class UsuariosPdfView(SoloAdminMixin, View):
    def get(self, request):
        usuarios, f = filtrar_usuarios(request.GET)
        usuarios = list(usuarios)
        mapa = empresas_de(usuarios)

        partes = []
        if f['q']:
            partes.append(f'búsqueda "{f["q"]}"')
        if f['estado'] in ('activos', 'inactivos'):
            partes.append(f'estado: {f["estado"]}')
        if f['rol'] in Rol.Tipo.values:
            partes.append(f'rol: {f["rol"]}')
        if f['empresa'].isdigit():
            empresa = Empresa.objects.filter(pk=f['empresa']).first()
            if empresa:
                partes.append(f'empresa: {empresa.nombre_comercial}')

        filas = [
            (
                u.get_full_name(),
                f'{sigla_documento(u)} {u.numero_documento}',
                u.email,
                u.rol.tipo_rol,
                ', '.join(mapa.get(u.pk, [])) or '-',
                'Activo' if u.is_active else 'Inactivo',
            )
            for u in usuarios
        ]
        ahora = timezone.localtime()
        pdf = construir_pdf(filas, '; '.join(partes) or 'ninguno (todos los usuarios)', ahora, len(filas))

        respuesta = HttpResponse(pdf, content_type='application/pdf')
        respuesta['Content-Disposition'] = f'inline; filename="reporte_usuarios_{ahora:%Y%m%d_%H%M}.pdf"'
        return respuesta


class AspiranteIndexView(SoloAspiranteMixin, TemplateView):
    template_name = 'usuarios/aspirante/index.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        usuario = self.request.user

        conteos = dict(Postulacion.objects.filter(usuario=usuario)
                       .values_list('estado').annotate(n=Count('id')))
        total = sum(conteos.values())
        etiquetas = dict(Postulacion.Estado.choices)
        por_estado = [{'nombre': etiquetas[e], 'total': n, 'pct': round(n * 100 / total)}
                      for e, n in conteos.items()]

        ya_postuladas = list(Postulacion.objects.filter(usuario=usuario).values_list('oferta_id', flat=True))
        activas = OfertaEmpleo.objects.filter(activa=True, empresa__activa=True,
                                              fecha_cierre__gte=timezone.now())

        ctx.update(
            total_postulaciones=total,
            en_proceso=sum(conteos.get(e, 0) for e in ('enviada', 'en_revision', 'preseleccionada', 'entrevista')),
            contratado=conteos.get('contratado', 0),
            ofertas_disponibles=activas.count(),
            por_estado=por_estado,
            mis_postulaciones=(Postulacion.objects.filter(usuario=usuario)
                               .select_related('oferta__empresa').order_by('-fecha_postulacion')[:5]),
            ofertas=(activas.exclude(id__in=ya_postuladas).select_related('empresa')
                     .order_by('-fecha_creacion')[:5]),
            tiene_hoja_vida=HojaVida.objects.filter(usuario=usuario).exists(),
            solicitud_pendiente=(SolicitudVinculo.objects
                                 .filter(usuario=usuario, estado=SolicitudVinculo.Estado.PENDIENTE)
                                 .select_related('empresa').first()),
        )
        return ctx


class AspiranteOfertasView(SoloAspiranteMixin, TemplateView):
    template_name = 'aspirante/ofertas.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ahora = timezone.now()
        ofertas = (OfertaEmpleo.objects.filter(
            activa=True, empresa__activa=True, fecha_cierre__gte=ahora
        ).select_related('empresa'))
        jornadas = OfertaEmpleo.Jornada.choices
        contratos = OfertaEmpleo.Contrato.choices
        f = {
            'q': self.request.GET.get('q', '').strip(),
            'jornada': self.request.GET.get('jornada', ''),
            'contrato': self.request.GET.get('contrato', ''),
            'salario': self.request.GET.get('salario', ''),
            'orden': self.request.GET.get('orden', 'recientes'),
        }

        if f['q']:
            ofertas = ofertas.filter(
                Q(nombre__icontains=f['q']) |
                Q(descripcion__icontains=f['q']) |
                Q(empresa__nombre_comercial__icontains=f['q']) |
                Q(empresa__ciudad__icontains=f['q'])
            )
        if f['jornada'] in dict(jornadas):
            ofertas = ofertas.filter(jornada=f['jornada'])
        if f['contrato'] in dict(contratos):
            ofertas = ofertas.filter(tipo_contrato=f['contrato'])
        minimo, maximo = SALARIOS.get(f['salario'], (None, None))
        if minimo:
            ofertas = ofertas.filter(salario__gte=minimo)
        if maximo:
            ofertas = ofertas.filter(salario__lte=maximo)
        ofertas = ofertas.order_by({
            'salario': '-salario',
            'cierre': 'fecha_cierre',
        }.get(f['orden'], '-fecha_creacion'))

        pagina = Paginator(ofertas, 6).get_page(self.request.GET.get('page'))
        params = self.request.GET.copy()
        params.pop('page', None)
        ya_postuladas = set(
            Postulacion.objects.filter(usuario=self.request.user)
            .values_list('oferta_id', flat=True)
        )

        ctx.update(
            pagina=pagina,
            total=pagina.paginator.count,
            f=f,
            jornadas=jornadas,
            contratos=contratos,
            qs=params.urlencode(),
            ya_postuladas=ya_postuladas,
            hay_filtros=any(f[key] for key in ('q', 'jornada', 'contrato', 'salario')),
            tiene_hoja_vida=HojaVida.objects.filter(usuario=self.request.user).exists(),
        )
        return ctx


class AspiranteVincularEmpresaView(SoloAspiranteMixin, FormView):
    """Un aspirante ya registrado solicita vincularse a una empresa existente."""

    template_name = 'usuarios/aspirante/vincular_empresa.html'
    form_class = SolicitudVinculoForm

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['usuario'] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['solicitud_pendiente'] = (SolicitudVinculo.objects
                                      .filter(usuario=self.request.user,
                                              estado=SolicitudVinculo.Estado.PENDIENTE)
                                      .select_related('empresa').first())
        ctx['solicitudes_previas'] = (SolicitudVinculo.objects
                                      .filter(usuario=self.request.user)
                                      .exclude(estado=SolicitudVinculo.Estado.PENDIENTE)
                                      .select_related('empresa')
                                      .order_by('-fecha_solicitud')[:5])
        return ctx

    def form_valid(self, form):
        solicitud = form.save()
        messages.info(
            self.request,
            f'Tu solicitud para vincularte a «{solicitud.empresa.nombre_comercial}» fue enviada.')
        return redirect('aspirante_index')


class AspirantePerfilView(SoloAspiranteMixin, UpdateView):
    form_class = PerfilForm
    template_name = 'usuarios/aspirante/perfil.html'
    success_url = reverse_lazy('aspirante_perfil')

    def get_object(self, queryset=None):
        return Usuario.objects.get(pk=self.request.user.pk)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['hoja_vida'] = HojaVida.objects.filter(usuario=self.request.user).first()
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Cambios guardados correctamente.')
        return super().form_valid(form)


class AspiranteEliminarCuentaView(SoloAspiranteMixin, View):
    def post(self, request):
        usuario = request.user
        hoja = HojaVida.objects.filter(usuario=usuario).first()
        if hoja:
            hoja.archivo.delete(save=False)
        logout(request)
        usuario.delete()
        return redirect('inicio')


class HojaVidaSubirView(SoloAspiranteMixin, View):
    def post(self, request):
        form = HojaVidaForm(request.POST, request.FILES)
        if not form.is_valid():
            for errores in form.errors.values():
                for e in errores:
                    messages.error(request, e)
            return redirect('aspirante_perfil')

        archivo = form.cleaned_data['archivo']
        hoja = HojaVida.objects.filter(usuario=request.user).first()
        if hoja:
            hoja.archivo.delete(save=False)
        else:
            hoja = HojaVida(usuario=request.user)
        hoja.archivo = archivo
        hoja.nombre_archivo = archivo.name[:150]
        hoja.fecha_subida = timezone.now()
        hoja.save()
        messages.success(request, 'Tu hoja de vida se guardó correctamente.')
        return redirect('aspirante_perfil')


class HojaVidaEliminarView(SoloAspiranteMixin, View):
    def post(self, request):
        hoja = HojaVida.objects.filter(usuario=request.user).first()
        if hoja:
            hoja.archivo.delete(save=False)
            hoja.delete()
            messages.success(request, 'Tu hoja de vida fue eliminada.')
        return redirect('aspirante_perfil')


class HojaVidaVerView(SoloAspiranteMixin, View):
    def get(self, request):
        hoja = get_object_or_404(HojaVida, usuario=request.user)
        try:
            return FileResponse(hoja.archivo.open('rb'), content_type='application/pdf',
                                filename=hoja.nombre_archivo)
        except FileNotFoundError:
            raise Http404('No se encontró el archivo en el servidor.')

def destino_por_rol(usuario):
    """Dónde debe aterrizar cada rol al entrar."""
    nombres = {
        'Administrador': 'admin_index',
        'Aspirante': 'aspirante_index',
        'Representante de empresa': 'empresa_index',
    }
    return reverse(nombres.get(usuario.rol.tipo_rol, 'inicio'))


class SoloRepresentanteMixin(UserPassesTestMixin):
    """Solo deja pasar a usuarios con rol Representante de empresa."""
    def test_func(self):
        u = self.request.user
        return u.is_authenticated and u.rol.tipo_rol == 'Representante de empresa'


class EmpresaIndexView(SoloRepresentanteMixin, TemplateView):
    template_name = 'usuarios/empresa/index.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        empresas = Empresa.objects.filter(representantes__usuario=self.request.user,
                                          representantes__activo=True).distinct()
        ofertas = OfertaEmpleo.objects.filter(empresa__in=empresas)
        postulaciones = Postulacion.objects.filter(oferta__empresa__in=empresas)

        conteos = dict(postulaciones.values_list('estado').annotate(n=Count('id')))
        total = sum(conteos.values())
        etiquetas = dict(Postulacion.Estado.choices)

        ctx.update(
            empresa=empresas.first(),
            ofertas_activas=ofertas.filter(activa=True, fecha_cierre__gte=timezone.now()).count(),
            total_postulaciones=total,
            por_revisar=conteos.get('enviada', 0) + conteos.get('en_revision', 0),
            contratados=conteos.get('contratado', 0),
            por_estado=[{'nombre': etiquetas[e], 'total': n, 'pct': round(n * 100 / total)}
                        for e, n in conteos.items()],
            postulaciones_recientes=(postulaciones.select_related('usuario', 'oferta')
                                     .order_by('-fecha_postulacion')[:5]),
            mis_ofertas=ofertas.annotate(n_post=Count('postulaciones')).order_by('-fecha_creacion')[:5],
        )
        return ctx


class EmpresaGestionView(SoloRepresentanteMixin, View):
    """Datos de la empresa y panel de solicitudes de vinculación."""

    template_name = 'usuarios/empresa/gestion.html'

    def _contexto(self, request, form=None):
        vinculo = vinculo_activo(request.user)
        if not vinculo:
            return {'empresa': None, 'form': None, 'solicitudes': [],
                    'puede_responder': False, 'total_pendientes': 0}

        empresa = vinculo.empresa
        puede = es_representante_principal(request.user, empresa)
        solicitudes = []
        if puede:
            solicitudes = list(SolicitudVinculo.objects
                               .filter(empresa=empresa, estado=SolicitudVinculo.Estado.PENDIENTE)
                               .select_related('usuario')
                               .order_by('fecha_solicitud'))
        return {
            'empresa': empresa,
            'vinculo': vinculo,
            'form': form if form is not None else EmpresaForm(instance=empresa),
            'solicitudes': solicitudes,
            'puede_responder': puede,
            'total_pendientes': len(solicitudes),
        }

    def get(self, request):
        return render(request, self.template_name, self._contexto(request))

    def post(self, request):
        vinculo = vinculo_activo(request.user)
        if not vinculo:
            messages.error(request, 'Tu cuenta no está vinculada a una empresa activa.')
            return redirect('empresa_index')
        form = EmpresaForm(request.POST, instance=vinculo.empresa)
        if form.is_valid():
            form.save()
            messages.success(request, 'Los datos de la empresa se actualizaron correctamente.')
            return redirect('empresa_gestion')
        return render(request, self.template_name, self._contexto(request, form=form))


class SolicitudResponderView(SoloRepresentanteMixin, View):
    """Aprueba o rechaza una solicitud de vinculación (solo el representante principal)."""

    def post(self, request, pk):
        vinculo = vinculo_activo(request.user)
        if not vinculo:
            messages.error(request, 'Tu cuenta no está vinculada a una empresa activa.')
            return redirect('empresa_index')

        empresa = vinculo.empresa
        if not es_representante_principal(request.user, empresa):
            messages.error(request, 'Solo el representante principal puede responder solicitudes.')
            return redirect('empresa_gestion')

        solicitud = get_object_or_404(
            SolicitudVinculo, pk=pk, empresa=empresa,
            estado=SolicitudVinculo.Estado.PENDIENTE)
        accion = request.POST.get('accion')

        if accion == 'aprobar':
            if not solicitud.usuario.is_active:
                messages.error(request, 'La cuenta del solicitante está inactiva.')
                return redirect('empresa_gestion')
            with transaction.atomic():
                RepresentanteEmpresa.objects.update_or_create(
                    usuario=solicitud.usuario, empresa=empresa,
                    defaults={'cargo': solicitud.cargo, 'activo': True},
                )
                rol, _ = Rol.objects.get_or_create(tipo_rol='Representante de empresa')
                usuario = solicitud.usuario
                usuario.rol = rol
                usuario.save(update_fields=['rol'])
                solicitud.estado = SolicitudVinculo.Estado.APROBADA
                solicitud.fecha_respuesta = timezone.now()
                solicitud.respondido_por = request.user
                solicitud.save(update_fields=['estado', 'fecha_respuesta', 'respondido_por'])
            messages.success(request, f'{usuario.get_full_name()} ahora es representante de la empresa.')
        elif accion == 'rechazar':
            solicitud.estado = SolicitudVinculo.Estado.RECHAZADA
            solicitud.fecha_respuesta = timezone.now()
            solicitud.respondido_por = request.user
            solicitud.save(update_fields=['estado', 'fecha_respuesta', 'respondido_por'])
            messages.info(request, 'La solicitud fue rechazada. El aspirante podrá volver a solicitarla.')
        else:
            messages.error(request, 'Acción no válida.')

        return redirect('empresa_gestion')
````

### `ObrasAIR/usuarios/urls.py`

````text
from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import (
    AdminIndexView,
    AspiranteEliminarCuentaView,
    AspiranteIndexView,
    AspiranteOfertasView,
    AspirantePerfilView,
    AspiranteVincularEmpresaView,
    ComprobarNitView,
    EliminarCuentaView,
    EmpresaDetalleView,
    EmpresaEliminarView,
    EmpresaGestionView,
    EmpresaIndexView,
    EmpresasAdminView,
    HojaVidaEliminarView,
    HojaVidaSubirView,
    HojaVidaVerView,
    IndexView,
    InicioSesionView,
    PerfilAdminView,
    PostularView,
    RegistroView,
    SolicitudResponderView,
    UsuarioEstadoView,
    UsuarioRolView,
    UsuariosAdminView,
    UsuariosPdfView,
)

urlpatterns = [
    path('', IndexView, name='inicio'),
    path('iniciar-sesion/', InicioSesionView.as_view(), name='login'),
    path('cerrar-sesion/', LogoutView.as_view(), name='logout'),
    path('registro/', RegistroView.as_view(), name='registro'),
    path('registro/comprobar-nit/', ComprobarNitView.as_view(), name='comprobar_nit'),
    path('ofertas/<int:pk>/postular/', PostularView.as_view(), name='postular'),

    path('panel/', AdminIndexView.as_view(), name='admin_index'),
    path('panel/perfil/', PerfilAdminView.as_view(), name='admin_perfil'),
    path('panel/perfil/eliminar/', EliminarCuentaView.as_view(), name='admin_eliminar_cuenta'),

    path('panel/empresas/', EmpresasAdminView.as_view(), name='admin_empresas'),
    path('panel/empresas/<int:pk>/', EmpresaDetalleView.as_view(), name='admin_empresa_detalle'),
    path('panel/empresas/<int:pk>/eliminar/', EmpresaEliminarView.as_view(), name='admin_empresa_eliminar'),

    path('panel/usuarios/', UsuariosAdminView.as_view(), name='admin_usuarios'),
    path('panel/usuarios/pdf/', UsuariosPdfView.as_view(), name='admin_usuarios_pdf'),
    path('panel/usuarios/<int:pk>/estado/', UsuarioEstadoView.as_view(), name='admin_usuario_estado'),
    path('panel/usuarios/<int:pk>/rol/', UsuarioRolView.as_view(), name='admin_usuario_rol'),

    path('aspirante/', AspiranteIndexView.as_view(), name='aspirante_index'),
    path('aspirante/ofertas/', AspiranteOfertasView.as_view(), name='aspirante_ofertas'),
    path('aspirante/vincular-empresa/', AspiranteVincularEmpresaView.as_view(), name='aspirante_vincular_empresa'),
    path('aspirante/perfil/', AspirantePerfilView.as_view(), name='aspirante_perfil'),
    path('aspirante/perfil/eliminar/', AspiranteEliminarCuentaView.as_view(), name='aspirante_eliminar_cuenta'),
    path('aspirante/hoja-de-vida/', HojaVidaVerView.as_view(), name='aspirante_hoja_vida_ver'),
    path('aspirante/hoja-de-vida/subir/', HojaVidaSubirView.as_view(), name='aspirante_hoja_vida_subir'),
    path('aspirante/hoja-de-vida/eliminar/', HojaVidaEliminarView.as_view(), name='aspirante_hoja_vida_eliminar'),

    path('empresa/', EmpresaIndexView.as_view(), name='empresa_index'),
    path('empresa/gestion/', EmpresaGestionView.as_view(), name='empresa_gestion'),
    path('empresa/solicitudes/<int:pk>/responder/', SolicitudResponderView.as_view(),
         name='empresa_solicitud_responder'),
]
````

### `ObrasAIR/usuarios/tests.py`

````text
from django.test import TestCase

# Create your tests here.
````

### `ObrasAIR/usuarios/migrations/__init__.py`

> Archivo vacío.

### `ObrasAIR/usuarios/migrations/0001_initial.py`

````text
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

### `ObrasAIR/usuarios/migrations/0002_alter_hojavida_archivo.py`

````text
# Generated by Django 5.0.2 on 2026-12-01 23:03

import usuarios.models
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('usuarios', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='hojavida',
            name='archivo',
            field=models.FileField(db_column='ruta_archivo', max_length=250, upload_to=usuarios.models.ruta_hoja_vida),
        ),
    ]
````

### `ObrasAIR/usuarios/templates/usuarios/index.html`

````text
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
            <a href="{% url 'inicio' %}" class="logo"><img src="{% static 'usuarios/img/logo.png' %}" alt=""
                    class="logo-img"><span>ObrasAIR</span></a>
            <div class="nav-links">
                <a href="#ofertas">Ofertas de empleo</a>
                {% if not user.is_authenticated %}<a href="#roles">Cómo funciona</a>{% endif %}
            </div>
            <div class="nav-actions">
                {% if user.is_authenticated %}
                    {% if user.rol.tipo_rol == 'Administrador' %}
                    <a href="{% url 'admin_index' %}" class="btn btn-ghost">Mi panel</a>
                    {% elif user.rol.tipo_rol == 'Aspirante' %}
                    <a href="{% url 'aspirante_index' %}" class="btn btn-ghost">Mi panel</a>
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
            <p class="lead">Maestros de obra, electricistas, plomeros y obreros encuentran vacantes reales en las
                mejores constructoras de Colombia.</p>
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
                        <input id="ciudad" name="ciudad" type="text" placeholder="Ej: Bogotá D.C."
                            value="{{ f.ciudad }}">
                    </div>
                    <div class="field dd">
                        <label for="jornada">Jornada</label>
                        <select id="jornada" name="jornada">
                            <option value="" {% if not f.jornada %}selected{% endif %}>Todas</option>
                            {% for valor, etiqueta in jornadas %}
                            <option value="{{ valor }}" {% if f.jornada == valor %}selected{% endif %}>{{ etiqueta }}</option>
                            {% endfor %}
                        </select>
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
                            <button type="button" class="save" aria-label="Guardar oferta" data-requiere-login
                                data-oferta="{{ o.nombre }}">♡</button>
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
                            <button type="button" class="btn btn-primary" data-requiere-login
                                data-oferta="{{ o.nombre }}">Postularme</button>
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
                        {% if pagina.has_previous %}<a class="btn btn-outline"
                            href="?{{ qs }}{% if qs %}&{% endif %}page={{ pagina.previous_page_number }}#ofertas">Anterior</a>{% endif %}
                        <span>Página {{ pagina.number }} de {{ pagina.paginator.num_pages }}</span>
                        {% if pagina.has_next %}<a class="btn btn-outline"
                            href="?{{ qs }}{% if qs %}&{% endif %}page={{ pagina.next_page_number }}#ofertas">Siguiente</a>{% endif %}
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
                <a href="{% url 'inicio' %}" class="logo"><img src="{% static 'usuarios/img/logo.png' %}" alt=""
                        class="logo-img"><span>ObrasAIR</span></a>
                <p>La bolsa de empleo del sector construcción en Colombia. Conectamos maestros de obra, electricistas,
                    plomeros y obreros con las empresas que los necesitan.</p>
                <div class="redes">
                    <a href="mailto:obrasair@gmail.com" aria-label="Correo"><svg viewBox="0 0 24 24">
                            <rect x="3" y="5" width="18" height="14" rx="2" />
                            <path d="M3 7l9 6 9-6" />
                        </svg></a>
                    <a href="https://www.facebook.com/obrasair" target="_blank" aria-label="Facebook"><svg
                            viewBox="0 0 24 24">
                            <path
                                d="M14 8h2V4.5h-2.5C11.2 4.5 10 6 10 8.3V11H7.5v3.5H10V21h3.5v-6.5H16l.5-3.5h-3V8.8c0-.5.2-.8.5-.8z" />
                        </svg></a>
                    <a href="https://www.instagram.com/obrasair" target="_blank" aria-label="Instagram"><svg
                            viewBox="0 0 24 24">
                            <rect x="3.5" y="3.5" width="17" height="17" rx="5" />
                            <circle cx="12" cy="12" r="4" />
                            <circle cx="17" cy="7" r=".6" />
                        </svg></a>
                    <a href="https://x.com/obrasair" target="_blank" aria-label="X"><svg viewBox="0 0 24 24">
                            <path d="M4 4l16 16M20 4L4 20" />
                        </svg></a>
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
            <div class="ml-ico"><svg viewBox="0 0 24 24">
                    <rect x="5" y="11" width="14" height="9" rx="2" />
                    <path d="M8 11V8a4 4 0 018 0v3" />
                </svg></div>
            <h2 id="ml-titulo">Inicia sesión para continuar</h2>
        </div>
        <div class="ml-cuerpo">
            <p id="modal-texto"></p>
            <div class="ml-acc">
                <a href="{% url 'login' %}?next={{ request.get_full_path|urlencode }}" class="btn btn-primary">Iniciar
                    sesión</a>
                <a href="{% url 'registro' %}" class="btn btn-outline">Crear una cuenta gratis</a>
            </div>
            <p class="ml-pie">Es rápido y no tiene costo.</p>
        </div>
    </dialog>
    {% endif %}

    <script>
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

### `ObrasAIR/usuarios/templates/usuarios/inicio_sesion.html`

````text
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

### `ObrasAIR/usuarios/templates/usuarios/registro.html`

````text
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

                    <div class="seccion" id="seccion-empresa" hidden
                         data-mostrar-nueva="{% if form.mostrar_empresa_nueva %}1{% else %}0{% endif %}">
                        <h2>Datos de la empresa</h2>

                        <div class="grid-form">
                            <div class="campo completo{% if form.nit.errors %} con-error{% endif %}">
                                <label for="{{ form.nit.id_for_label }}">{{ form.nit.label }}</label>
                                {{ form.nit }}
                                <span class="ayuda">Ingresa el NIT de tu empresa. Si ya está registrada, enviaremos una solicitud de vinculación.</span>
                                <span id="nit-estado" class="nit-estado" role="status" aria-live="polite"></span>
                                {% for e in form.nit.errors %}<span class="error">{{ e }}</span>{% endfor %}
                            </div>
                            <div class="campo completo{% if form.cargo.errors %} con-error{% endif %}">
                                <label for="{{ form.cargo.id_for_label }}">{{ form.cargo.label }}</label>
                                {{ form.cargo }}
                                {% for e in form.cargo.errors %}<span class="error">{{ e }}</span>{% endfor %}
                            </div>
                        </div>

                        <div id="panel-empresa-nueva" class="empresa-nueva" hidden>
                            <p class="aviso-empresa">No encontramos una empresa con ese NIT. Si eres el primero en registrarla, crea su perfil aquí.</p>
                            <button type="button" class="btn btn-outline" id="btn-nueva-empresa">Registrar empresa nueva</button>
                            <div class="grid-form" id="campos-empresa-nueva" hidden>
                                {% for campo in form.campos_empresa_nueva %}
                                <div class="campo{% if campo.name in form.completos %} completo{% endif %}{% if campo.errors %} con-error{% endif %}">
                                    <label for="{{ campo.id_for_label }}">{{ campo.label }}</label>
                                    {{ campo }}
                                    {% for e in campo.errors %}<span class="error">{{ e }}</span>{% endfor %}
                                </div>
                                {% endfor %}
                            </div>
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
    var seccionEmpresa = document.getElementById('seccion-empresa');
    var nitInput = document.getElementById('id_nit');
    var estadoNit = document.getElementById('nit-estado');
    var panelNueva = document.getElementById('panel-empresa-nueva');
    var btnNueva = document.getElementById('btn-nueva-empresa');
    var camposNueva = document.getElementById('campos-empresa-nueva');
    var botonEnviar = document.getElementById('btn-registro');
    var nitEncontrado = false;
    var nuevaInicial = seccionEmpresa.dataset.mostrarNueva === '1';
    var temporizador = null;

    function marcarEstado(tipo, texto) {
        estadoNit.className = 'nit-estado ' + tipo;
        estadoNit.textContent = texto;
    }

    function mostrarCamposNueva(mostrar) {
        camposNueva.hidden = !mostrar;
        btnNueva.hidden = mostrar;
        camposNueva.querySelectorAll('input, select').forEach(function (c) { c.required = mostrar; });
    }

    function actualizarBoton() {
        if (rol.value === 'Representante de empresa' && nitEncontrado) {
            botonEnviar.textContent = 'Enviar solicitud de vinculación';
            return;
        }
        botonEnviar.textContent = (TEXTOS[rol.value] || TEXTOS['Aspirante']).boton;
    }

    function comprobarNit() {
        var nit = (nitInput.value || '').trim();
        nitEncontrado = false;
        actualizarBoton();
        if (!/^\d{5,12}$/.test(nit)) {
            panelNueva.hidden = true;
            mostrarCamposNueva(false);
            marcarEstado('', nit ? 'El NIT debe tener entre 5 y 12 dígitos.' : '');
            return;
        }
        marcarEstado('cargando', 'Comprobando NIT...');
        fetch('{% url "comprobar_nit" %}?nit=' + encodeURIComponent(nit))
            .then(function (r) { return r.json(); })
            .then(function (data) {
                if ((nitInput.value || '').trim() !== nit) { return; }
                if (!data.existe) {
                    panelNueva.hidden = false;
                    marcarEstado('nueva', 'No encontramos una empresa con este NIT.');
                    if (nuevaInicial) { mostrarCamposNueva(true); nuevaInicial = false; }
                    return;
                }
                panelNueva.hidden = true;
                mostrarCamposNueva(false);
                if (!data.activa) {
                    marcarEstado('error', 'La empresa está inactiva. Contacta a un administrador.');
                    return;
                }
                nitEncontrado = true;
                marcarEstado('ok', '✓ Empresa encontrada: ' + data.nombre + '. Te vincularás como representante.');
                actualizarBoton();
            })
            .catch(function () {
                marcarEstado('', 'No pudimos comprobar el NIT. Lo validaremos al enviar.');
            });
    }

    function aplicar(valor) {
        var t = TEXTOS[valor] || TEXTOS['Aspirante'];
        rol.value = valor in TEXTOS ? valor : 'Aspirante';
        botones.forEach(function (b) { b.classList.toggle('activo', b.dataset.rol === rol.value); });
        seccionEmpresa.hidden = rol.value !== 'Representante de empresa';
        document.getElementById('lateral-texto').textContent = t.texto;
        document.getElementById('lateral-lista').innerHTML = t.lista.map(function (i) { return '<li>' + i + '</li>'; }).join('');
        if (rol.value === 'Representante de empresa') {
            comprobarNit();
        } else {
            nitEncontrado = false;
            panelNueva.hidden = true;
            mostrarCamposNueva(false);
            marcarEstado('', '');
        }
        actualizarBoton();
    }

    botones.forEach(function (b) { b.addEventListener('click', function () { aplicar(b.dataset.rol); }); });
    nitInput.addEventListener('input', function () {
        clearTimeout(temporizador);
        temporizador = setTimeout(comprobarNit, 400);
    });
    nitInput.addEventListener('blur', comprobarNit);
    btnNueva.addEventListener('click', function () { mostrarCamposNueva(true); });

    aplicar(rol.value);
</script>
</body>
</html>
````

### `ObrasAIR/usuarios/templates/usuarios/admin/base_admin.html`

````text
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
            <a href="{% url 'admin_ofertas' %}" class="{% if request.resolver_match.url_name == 'admin_ofertas' %}activo{% endif %}">Ofertas de empleo</a>
            <a href="{% url 'admin_usuarios' %}" class="{% if request.resolver_match.url_name == 'admin_usuarios' %}activo{% endif %}">Gestionar usuarios</a>
            <a href="{% url 'admin_empresas' %}" class="{% if request.resolver_match.url_name == 'admin_empresas' or request.resolver_match.url_name == 'admin_empresa_detalle' %}activo{% endif %}">Gestionar empresas</a>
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

### `ObrasAIR/usuarios/templates/usuarios/admin/index.html`

````text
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

### `ObrasAIR/usuarios/templates/usuarios/admin/perfil.html`

````text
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

### `ObrasAIR/usuarios/templates/usuarios/admin/empresas.html`

````text
{% extends 'usuarios/admin/base_admin.html' %}
{% load static %}

{% block titulo %}Gestionar empresas{% endblock %}
{% block banda_titulo %}Gestionar empresas{% endblock %}
{% block banda_texto %}Consulta las empresas registradas por sus representantes.{% endblock %}
{% block css %}<link rel="stylesheet" href="{% static 'usuarios/gestion.css' %}">{% endblock %}

{% block contenido %}
<div class="wrap">

    <section class="herramientas">
        <p class="resumen">
            <b>{{ total }}</b>
            {% if q %}resultado{{ total|pluralize }}{% else %}empresa{{ total|pluralize }} registrada{{ total|pluralize }}{% endif %}
        </p>
        <form class="buscador" method="get">
            <input type="search" name="q" value="{{ q }}" placeholder="Buscar por nombre, NIT o ciudad" aria-label="Buscar empresas">
            <button class="btn btn-primary" type="submit">Buscar</button>
            {% if q %}<a href="{% url 'admin_empresas' %}" class="btn btn-outline">Limpiar</a>{% endif %}
        </form>
    </section>

    {% for m in messages %}
        <div class="msg {{ m.tags }}" role="status">{{ m }}</div>
    {% endfor %}

    <section class="panel tabla-panel">
        <div class="tabla-wrap">
            <table class="tabla">
                <thead>
                    <tr>
                        <th>Empresa</th><th>NIT</th><th>Ubicación</th><th>Representante</th>
                        <th class="num">Ofertas</th><th></th>
                    </tr>
                </thead>
                <tbody>
                    {% for e in pagina %}
                    <tr>
                        <td>
                            <div class="celda-emp">
                                <div class="av">{{ e.nombre_comercial|slice:":2"|upper }}</div>
                                <div class="info"><b>{{ e.nombre_comercial }}</b><span>{{ e.razon_social }}</span></div>
                            </div>
                        </td>
                        <td>{{ e.nit }}</td>
                        <td>{{ e.ciudad }}<small>{{ e.departamento }}</small></td>
                        <td>
                            {% for r in e.representantes.all %}{{ r.usuario.primer_nombre }} {{ r.usuario.primer_apellido }}{% if not forloop.last %}, {% endif %}{% empty %}<span class="sin">Sin representante</span>{% endfor %}
                        </td>
                        <td class="num">{{ e.n_ofertas }}</td>
                        <td>
                            <div class="acciones">
                                <a href="{% url 'admin_empresa_detalle' e.id %}" class="btn btn-outline btn-sm">Ver datos</a>
                                <button type="button" class="btn btn-outline btn-sm btn-aviso" data-eliminar
                                        data-url="{% url 'admin_empresa_eliminar' e.id %}" data-nombre="{{ e.nombre_comercial }}"
                                        data-ofertas="{{ e.n_ofertas }}" data-postulaciones="{{ e.n_postulaciones }}">Eliminar</button>
                            </div>
                        </td>
                    </tr>
                    {% empty %}
                    <tr><td colspan="6" class="vacio-tabla">{% if q %}No hay empresas que coincidan con la búsqueda.{% else %}Aún no hay empresas registradas.{% endif %}</td></tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>

        {% if pagina.paginator.num_pages > 1 %}
        <div class="paginacion">
            {% if pagina.has_previous %}<a class="btn btn-outline btn-sm" href="?{{ qs }}{% if qs %}&{% endif %}page={{ pagina.previous_page_number }}">Anterior</a>{% endif %}
            <span>Página {{ pagina.number }} de {{ pagina.paginator.num_pages }}</span>
            {% if pagina.has_next %}<a class="btn btn-outline btn-sm" href="?{{ qs }}{% if qs %}&{% endif %}page={{ pagina.next_page_number }}">Siguiente</a>{% endif %}
        </div>
        {% endif %}
    </section>
</div>

<dialog id="modal-eliminar" class="modal">
    <form method="post" id="form-eliminar">
        {% csrf_token %}
        <h2 id="eliminar-titulo"></h2>
        <p id="eliminar-texto"></p>
        <div class="modal-acc">
            <button type="button" class="btn btn-outline" id="eliminar-cancelar">Cancelar</button>
            <button type="submit" class="btn btn-peligro">Sí, eliminar</button>
        </div>
    </form>
</dialog>
{% endblock %}

{% block js %}
<script>
    var modal = document.getElementById('modal-eliminar');
    var form = document.getElementById('form-eliminar');
    function pl(n, uno, varios) { return n + ' ' + (Number(n) === 1 ? uno : varios); }

    document.querySelectorAll('[data-eliminar]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            form.action = btn.dataset.url;
            document.getElementById('eliminar-titulo').textContent = '¿Eliminar ' + btn.dataset.nombre + '?';
            document.getElementById('eliminar-texto').textContent =
                'Se eliminará de forma permanente junto con sus ' + pl(btn.dataset.ofertas, 'oferta', 'ofertas') +
                ' y ' + pl(btn.dataset.postulaciones, 'postulación', 'postulaciones') +
                '. Las cuentas de sus representantes no se eliminan. Esta acción no se puede deshacer.';
            modal.showModal();
        });
    });
    document.getElementById('eliminar-cancelar').addEventListener('click', function () { modal.close(); });
    modal.addEventListener('click', function (e) { if (e.target === modal) modal.close(); });
</script>
{% endblock %}
````

### `ObrasAIR/usuarios/templates/usuarios/admin/empresa_detalle.html`

````text
{% extends 'usuarios/admin/base_admin.html' %}
{% load static %}

{% block titulo %}{{ empresa.nombre_comercial }}{% endblock %}
{% block banda_titulo %}{{ empresa.nombre_comercial }}{% endblock %}
{% block banda_texto %}Datos registrados por la empresa.{% endblock %}
{% block css %}<link rel="stylesheet" href="{% static 'usuarios/gestion.css' %}">{% endblock %}

{% block contenido %}
<div class="wrap">
    <div class="detalle">

        <section class="panel">
            <div class="panel-cab">
                <div><h2>Datos de la empresa</h2><p>Solo consulta: los modifica su representante</p></div>
                <a href="{% url 'admin_empresas' %}" class="ver">Volver al listado</a>
            </div>
            <dl class="datos">
                <div><dt>Nombre comercial</dt><dd>{{ empresa.nombre_comercial }}</dd></div>
                <div><dt>NIT</dt><dd>{{ empresa.nit }}</dd></div>
                <div class="completo"><dt>Razón social</dt><dd>{{ empresa.razon_social }}</dd></div>
                <div><dt>Departamento</dt><dd>{{ empresa.departamento }}</dd></div>
                <div><dt>Ciudad</dt><dd>{{ empresa.ciudad }}</dd></div>
                <div><dt>Teléfono</dt><dd>{{ empresa.telefono }}</dd></div>
                <div><dt>Correo</dt><dd>{{ empresa.email }}</dd></div>
                <div class="completo"><dt>Dirección</dt><dd>{{ empresa.direccion }}</dd></div>
                <div><dt>Estado</dt><dd>{% if empresa.activa %}<span class="estado on">Activa</span>{% else %}<span class="estado off">Inactiva</span>{% endif %}</dd></div>
            </dl>
        </section>

        <div class="col">
            <section class="panel">
                <div class="panel-cab"><div><h2>Representantes</h2><p>Cuentas vinculadas a la empresa</p></div></div>
                {% for r in representantes %}
                <div class="fila">
                    <div class="av redondo">{{ r.usuario.primer_nombre|slice:":1" }}{{ r.usuario.primer_apellido|slice:":1" }}</div>
                    <div class="info">
                        <b>{{ r.usuario.primer_nombre }} {{ r.usuario.primer_apellido }}</b>
                        <span>{{ r.cargo }}</span>
                        <span>{{ r.usuario.email }}</span>
                    </div>
                </div>
                {% empty %}
                <p class="vacio">Esta empresa no tiene representantes.</p>
                {% endfor %}
            </section>

            <section class="panel">
                <div class="panel-cab"><div><h2>Actividad</h2><p>Resumen de la empresa</p></div></div>
                <div class="dato"><span>Ofertas publicadas</span><b>{{ n_ofertas }}</b></div>
                <div class="dato"><span>Postulaciones recibidas</span><b>{{ n_postulaciones }}</b></div>
            </section>

            <button type="button" class="btn btn-outline btn-aviso btn-eliminar-empresa" id="btn-eliminar">Eliminar empresa</button>
        </div>
    </div>

    <section class="panel tabla-panel">
        <div class="panel-cab"><div><h2>Ofertas publicadas</h2><p>Del más reciente al más antiguo</p></div></div>
        <div class="tabla-wrap">
            <table class="tabla tabla-corta">
                <thead>
                    <tr><th>Oferta</th><th>Jornada</th><th>Contrato</th><th>Publicada</th><th class="num">Postulaciones</th><th>Estado</th></tr>
                </thead>
                <tbody>
                    {% for o in ofertas %}
                    <tr>
                        <td><b>{{ o.nombre }}</b><small>${{ o.salario|floatformat:"0g" }} / mes</small></td>
                        <td>{{ o.get_jornada_display }}</td>
                        <td>{{ o.get_tipo_contrato_display }}</td>
                        <td>{{ o.fecha_creacion|date:"j M Y" }}</td>
                        <td class="num">{{ o.n_post }}</td>
                        <td>{% if o.activa %}<span class="estado on">Activa</span>{% else %}<span class="estado off">Inactiva</span>{% endif %}</td>
                    </tr>
                    {% empty %}
                    <tr><td colspan="6" class="vacio-tabla">Esta empresa aún no ha publicado ofertas.</td></tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </section>
</div>

<dialog id="modal-eliminar" class="modal">
    <form method="post" action="{% url 'admin_empresa_eliminar' empresa.id %}">
        {% csrf_token %}
        <h2>¿Eliminar {{ empresa.nombre_comercial }}?</h2>
        <p>Se eliminará de forma permanente junto con sus {{ n_ofertas }} oferta{{ n_ofertas|pluralize }} y {{ n_postulaciones }} postulación{{ n_postulaciones|pluralize:"es" }}. Las cuentas de sus representantes no se eliminan. Esta acción no se puede deshacer.</p>
        <div class="modal-acc">
            <button type="button" class="btn btn-outline" id="eliminar-cancelar">Cancelar</button>
            <button type="submit" class="btn btn-peligro">Sí, eliminar</button>
        </div>
    </form>
</dialog>
{% endblock %}

{% block js %}
<script>
    var modal = document.getElementById('modal-eliminar');
    document.getElementById('btn-eliminar').addEventListener('click', function () { modal.showModal(); });
    document.getElementById('eliminar-cancelar').addEventListener('click', function () { modal.close(); });
    modal.addEventListener('click', function (e) { if (e.target === modal) modal.close(); });
</script>
{% endblock %}
````

### `ObrasAIR/usuarios/templates/usuarios/admin/usuarios.html`

````text
{% extends 'usuarios/admin/base_admin.html' %}
{% load static %}

{% block titulo %}Gestionar usuarios{% endblock %}
{% block banda_titulo %}Gestionar usuarios{% endblock %}
{% block banda_texto %}Activa o inactiva cuentas, cambia roles y genera reportes en PDF.{% endblock %}
{% block css %}<link rel="stylesheet" href="{% static 'usuarios/gestion.css' %}">{% endblock %}

{% block contenido %}
<div class="wrap">

    <section class="filtros">
        <div class="filtros-cab">
            <p class="resumen">
                <b>{{ total }}</b>
                usuario{{ total|pluralize }}{% if hay_filtros %} con estos filtros{% endif %}
            </p>
            <div class="filtros-acc">
                <a href="{% url 'admin_usuarios' %}" class="btn btn-outline">Limpiar filtros</a>
                <a href="{% url 'admin_usuarios_pdf' %}{% if qs %}?{{ qs }}{% endif %}" class="btn btn-primary btn-pdf" target="_blank" rel="noopener">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 13h6M9 17h6"/></svg>
                    Generar reporte PDF
                </a>
            </div>
        </div>

        <form class="filtros-form" id="form-filtros" method="get">
            <div class="field">
                <label for="q">Buscar</label>
                <input id="q" name="q" type="search" value="{{ f.q }}" placeholder="Nombre, correo o documento">
            </div>
            <div class="field">
                <label for="estado">Estado</label>
                <select id="estado" name="estado" data-autoenvio>
                    <option value="" {% if not f.estado %}selected{% endif %}>Todos</option>
                    <option value="activos" {% if f.estado == 'activos' %}selected{% endif %}>Activos</option>
                    <option value="inactivos" {% if f.estado == 'inactivos' %}selected{% endif %}>Inactivos</option>
                </select>
            </div>
            <div class="field">
                <label for="rol">Rol</label>
                <select id="rol" name="rol" data-autoenvio>
                    <option value="" {% if not f.rol %}selected{% endif %}>Todos</option>
                    {% for valor, etiqueta in roles %}
                    <option value="{{ valor }}" {% if f.rol == valor %}selected{% endif %}>{{ etiqueta }}</option>
                    {% endfor %}
                </select>
            </div>
            <div class="field">
                <label for="empresa">Empresa</label>
                <select id="empresa" name="empresa" data-autoenvio>
                    <option value="" {% if not f.empresa %}selected{% endif %}>Todas</option>
                    {% for e in empresas %}
                    <option value="{{ e.id }}" {% if f.empresa == e.id|stringformat:"s" %}selected{% endif %}>{{ e.nombre_comercial }} ({{ e.n_rep }})</option>
                    {% endfor %}
                </select>
            </div>
            <button class="btn btn-primary btn-buscar" type="submit">Buscar</button>
        </form>
    </section>

    {% for m in messages %}
        <div class="msg {{ m.tags }}" role="status">{{ m }}</div>
    {% endfor %}

    <section class="panel tabla-panel">
        <div class="tabla-wrap">
            <table class="tabla tabla-usuarios">
                <thead>
                    <tr>
                        <th>Usuario</th><th>Documento</th><th>Rol</th><th>Empresa</th><th>Estado</th><th></th>
                    </tr>
                </thead>
                <tbody>
                    {% for u in pagina %}
                    <tr>
                        <td>
                            <div class="celda-emp">
                                <div class="av redondo">{{ u.primer_nombre|slice:":1" }}{{ u.primer_apellido|slice:":1" }}</div>
                                <div class="info"><b>{{ u.get_full_name }}</b><span>{{ u.email }}</span></div>
                            </div>
                        </td>
                        <td>{{ u.numero_documento }}<small>{{ u.get_tipo_documento_display }}</small></td>
                        <td><span class="rol-tag rol-{{ u.rol.tipo_rol|slugify }}">{{ u.rol.tipo_rol }}</span></td>
                        <td>
                            {% for nombre in u.nombres_empresas %}{{ nombre }}{% if not forloop.last %}, {% endif %}{% empty %}<span class="sin">Sin empresa</span>{% endfor %}
                        </td>
                        <td>{% if u.is_active %}<span class="estado on">Activo</span>{% else %}<span class="estado off">Inactivo</span>{% endif %}</td>
                        <td>
                            {% if u.pk == request.user.pk %}
                            <div class="acciones"><span class="sin">Tu cuenta</span></div>
                            {% else %}
                            <div class="acciones">
                                <button type="button" class="btn btn-outline btn-sm" data-cambiar-rol
                                        data-url="{% url 'admin_usuario_rol' u.pk %}" data-nombre="{{ u.get_full_name }}"
                                        data-actual="{{ u.rol.tipo_rol }}">Cambiar rol</button>
                                {% if u.is_active %}
                                <button type="button" class="btn btn-outline btn-sm btn-aviso" data-cambiar-estado
                                        data-url="{% url 'admin_usuario_estado' u.pk %}" data-nombre="{{ u.get_full_name }}"
                                        data-accion="inactivar">Inactivar</button>
                                {% else %}
                                <button type="button" class="btn btn-outline btn-sm" data-cambiar-estado
                                        data-url="{% url 'admin_usuario_estado' u.pk %}" data-nombre="{{ u.get_full_name }}"
                                        data-accion="activar">Activar</button>
                                {% endif %}
                            </div>
                            {% endif %}
                        </td>
                    </tr>
                    {% empty %}
                    <tr><td colspan="6" class="vacio-tabla">{% if hay_filtros %}No hay usuarios que coincidan con los filtros. Prueba con otros o límpialos.{% else %}Aún no hay usuarios registrados.{% endif %}</td></tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>

        {% if pagina.paginator.num_pages > 1 %}
        <div class="paginacion">
            {% if pagina.has_previous %}<a class="btn btn-outline btn-sm" href="?{{ qs }}{% if qs %}&{% endif %}page={{ pagina.previous_page_number }}">Anterior</a>{% endif %}
            <span>Página {{ pagina.number }} de {{ pagina.paginator.num_pages }}</span>
            {% if pagina.has_next %}<a class="btn btn-outline btn-sm" href="?{{ qs }}{% if qs %}&{% endif %}page={{ pagina.next_page_number }}">Siguiente</a>{% endif %}
        </div>
        {% endif %}
    </section>
</div>

<dialog id="modal-rol" class="modal">
    <form method="post" id="form-rol">
        {% csrf_token %}
        <input type="hidden" name="next" value="{{ request.get_full_path }}">
        <h2 id="rol-titulo"></h2>
        <p>Elige el nuevo rol. Los permisos de la cuenta cambian de inmediato.</p>
        <div class="campo-modal">
            <label for="rol-nuevo">Rol</label>
            <select id="rol-nuevo" name="rol">
                {% for valor, etiqueta in roles %}
                <option value="{{ valor }}">{{ etiqueta }}</option>
                {% endfor %}
            </select>
        </div>
        <div class="modal-acc">
            <button type="button" class="btn btn-outline" id="rol-cancelar">Cancelar</button>
            <button type="submit" class="btn btn-primary">Guardar rol</button>
        </div>
    </form>
</dialog>

<dialog id="modal-estado" class="modal">
    <form method="post" id="form-estado">
        {% csrf_token %}
        <input type="hidden" name="next" value="{{ request.get_full_path }}">
        <h2 id="estado-titulo"></h2>
        <p id="estado-texto"></p>
        <div class="modal-acc">
            <button type="button" class="btn btn-outline" id="estado-cancelar">Cancelar</button>
            <button type="submit" class="btn" id="estado-confirmar"></button>
        </div>
    </form>
</dialog>
{% endblock %}

{% block js %}
<script>
    var modalRol = document.getElementById('modal-rol');
    var formRol = document.getElementById('form-rol');
    var modalEstado = document.getElementById('modal-estado');
    var formEstado = document.getElementById('form-estado');
    var confirmar = document.getElementById('estado-confirmar');

    /* Los filtros de lista se aplican al cambiarlos */
    document.querySelectorAll('[data-autoenvio]').forEach(function (s) {
        s.addEventListener('change', function () { s.form.submit(); });
    });

    document.querySelectorAll('[data-cambiar-rol]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            formRol.action = btn.dataset.url;
            document.getElementById('rol-titulo').textContent = 'Cambiar el rol de ' + btn.dataset.nombre;
            document.getElementById('rol-nuevo').value = btn.dataset.actual;
            modalRol.showModal();
        });
    });

    document.querySelectorAll('[data-cambiar-estado]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            var inactivar = btn.dataset.accion === 'inactivar';
            formEstado.action = btn.dataset.url;
            document.getElementById('estado-titulo').textContent = (inactivar ? '¿Inactivar a ' : '¿Activar a ') + btn.dataset.nombre + '?';
            document.getElementById('estado-texto').textContent = inactivar
                ? 'No podrá iniciar sesión mientras esté inactivo. Puedes activarlo de nuevo cuando quieras.'
                : 'Podrá volver a iniciar sesión con su correo y su contraseña.';
            confirmar.textContent = inactivar ? 'Sí, inactivar' : 'Sí, activar';
            confirmar.className = 'btn ' + (inactivar ? 'btn-peligro' : 'btn-primary');
            modalEstado.showModal();
        });
    });

    document.getElementById('rol-cancelar').addEventListener('click', function () { modalRol.close(); });
    document.getElementById('estado-cancelar').addEventListener('click', function () { modalEstado.close(); });
    [modalRol, modalEstado].forEach(function (m) {
        m.addEventListener('click', function (e) { if (e.target === m) m.close(); });
    });
</script>
{% endblock %}
````

### `ObrasAIR/usuarios/templates/usuarios/aspirante/base_aspirante.html`

````text
{% load static %}
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block titulo %}Mi panel{% endblock %} | ObrasAIR</title>
    <link rel="stylesheet" href="{% static 'usuarios/index_style.css' %}">
    <link rel="stylesheet" href="{% static 'usuarios/admin.css' %}">
    <link rel="stylesheet" href="{% static 'usuarios/aspirante.css' %}">
    {% block css %}{% endblock %}
</head>
<body>

<nav>
    <div class="wrap">
        <a href="{% url 'aspirante_index' %}" class="logo">
            <img src="{% static 'usuarios/img/logo.png' %}" alt="" class="logo-img"><span>ObrasAIR</span>
            <em class="insignia">Aspirante</em>
        </a>

        {# Los enlaces con almohadilla son temporales: se cambian por su ruta cuando existan las demás páginas #}
        <div class="nav-links">
            <a href="{% url 'aspirante_index' %}" class="{% if request.resolver_match.url_name == 'aspirante_index' %}activo{% endif %}">Inicio</a>
            <a href="{% url 'aspirante_ofertas' %}" class="{% if request.resolver_match.url_name == 'aspirante_ofertas' %}activo{% endif %}">Ofertas de empleo</a>
            <a href="#">Postulaciones</a>
            <a href="{% url 'aspirante_perfil' %}" class="{% if request.resolver_match.url_name == 'aspirante_perfil' %}activo{% endif %}">Mi perfil</a>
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

### `ObrasAIR/usuarios/templates/usuarios/aspirante/index.html`

````text
{% extends 'usuarios/aspirante/base_aspirante.html' %}

{% block titulo %}Inicio{% endblock %}
{% block banda_titulo %}Hola, {{ user.primer_nombre }}{% endblock %}
{% block banda_texto %}Encuentra tu próxima oportunidad y sigue el estado de tus postulaciones.{% endblock %}

{% block contenido %}
<div class="wrap">

    <section class="kpis">
        <div class="kpi">
            <div class="kpi-ico"><svg viewBox="0 0 24 24"><path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 14l2 2 4-4"/></svg></div>
            <div><b>{{ total_postulaciones }}</b><span>Mis postulaciones</span></div>
        </div>
        <div class="kpi">
            <div class="kpi-ico"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg></div>
            <div><b>{{ en_proceso }}</b><span>En proceso</span></div>
        </div>
        <div class="kpi">
            <div class="kpi-ico"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M8 12.5l3 3 5-6"/></svg></div>
            <div><b>{{ contratado }}</b><span>Contratado</span></div>
        </div>
        <div class="kpi">
            <div class="kpi-ico"><svg viewBox="0 0 24 24"><rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a2 2 0 012-2h2a2 2 0 012 2v2M3 13h18"/></svg></div>
            <div><b>{{ ofertas_disponibles }}</b><span>Ofertas disponibles</span></div>
        </div>
    </section>

    {% for m in messages %}
        <div class="msg {{ m.tags }}" role="status">{{ m }}</div>
    {% endfor %}

    {% if not tiene_hoja_vida %}
        <div class="msg">Aún no has subido tu hoja de vida. <a href="{% url 'aspirante_perfil' %}">Súbela en tu perfil</a> para que las empresas puedan revisar tus postulaciones.</div>
    {% endif %}

    {% if solicitud_pendiente %}
        <div class="msg">Tu solicitud para vincularte a <b>{{ solicitud_pendiente.empresa.nombre_comercial }}</b> está pendiente de aprobación.</div>
    {% else %}
        <div class="msg">¿Trabajas en una empresa registrada? <a href="{% url 'aspirante_vincular_empresa' %}">Solicita vincularte</a>.</div>
    {% endif %}

    <div class="cuerpo">

        <div class="col">
            <section class="panel">
                <div class="panel-cab">
                    <div><h2>Mis postulaciones</h2><p>Estado de tus aplicaciones recientes</p></div>
                    <a href="#" class="ver">Ver todas</a>
                </div>
                {% for p in mis_postulaciones %}
                <div class="fila">
                    <div class="av">{{ p.oferta.empresa.nombre_comercial|slice:":2"|upper }}</div>
                    <div class="info">
                        <b>{{ p.oferta.nombre }}</b>
                        <span>{{ p.oferta.empresa.nombre_comercial }}</span>
                    </div>
                    <div class="der">
                        <span class="estado {% if p.estado == 'contratado' %}ok{% elif p.estado == 'rechazada' or p.estado == 'retirada' %}off{% else %}on{% endif %}">{{ p.get_estado_display }}</span>
                        <span class="fecha-fila">{{ p.fecha_postulacion|date:"j M Y" }}</span>
                    </div>
                </div>
                {% empty %}
                <p class="vacio">Aún no te has postulado a ninguna oferta. Empieza por las recientes.</p>
                {% endfor %}
            </section>

            <section class="panel">
                <div class="panel-cab">
                    <div><h2>Ofertas recientes</h2><p>Oportunidades a las que aún no te postulas</p></div>
                    <a href="{% url 'inicio' %}#ofertas" class="ver">Ver todas</a>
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
                        <form method="post" action="{% url 'postular' o.id %}">
                            {% csrf_token %}
                            <input type="hidden" name="next" value="{{ request.get_full_path }}">
                            <button type="submit" class="btn btn-primary btn-sm">Postularme</button>
                        </form>
                    </div>
                </div>
                {% empty %}
                <p class="vacio">No hay ofertas nuevas por ahora. Vuelve pronto.</p>
                {% endfor %}
            </section>
        </div>

        <div class="col">
            <section class="panel barras">
                <div class="panel-cab">
                    <div><h2>Estado de tus postulaciones</h2><p>Distribución actual</p></div>
                </div>
                {% for e in por_estado %}
                <div class="barra">
                    <div class="barra-top"><span>{{ e.nombre }}</span><b>{{ e.total }}</b></div>
                    <div class="pista"><i style="width: {{ e.pct }}%"></i></div>
                </div>
                {% empty %}
                <p class="vacio">Cuando te postules, verás aquí cómo avanza cada proceso.</p>
                {% endfor %}
            </section>

            <section class="panel">
                <div class="panel-cab">
                    <div><h2>Mi perfil</h2><p>Tus datos de contacto</p></div>
                </div>
                <div class="dato"><span>Nombre</span><b>{{ user.get_full_name }}</b></div>
                <div class="dato"><span>Correo</span><b>{{ user.email }}</b></div>
                <div class="dato"><span>Teléfono</span><b>{{ user.telefono }}</b></div>
                <a href="{% url 'aspirante_perfil' %}" class="btn btn-outline accion">Ver mi perfil</a>
            </section>
        </div>

    </div>
</div>
{% endblock %}
````

### `ObrasAIR/usuarios/templates/usuarios/aspirante/perfil.html`

````text
{% extends 'usuarios/aspirante/base_aspirante.html' %}
{% load static %}

{% block titulo %}Mi perfil{% endblock %}
{% block banda_titulo %}Mi perfil{% endblock %}
{% block banda_texto %}Mantén tus datos y tu hoja de vida al día para que las empresas te encuentren.{% endblock %}
{% block css %}<link rel="stylesheet" href="{% static 'usuarios/perfil.css' %}">{% endblock %}

{% block contenido %}
<div class="wrap">
    <div class="perfil-form{% if form.errors %} editando{% endif %}" id="perfil-raiz" data-editando="{{ form.errors|yesno:'true,false' }}">

        <section class="perfil-card">
            <div class="perfil-avatar">{{ user.primer_nombre|slice:":1" }}{{ user.primer_apellido|slice:":1" }}</div>
            <div class="perfil-id">
                <h2>{{ user.get_full_name }}</h2>
                <div class="chips-perfil">
                    <span class="chip rol">{{ user.rol.tipo_rol }}</span>
                    {% if user.is_active %}<span class="chip on">Activo</span>{% else %}<span class="chip off">Inactivo</span>{% endif %}
                    {% if hoja_vida %}<span class="chip on">Hoja de vida cargada</span>{% else %}<span class="chip off">Hoja de vida pendiente</span>{% endif %}
                </div>
                <p class="perfil-doc">{{ user.get_tipo_documento_display }} {{ user.numero_documento }}</p>
            </div>

            <div class="perfil-acc acc-ver">
                <button type="button" class="btn btn-primary" id="btn-editar">Editar perfil</button>
                <button type="button" class="btn btn-outline" id="btn-eliminar">Eliminar cuenta</button>
            </div>
            <div class="perfil-acc acc-edit">
                <button type="button" class="btn btn-outline" id="btn-cancelar">Cancelar</button>
                <button type="submit" form="form-perfil" class="btn btn-primary">Guardar cambios</button>
            </div>
        </section>

        {% for m in messages %}
            <div class="msg {{ m.tags }}" role="status">{{ m }}</div>
        {% endfor %}

        {% if not hoja_vida %}
            <div class="msg">Tu perfil está incompleto: sube tu hoja de vida en PDF para que las empresas puedan revisar tus postulaciones.</div>
        {% endif %}

        <div class="perfil-cuerpo">

            <form method="post" id="form-perfil" class="panel">
                {% csrf_token %}
                <div class="panel-cab">
                    <div><h2>Datos personales</h2><p>Puedes editarlos con el botón Editar perfil</p></div>
                </div>
                {% if form.errors %}
                    <div class="msg error" role="alert" style="margin: 0 24px 6px">Revisa los campos marcados e inténtalo de nuevo.</div>
                {% endif %}
                <div class="campos">
                    {% for campo in form %}
                    <div class="campo{% if campo.name == 'email' or campo.name == 'direccion' %} completo{% endif %}{% if campo.errors %} con-error{% endif %}">
                        <label for="{{ campo.id_for_label }}">{{ campo.label }}</label>
                        {{ campo }}
                        {% for e in campo.errors %}<span class="error">{{ e }}</span>{% endfor %}
                    </div>
                    {% endfor %}
                </div>
            </form>

            <div class="col">
                <section class="panel">
                    <div class="panel-cab">
                        <div><h2>Hoja de vida</h2><p>Un archivo PDF de hasta 5 MB</p></div>
                    </div>
                    <div class="hv">
                        {% if hoja_vida %}
                        <div class="hv-archivo">
                            <div class="hv-ico"><svg viewBox="0 0 24 24"><path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 13h6M9 17h6"/></svg></div>
                            <div class="info">
                                <b>{{ hoja_vida.nombre_archivo }}</b>
                                <span>Subida el {{ hoja_vida.fecha_subida|date:"j M Y" }}</span>
                            </div>
                        </div>
                        <div class="hv-acc">
                            <a href="{% url 'aspirante_hoja_vida_ver' %}" target="_blank" rel="noopener" class="btn btn-outline btn-sm">Ver archivo</a>
                            <button type="button" class="btn btn-outline btn-sm btn-aviso" id="btn-hv-eliminar">Eliminar</button>
                        </div>
                        {% else %}
                        <p class="hv-vacia">Aún no has subido tu hoja de vida. Las empresas la necesitan para revisar tus postulaciones.</p>
                        {% endif %}

                        <form method="post" enctype="multipart/form-data" action="{% url 'aspirante_hoja_vida_subir' %}" class="hv-form">
                            {% csrf_token %}
                            <label class="subir" for="archivo-hv">
                                <svg viewBox="0 0 24 24"><path d="M12 16V4M7 9l5-5 5 5M5 20h14"/></svg>
                                <span id="subir-texto">{% if hoja_vida %}Reemplazar con otro PDF{% else %}Selecciona tu PDF{% endif %}</span>
                                <input type="file" name="archivo" id="archivo-hv" accept="application/pdf,.pdf" required>
                            </label>
                            <span class="hv-error" id="hv-error" role="alert"></span>
                            <button type="submit" class="btn btn-primary" id="btn-hv-subir" disabled>{% if hoja_vida %}Reemplazar hoja de vida{% else %}Subir hoja de vida{% endif %}</button>
                        </form>
                    </div>
                </section>

                <section class="panel">
                    <div class="panel-cab">
                        <div><h2>Datos de la cuenta</h2><p>No se pueden modificar</p></div>
                    </div>
                    <div class="dato"><span>Rol</span><b>{{ user.rol.tipo_rol }}</b></div>
                    <div class="dato"><span>Tipo de documento</span><b>{{ user.get_tipo_documento_display }}</b></div>
                    <div class="dato"><span>Número de documento</span><b>{{ user.numero_documento }}</b></div>
                </section>
            </div>
        </div>
    </div>
</div>

<dialog id="modal-eliminar" class="modal">
    <form method="post" action="{% url 'aspirante_eliminar_cuenta' %}">
        {% csrf_token %}
        <h2>¿Eliminar tu cuenta?</h2>
        <p>Se eliminarán tu cuenta, tu hoja de vida y tus postulaciones de forma permanente. No podrás recuperarlas.</p>
        <div class="modal-acc">
            <button type="button" class="btn btn-outline" data-cerrar="modal-eliminar">Cancelar</button>
            <button type="submit" class="btn btn-peligro">Sí, eliminar</button>
        </div>
    </form>
</dialog>

{% if hoja_vida %}
<dialog id="modal-hv" class="modal">
    <form method="post" action="{% url 'aspirante_hoja_vida_eliminar' %}">
        {% csrf_token %}
        <h2>¿Eliminar tu hoja de vida?</h2>
        <p>Las empresas dejarán de poder revisarla hasta que subas una nueva.</p>
        <div class="modal-acc">
            <button type="button" class="btn btn-outline" data-cerrar="modal-hv">Cancelar</button>
            <button type="submit" class="btn btn-peligro">Sí, eliminar</button>
        </div>
    </form>
</dialog>
{% endif %}
{% endblock %}

{% block js %}
<script>
    var raiz = document.getElementById('perfil-raiz');
    var form = document.getElementById('form-perfil');

    function modoEdicion(activo) {
        raiz.classList.toggle('editando', activo);
        form.querySelectorAll('.campo input').forEach(function (i) { i.readOnly = !activo; });
        if (activo) form.querySelector('.campo input').focus();
    }
    document.getElementById('btn-editar').addEventListener('click', function () { modoEdicion(true); });
    document.getElementById('btn-cancelar').addEventListener('click', function () { window.location.assign(window.location.pathname); });
    modoEdicion(raiz.dataset.editando === 'true');

    /* Ventanas de confirmación */
    document.getElementById('btn-eliminar').addEventListener('click', function () { document.getElementById('modal-eliminar').showModal(); });
    var btnHv = document.getElementById('btn-hv-eliminar');
    if (btnHv) btnHv.addEventListener('click', function () { document.getElementById('modal-hv').showModal(); });
    document.querySelectorAll('[data-cerrar]').forEach(function (b) {
        b.addEventListener('click', function () { document.getElementById(b.dataset.cerrar).close(); });
    });
    document.querySelectorAll('dialog.modal').forEach(function (d) {
        d.addEventListener('click', function (e) { if (e.target === d) d.close(); });
    });

    /* Selección del PDF: valida tipo y tamaño antes de enviar */
    var input = document.getElementById('archivo-hv');
    var boton = document.getElementById('btn-hv-subir');
    var texto = document.getElementById('subir-texto');
    var error = document.getElementById('hv-error');
    var textoInicial = texto.textContent;

    input.addEventListener('change', function () {
        var f = input.files[0];
        error.textContent = '';
        boton.disabled = true;
        if (!f) { texto.textContent = textoInicial; return; }
        if (!/\.pdf$/i.test(f.name)) { error.textContent = 'El archivo debe ser un PDF.'; input.value = ''; texto.textContent = textoInicial; return; }
        if (f.size > 5 * 1024 * 1024) { error.textContent = 'El archivo supera los 5 MB.'; input.value = ''; texto.textContent = textoInicial; return; }
        texto.textContent = f.name;
        boton.disabled = false;
    });
</script>
{% endblock %}
````

### `ObrasAIR/usuarios/templates/usuarios/aspirante/vincular_empresa.html`

````text
{% extends 'usuarios/aspirante/base_aspirante.html' %}
{% load static %}

{% block titulo %}Vincularme a una empresa{% endblock %}
{% block banda_titulo %}Vincularme a una empresa{% endblock %}
{% block banda_texto %}Ingresa el NIT de la empresa para enviar tu solicitud al representante principal.{% endblock %}

{% block css %}
<link rel="stylesheet" href="{% static 'usuarios/perfil.css' %}">
<link rel="stylesheet" href="{% static 'usuarios/registro.css' %}">
{% endblock %}

{% block contenido %}
<div class="wrap">
    {% for m in messages %}
        <div class="msg {{ m.tags }}" role="status">{{ m }}</div>
    {% endfor %}

    {% if solicitud_pendiente %}
        <div class="msg">Ya tienes una solicitud pendiente para <b>{{ solicitud_pendiente.empresa.nombre_comercial }}</b>.</div>
    {% endif %}

    <section class="panel vinculo-card">
        <div class="panel-cab">
            <div><h2>Solicitar vinculación</h2><p>Si trabajas en una empresa ya registrada, pide que te vinculen como representante.</p></div>
        </div>
        <form method="post" class="vinculo-form">
            {% csrf_token %}
            <div class="grid-form">
                <div class="campo completo{% if form.nit.errors %} con-error{% endif %}">
                    <label for="{{ form.nit.id_for_label }}">{{ form.nit.label }}</label>
                    {{ form.nit }}
                    <span class="ayuda">Ingresa el NIT de la empresa a la que perteneces.</span>
                    <span id="nit-estado" class="nit-estado" role="status" aria-live="polite"></span>
                    {% for e in form.nit.errors %}<span class="error">{{ e }}</span>{% endfor %}
                </div>
                <div class="campo completo{% if form.cargo.errors %} con-error{% endif %}">
                    <label for="{{ form.cargo.id_for_label }}">{{ form.cargo.label }}</label>
                    {{ form.cargo }}
                    {% for e in form.cargo.errors %}<span class="error">{{ e }}</span>{% endfor %}
                </div>
            </div>
            <div class="vinculo-acc">
                <button type="submit" class="btn btn-primary">Enviar solicitud</button>
            </div>
        </form>
    </section>

    {% if solicitudes_previas %}
    <section class="panel vinculo-card">
        <div class="panel-cab">
            <div><h2>Solicitudes anteriores</h2><p>Tu historial reciente</p></div>
        </div>
        {% for s in solicitudes_previas %}
        <div class="dato">
            <span>{{ s.empresa.nombre_comercial }} · {{ s.fecha_solicitud|date:"j M Y" }}</span>
            <b>{{ s.get_estado_display }}</b>
        </div>
        {% endfor %}
    </section>
    {% endif %}
</div>
{% endblock %}

{% block js %}
<script>
    var nitInput = document.getElementById('id_nit');
    var estadoNit = document.getElementById('nit-estado');
    var temporizador = null;

    function comprobarNit() {
        var nit = (nitInput.value || '').trim();
        estadoNit.className = 'nit-estado';
        if (!/^\d{5,12}$/.test(nit)) {
            estadoNit.textContent = nit ? 'El NIT debe tener entre 5 y 12 dígitos.' : '';
            return;
        }
        estadoNit.className = 'nit-estado cargando';
        estadoNit.textContent = 'Comprobando NIT...';
        fetch('{% url "comprobar_nit" %}?nit=' + encodeURIComponent(nit))
            .then(function (r) { return r.json(); })
            .then(function (data) {
                if (!data.existe) {
                    estadoNit.className = 'nit-estado error';
                    estadoNit.textContent = 'No existe una empresa con este NIT.';
                } else if (!data.activa) {
                    estadoNit.className = 'nit-estado error';
                    estadoNit.textContent = 'La empresa está inactiva.';
                } else {
                    estadoNit.className = 'nit-estado ok';
                    estadoNit.textContent = '✓ ' + data.nombre;
                }
            })
            .catch(function () {
                estadoNit.className = 'nit-estado';
                estadoNit.textContent = '';
            });
    }

    if (nitInput) {
        nitInput.addEventListener('input', function () {
            clearTimeout(temporizador);
            temporizador = setTimeout(comprobarNit, 400);
        });
        nitInput.addEventListener('blur', comprobarNit);
    }
</script>
{% endblock %}
````

### `ObrasAIR/usuarios/templates/usuarios/empresa/base_empresa.html`

````text
{% load static %}
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block titulo %}Mi panel{% endblock %} | ObrasAIR</title>
    <link rel="stylesheet" href="{% static 'usuarios/index_style.css' %}">
    <link rel="stylesheet" href="{% static 'usuarios/admin.css' %}">
    <link rel="stylesheet" href="{% static 'usuarios/empresa.css' %}">
    {% block css %}{% endblock %}
</head>
<body>

<nav>
    <div class="wrap">
        <a href="{% url 'empresa_index' %}" class="logo">
            <img src="{% static 'usuarios/img/logo.png' %}" alt="" class="logo-img"><span>ObrasAIR</span>
            <em class="insignia">Empresa</em>
        </a>

        {# Los enlaces con almohadilla son temporales: se cambian por su ruta cuando existan las demás páginas #}
        <div class="nav-links">
            <a href="{% url 'empresa_index' %}" class="{% if request.resolver_match.url_name == 'empresa_index' %}activo{% endif %}">Inicio</a>
            <a href="#">Ofertas de empleo</a>
            <a href="#">Postulaciones</a>
            <a href="{% url 'empresa_gestion' %}" class="{% if request.resolver_match.url_name == 'empresa_gestion' %}activo{% endif %}">Gestión de la empresa{% if solicitudes_pendientes %}<span class="badge">{{ solicitudes_pendientes }}</span>{% endif %}</a>
            <a href="#">Mi perfil</a>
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

### `ObrasAIR/usuarios/templates/usuarios/empresa/index.html`

````text
{% extends 'usuarios/empresa/base_empresa.html' %}

{% block titulo %}Inicio{% endblock %}
{% block banda_titulo %}Hola, {{ user.primer_nombre }}{% endblock %}
{% block banda_texto %}{% if empresa %}Resumen de {{ empresa.nombre_comercial }}: tus ofertas y las postulaciones que recibes.{% else %}Resumen de tu empresa en ObrasAIR.{% endif %}{% endblock %}

{% block contenido %}
<div class="wrap">

    <section class="kpis">
        <div class="kpi">
            <div class="kpi-ico"><svg viewBox="0 0 24 24"><rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a2 2 0 012-2h2a2 2 0 012 2v2M3 13h18"/></svg></div>
            <div><b>{{ ofertas_activas }}</b><span>Ofertas activas</span></div>
        </div>
        <div class="kpi">
            <div class="kpi-ico"><svg viewBox="0 0 24 24"><path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 14l2 2 4-4"/></svg></div>
            <div><b>{{ total_postulaciones }}</b><span>Postulaciones recibidas</span></div>
        </div>
        <div class="kpi">
            <div class="kpi-ico"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg></div>
            <div><b>{{ por_revisar }}</b><span>Por revisar</span></div>
        </div>
        <div class="kpi">
            <div class="kpi-ico"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M8 12.5l3 3 5-6"/></svg></div>
            <div><b>{{ contratados }}</b><span>Contratados</span></div>
        </div>
    </section>

    {% for m in messages %}
        <div class="msg {{ m.tags }}" role="status">{{ m }}</div>
    {% endfor %}

    {% if not empresa %}
        <div class="msg">Tu cuenta aún no está vinculada a una empresa activa. Cuando lo esté, aquí verás sus ofertas y postulaciones.</div>
    {% endif %}

    {% if solicitudes_pendientes %}
        <div class="msg">Tienes {{ solicitudes_pendientes }} solicitud{{ solicitudes_pendientes|pluralize }} de vinculación pendiente{{ solicitudes_pendientes|pluralize }}. <a href="{% url 'empresa_gestion' %}">Revisar solicitudes</a></div>
    {% endif %}

    <div class="cuerpo">

        <div class="col">
            <section class="panel">
                <div class="panel-cab">
                    <div><h2>Postulaciones recientes</h2><p>Aspirantes que se postularon a tus ofertas</p></div>
                    <a href="#" class="ver">Ver todas</a>
                </div>
                {% for p in postulaciones_recientes %}
                <div class="fila">
                    <div class="av redondo">{{ p.usuario.primer_nombre|slice:":1" }}{{ p.usuario.primer_apellido|slice:":1" }}</div>
                    <div class="info">
                        <b>{{ p.usuario.primer_nombre }} {{ p.usuario.primer_apellido }}</b>
                        <span>Se postuló a {{ p.oferta.nombre }}</span>
                    </div>
                    <div class="der">
                        <span class="estado {% if p.estado == 'contratado' %}ok{% elif p.estado == 'rechazada' or p.estado == 'retirada' %}off{% else %}on{% endif %}">{{ p.get_estado_display }}</span>
                        <span class="fecha-fila">{{ p.fecha_postulacion|date:"j M Y" }}</span>
                    </div>
                </div>
                {% empty %}
                <p class="vacio">Aún no has recibido postulaciones.</p>
                {% endfor %}
            </section>

            <section class="panel">
                <div class="panel-cab">
                    <div><h2>Mis ofertas</h2><p>Las más recientes de tu empresa</p></div>
                    <a href="#" class="ver">Ver todas</a>
                </div>
                {% for o in mis_ofertas %}
                <div class="fila">
                    <div class="av">{{ o.nombre|slice:":2"|upper }}</div>
                    <div class="info">
                        <b>{{ o.nombre }}</b>
                        <span>Cierra el {{ o.fecha_cierre|date:"j M Y" }}</span>
                    </div>
                    <div class="der">
                        <b>{{ o.n_post }}</b>
                        {% if o.activa %}<span class="estado on">Activa</span>{% else %}<span class="estado off">Inactiva</span>{% endif %}
                    </div>
                </div>
                {% empty %}
                <p class="vacio">Aún no has publicado ofertas.</p>
                {% endfor %}
            </section>
        </div>

        <div class="col">
            <section class="panel">
                <div class="panel-cab">
                    <div><h2>Mi empresa</h2><p>Datos registrados</p></div>
                </div>
                {% if empresa %}
                <div class="dato"><span>Nombre comercial</span><b>{{ empresa.nombre_comercial }}</b></div>
                <div class="dato"><span>NIT</span><b>{{ empresa.nit }}</b></div>
                <div class="dato"><span>Ubicación</span><b>{{ empresa.ciudad }}, {{ empresa.departamento }}</b></div>
                <div class="dato"><span>Correo</span><b>{{ empresa.email }}</b></div>
                <a href="{% url 'empresa_gestion' %}" class="btn btn-outline accion">Gestionar empresa</a>
                {% else %}
                <p class="vacio">Sin empresa vinculada.</p>
                {% endif %}
            </section>

            <section class="panel barras">
                <div class="panel-cab">
                    <div><h2>Postulaciones por estado</h2><p>Distribución actual</p></div>
                </div>
                {% for e in por_estado %}
                <div class="barra">
                    <div class="barra-top"><span>{{ e.nombre }}</span><b>{{ e.total }}</b></div>
                    <div class="pista"><i style="width: {{ e.pct }}%"></i></div>
                </div>
                {% empty %}
                <p class="vacio">Cuando recibas postulaciones, verás aquí cómo avanzan.</p>
                {% endfor %}
            </section>
        </div>

    </div>
</div>
{% endblock %}
````

### `ObrasAIR/usuarios/templates/usuarios/empresa/gestion.html`

````text
{% extends 'usuarios/empresa/base_empresa.html' %}
{% load static %}

{% block titulo %}Gestión de la empresa{% endblock %}
{% block banda_titulo %}Gestión de la empresa{% endblock %}
{% block banda_texto %}{% if empresa %}Administra los datos de {{ empresa.nombre_comercial }} y las solicitudes de vinculación.{% else %}Administra la información de tu empresa.{% endif %}{% endblock %}

{% block css %}
<link rel="stylesheet" href="{% static 'usuarios/perfil.css' %}">
<link rel="stylesheet" href="{% static 'usuarios/registro.css' %}">
{% endblock %}

{% block contenido %}
<div class="wrap">
    {% for m in messages %}
        <div class="msg {{ m.tags }}" role="status">{{ m }}</div>
    {% endfor %}

    {% if not empresa %}
        <div class="msg">Tu cuenta no está vinculada a una empresa activa. Contacta a un administrador.</div>
    {% else %}

    {% if not puede_responder %}
        <div class="msg">Las solicitudes de vinculación las gestiona el representante principal de la empresa.</div>
    {% endif %}

    <div class="gestion-empresa{% if not puede_responder %} solo{% endif %}">

        {% if puede_responder %}
        <aside class="lateral-empresa">
            <section class="panel">
                <div class="panel-cab">
                    <div><h2>Solicitudes</h2><p>Personas que quieren vincularse</p></div>
                    <span class="contador">{{ total_pendientes }}</span>
                </div>
                <div class="lista-solicitudes">
                    {% for s in solicitudes %}
                    <div class="solicitud">
                        <div class="av redondo">{{ s.usuario.primer_nombre|slice:":1" }}{{ s.usuario.primer_apellido|slice:":1" }}</div>
                        <div class="info">
                            <b>{{ s.usuario.get_full_name }}</b>
                            <span>{{ s.cargo }}</span>
                            <small>{{ s.fecha_solicitud|date:"j M Y" }}</small>
                        </div>
                        <button type="button" class="btn btn-outline btn-sm" data-ver-solicitud="{{ s.pk }}">Ver datos</button>
                        <form method="post" action="{% url 'empresa_solicitud_responder' s.pk %}" class="respuesta">
                            {% csrf_token %}
                            <button type="submit" name="accion" value="aprobar" class="btn btn-primary btn-sm">Aprobar</button>
                            <button type="submit" name="accion" value="rechazar" class="btn btn-peligro btn-sm">Rechazar</button>
                        </form>
                    </div>
                    {% empty %}
                    <p class="vacio">No hay solicitudes pendientes.</p>
                    {% endfor %}
                </div>
            </section>
        </aside>
        {% endif %}

        <section class="principal-empresa">
            <section class="panel">
                <div class="panel-cab">
                    <div><h2>Datos de la empresa</h2><p>Información visible para los aspirantes</p></div>
                    <span class="estado {% if empresa.activa %}on{% else %}off{% endif %}">{% if empresa.activa %}Activa{% else %}Inactiva{% endif %}</span>
                </div>
                <div class="dato"><span>NIT</span><b>{{ empresa.nit }}</b></div>

                <form method="post" class="empresa-form">
                    {% csrf_token %}
                    <div class="grid-form">
                        {% for campo in form %}
                        <div class="campo{% if campo.name in form.completos %} completo{% endif %}{% if campo.errors %} con-error{% endif %}">
                            <label for="{{ campo.id_for_label }}">{{ campo.label }}</label>
                            {{ campo }}
                            {% for e in campo.errors %}<span class="error">{{ e }}</span>{% endfor %}
                        </div>
                        {% endfor %}
                    </div>
                    <div class="empresa-acc">
                        <button type="submit" class="btn btn-primary">Guardar cambios</button>
                    </div>
                </form>
            </section>
        </section>

    </div>

    {% for s in solicitudes %}
    <dialog id="sol-{{ s.pk }}" class="modal">
        <h2>{{ s.usuario.get_full_name }}</h2>
        <p>Solicita vincularse como <b>{{ s.cargo }}</b>.</p>
        <dl class="datos">
            <div><dt>Documento</dt><dd>{{ s.usuario.get_tipo_documento_display }} {{ s.usuario.numero_documento }}</dd></div>
            <div><dt>Correo</dt><dd>{{ s.usuario.email }}</dd></div>
            <div><dt>Teléfono</dt><dd>{{ s.usuario.telefono }}</dd></div>
            <div><dt>Dirección</dt><dd>{{ s.usuario.direccion }}</dd></div>
            <div class="completo"><dt>Fecha de la solicitud</dt><dd>{{ s.fecha_solicitud|date:"j \d\e F \d\e Y, H:i" }}</dd></div>
        </dl>
        <div class="modal-acc">
            <form method="dialog"><button type="submit" class="btn btn-outline">Cerrar</button></form>
            <form method="post" action="{% url 'empresa_solicitud_responder' s.pk %}">
                {% csrf_token %}
                <button type="submit" name="accion" value="aprobar" class="btn btn-primary">Aprobar</button>
            </form>
        </div>
    </dialog>
    {% endfor %}

    {% endif %}
</div>
{% endblock %}

{% block js %}
<script>
    document.querySelectorAll('[data-ver-solicitud]').forEach(function (boton) {
        boton.addEventListener('click', function () {
            var dialogo = document.getElementById('sol-' + boton.dataset.verSolicitud);
            if (dialogo) { dialogo.showModal(); }
        });
    });
</script>
{% endblock %}
````

### `ObrasAIR/usuarios/static/usuarios/index_style.css`

````text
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
	align-items: center;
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
    min-height: 64px;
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

### `ObrasAIR/usuarios/static/usuarios/index_dinamico.css`

````text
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

### `ObrasAIR/usuarios/static/usuarios/inicio_sesion.css`

````text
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

### `ObrasAIR/usuarios/static/usuarios/registro.css`

````text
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

/* Vinculación por NIT */
.ayuda {
	font-size: 12.5px;
	color: var(--text-mid);
}

.nit-estado {
	font-size: 13px;
	font-weight: 600;
	min-height: 18px;
}

.nit-estado.ok { color: #15803D; }
.nit-estado.nueva { color: var(--blue-deep); }
.nit-estado.error { color: #B91C1C; }
.nit-estado.cargando { color: var(--text-mid); }

.empresa-nueva {
	margin: 4px 0 18px;
	padding: 16px 18px;
	border: 1.5px dashed var(--border);
	border-radius: 14px;
	background: var(--fog);
}

.aviso-empresa {
	font-size: 13.5px;
	color: var(--text-mid);
	margin-bottom: 12px;
}

.empresa-nueva .grid-form {
	margin-top: 16px;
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

### `ObrasAIR/usuarios/static/usuarios/admin.css`

````text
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

### `ObrasAIR/usuarios/static/usuarios/perfil.css`

````text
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

### `ObrasAIR/usuarios/static/usuarios/gestion.css`

````text
.herramientas {
	position: relative;
	z-index: 2;
	margin-top: -78px;
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 16px;
	flex-wrap: wrap;
	background: var(--white);
	border-radius: 18px;
	box-shadow: var(--shadow-lg);
	padding: 18px 24px;
}

.resumen {
	font-size: 15px;
	color: var(--text-mid);
}

.resumen b {
	font: 800 30px/1 'Barlow Condensed', sans-serif;
	color: var(--text);
	margin-right: 4px;
}

.buscador {
	display: flex;
	gap: 10px;
	flex: 1 1 360px;
	max-width: 520px;
	margin-left: auto;
}

.buscador input {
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

.buscador input:focus {
	border-color: var(--blue);
	background: var(--white);
	box-shadow: 0 0 0 4px rgba(14, 165, 233, .12);
}

.buscador .btn {
	padding: 0 22px;
	white-space: nowrap;
	display: grid;
	place-items: center;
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

/* Tabla */
.tabla-panel {
	margin: 22px 0 64px;
}

.tabla-wrap {
	overflow-x: auto;
}

.tabla {
	width: 100%;
	min-width: 820px;
	border-collapse: collapse;
}

.tabla-corta {
	min-width: 720px;
}

.tabla th {
	text-align: left;
	padding: 12px 20px;
	font-size: 12.5px;
	font-weight: 700;
	letter-spacing: .3px;
	color: var(--text-mid);
	background: #F7F9FC;
}

.tabla td {
	padding: 14px 20px;
	border-top: 1px solid var(--border);
	font-size: 14.5px;
	vertical-align: middle;
}

.tabla tbody tr:hover td {
	background: #F9FBFD;
}

.tabla .num {
	text-align: center;
}

.tabla td small {
	display: block;
	font-size: 12.5px;
	color: var(--text-mid);
}

.celda-emp {
	display: flex;
	align-items: center;
	gap: 12px;
}

.sin {
	color: #94A3B8;
	font-size: 13.5px;
}

.acciones {
	display: flex;
	gap: 8px;
	justify-content: flex-end;
}

.btn-sm {
	padding: 7px 14px;
	font-size: 13px;
}

.btn-aviso {
	color: #B91C1C;
	border-color: rgba(185, 28, 28, .35);
}

.btn-aviso:hover {
	background: #FEE2E2;
	color: #B91C1C;
	border-color: rgba(185, 28, 28, .35);
}

.btn-peligro {
	background: #DC2626;
	color: var(--white);
}

.btn-peligro:hover {
	background: #B91C1C;
}

.vacio-tabla {
	text-align: center;
	padding: 40px 20px !important;
	color: var(--text-mid);
}

.paginacion {
	display: flex;
	justify-content: center;
	align-items: center;
	gap: 16px;
	padding: 18px;
	border-top: 1px solid var(--border);
	font-size: 14px;
	color: var(--text-mid);
}

/* Detalle de la empresa */
.detalle {
	position: relative;
	z-index: 2;
	margin-top: -78px;
	display: grid;
	grid-template-columns: 1fr 360px;
	gap: 22px;
	align-items: start;
}

.detalle > .panel {
	box-shadow: var(--shadow-lg);
}

.col {
	display: grid;
	gap: 22px;
}

.datos {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 0 28px;
	padding: 0 24px 14px;
}

.datos > div {
	padding: 14px 0;
	border-top: 1px solid var(--border);
}

.datos .completo {
	grid-column: 1 / -1;
}

.datos dt {
	font-size: 12.5px;
	font-weight: 600;
	color: var(--text-mid);
	margin-bottom: 4px;
}

.datos dd {
	font-size: 15.5px;
	font-weight: 600;
	word-break: break-word;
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
	font-size: 14px;
}

.dato b {
	font: 800 22px 'Barlow Condensed', sans-serif;
}

.btn-eliminar-empresa {
	width: 100%;
	padding: 13px;
	text-align: center;
	background: var(--white);
}

/* Ventana de confirmación */
.modal {
	border: 0;
	border-radius: 18px;
	padding: 30px;
	width: min(460px, 92vw);
	margin: auto;
	box-shadow: var(--shadow-lg);
	color: var(--text);
}

.modal::backdrop {
	background: rgba(13, 31, 60, .55);
	backdrop-filter: blur(3px);
}

.modal h2 {
	font: 800 29px/1.05 'Barlow Condensed', sans-serif;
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
	.detalle {
		grid-template-columns: 1fr;
	}

	.buscador {
		max-width: none;
		margin-left: 0;
	}
}

@media (max-width: 560px) {
	.datos {
		grid-template-columns: 1fr;
	}

	.datos .completo {
		grid-column: auto;
	}
}

/* ===== Gestión de usuarios ===== */

/* Tarjeta de filtros superpuesta a la banda */
.filtros {
	position: relative;
	z-index: 2;
	margin-top: -78px;
	background: var(--white);
	border-radius: 18px;
	box-shadow: var(--shadow-lg);
	padding: 20px 24px 24px;
}

.filtros-cab {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 14px;
	flex-wrap: wrap;
	margin-bottom: 16px;
}

.filtros-acc {
	display: flex;
	gap: 10px;
	flex-wrap: wrap;
}

.filtros-acc .btn {
	padding: 9px 18px;
	font-size: 14px;
}

.btn-pdf {
	display: inline-flex;
	align-items: center;
	gap: 8px;
}

.btn-pdf svg {
	width: 17px;
	height: 17px;
	fill: none;
	stroke: currentColor;
	stroke-width: 1.9;
	stroke-linecap: round;
	stroke-linejoin: round;
}

.filtros-form {
	display: grid;
	grid-template-columns: 1.6fr 1fr 1fr 1.3fr auto;
	gap: 12px;
	align-items: stretch;
}

.filtros-form .btn-buscar {
	min-height: 64px;
	padding: 0 30px;
	font-size: 16px;
}

.filtros-form select {
	cursor: pointer;
}

/* Etiquetas de rol */
.rol-tag {
	display: inline-block;
	font-size: 12px;
	font-weight: 700;
	padding: 3px 11px;
	border-radius: 99px;
	white-space: nowrap;
	border: 1px solid transparent;
}

.rol-administrador {
	background: var(--navy);
	color: var(--white);
}

.rol-representante-de-empresa {
	background: var(--blue-pale);
	color: var(--blue-deep);
}

.rol-aspirante {
	background: var(--fog);
	color: var(--navy-mid);
	border-color: var(--border);
}

.tabla-usuarios {
	min-width: 940px;
}

/* Selector dentro de la ventana de confirmación */
.campo-modal {
	display: flex;
	flex-direction: column;
	gap: 6px;
	margin-bottom: 24px;
}

.campo-modal label {
	font-size: 13px;
	font-weight: 600;
}

.modal select {
	width: 100%;
	min-height: 48px;
	padding: 11px 14px;
	border-radius: 10px;
	border: 1.5px solid transparent;
	background: var(--fog);
	font: 500 15px 'Barlow', sans-serif;
	color: var(--text);
	outline: none;
	cursor: pointer;
}

.modal select:focus {
	border-color: var(--blue);
	box-shadow: 0 0 0 4px rgba(14, 165, 233, .12);
}

@media (max-width: 960px) {
	.filtros-form {
		grid-template-columns: 1fr 1fr;
	}

	.filtros-form .btn-buscar {
		grid-column: 1 / -1;
		min-height: 48px;
	}
}

@media (max-width: 560px) {
	.filtros-form {
		grid-template-columns: 1fr;
	}
}
/* ===== Ofertas de empleo ===== */

.filtros-form.filtros-ofertas {
	grid-template-columns: 1.5fr 1fr 1fr 1fr 1.2fr auto;
}

.zona-ofertas {
	margin: 22px 0 64px;
}

.zona-ofertas .grid[hidden],
.zona-ofertas .maestro[hidden] {
	display: none;
}

/* Sin selección: tarjetas (usan los estilos .card del index público) */
.card-oferta {
	cursor: pointer;
}

.card-top .estado {
	margin-left: auto;
	flex: none;
}

.vacio-grid {
	grid-column: 1 / -1;
}

.pag-ofertas {
	display: flex;
	justify-content: center;
	align-items: center;
	gap: 16px;
	margin-top: 26px;
	font-size: 14px;
	color: var(--text-mid);
}

/* Con una oferta seleccionada: lista a la izquierda y detalle a la derecha */
.maestro {
	display: grid;
	grid-template-columns: 380px minmax(0, 1fr);
	gap: 22px;
	align-items: start;
	scroll-margin-top: 90px;
}

.maestro-lista {
	overflow: hidden;
}

button.ver {
	background: transparent;
	font-family: inherit;
	cursor: pointer;
}

.lista-ofertas {
	display: flex;
	flex-direction: column;
	border-top: 1px solid var(--border);
}

.item-oferta {
	display: flex;
	align-items: center;
	gap: 12px;
	width: 100%;
	padding: 14px 18px;
	border: 0;
	border-top: 1px solid var(--border);
	background: transparent;
	font-family: inherit;
	text-align: left;
	color: var(--text);
	cursor: pointer;
	transition: background .15s;
}

.item-oferta:first-child {
	border-top: 0;
}

.item-oferta:hover {
	background: #F7F9FC;
}

.item-oferta.activa {
	background: var(--blue-pale);
}

.io-info {
	min-width: 0;
	flex: 1;
	display: flex;
	flex-direction: column;
	gap: 2px;
}

.io-info b {
	font-weight: 600;
	font-size: 15px;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.io-info span {
	font-size: 12.5px;
	color: var(--text-mid);
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.io-info .io-sal {
	font: 800 17px 'Barlow Condensed', sans-serif;
	color: var(--navy-light);
}

.item-oferta .estado {
	flex: none;
}

/* Detalle */
.panel.maestro-detalle {
	position: sticky;
	top: 92px;
	max-height: calc(100vh - 112px);
	overflow-y: auto;
	padding: 28px;
	box-shadow: var(--shadow-lg);
	scroll-margin-top: 90px;
}

.oferta-det[hidden] {
	display: none;
}

.od-cab {
	display: flex;
	align-items: center;
	gap: 14px;
}

.od-cab .av {
	width: 58px;
	height: 58px;
	font-size: 21px;
}

.od-cab .estado {
	flex: none;
}

.od-tit {
	min-width: 0;
	flex: 1;
}

.od-tit h2 {
	font: 800 34px/1.05 'Barlow Condensed', sans-serif;
	margin-bottom: 4px;
}

.od-emp {
	font-size: 14px;
	color: var(--text-mid);
}

.od-emp .enlace-emp {
	display: inline;
}

.od-cerrar {
	flex: none;
	width: 36px;
	height: 36px;
	border: 0;
	border-radius: 50%;
	background: var(--fog);
	display: grid;
	place-items: center;
	cursor: pointer;
	transition: background .2s;
}

.od-cerrar:hover {
	background: var(--blue-pale);
}

.od-cerrar svg {
	width: 18px;
	height: 18px;
	fill: none;
	stroke: var(--navy-mid);
	stroke-width: 2.2;
	stroke-linecap: round;
	stroke-linejoin: round;
}

.od-salario {
	font: 800 36px/1 'Barlow Condensed', sans-serif;
	color: var(--blue-deep);
	margin: 22px 0 12px;
}

.od-salario small {
	font: 500 14px 'Barlow', sans-serif;
	color: var(--text-mid);
}

.od-datos {
	padding: 0;
	margin-top: 20px;
}

.od-bloque {
	margin-top: 22px;
}

.od-bloque h3 {
	font: 800 21px 'Barlow Condensed', sans-serif;
	margin-bottom: 6px;
}

.od-bloque p {
	font-size: 15px;
	line-height: 1.65;
	color: var(--text-mid);
}

.od-acc {
	display: flex;
	flex-wrap: wrap;
	gap: 10px;
	margin-top: 28px;
	padding-top: 22px;
	border-top: 1px solid var(--border);
}

.od-vacio {
	text-align: center;
	padding: 40px 10px;
}

.od-vacio h2 {
	font: 800 28px 'Barlow Condensed', sans-serif;
	margin-bottom: 6px;
}

.od-vacio p {
	color: var(--text-mid);
}

/* Nombre de la empresa: botón con aspecto de enlace que abre el modal */
.enlace-emp {
	display: block;
	padding: 0;
	border: 0;
	background: transparent;
	font: 600 14.5px 'Barlow', sans-serif;
	color: var(--blue-deep);
	text-align: left;
	cursor: pointer;
}

.enlace-emp:hover {
	text-decoration: underline;
}

.estado.venc {
	background: #E8EDF5;
	color: var(--navy-mid);
}

/* Modal de la empresa */
.modal-empresa {
	width: min(580px, 92vw);
}

.me-cab {
	display: flex;
	align-items: center;
	gap: 14px;
	margin-bottom: 18px;
}

.me-cab .av {
	width: 52px;
	height: 52px;
	font-size: 19px;
}

.me-tit {
	min-width: 0;
	flex: 1;
}

.me-tit h2 {
	margin-bottom: 2px;
}

.me-tit span {
	font-size: 13.5px;
	color: var(--text-mid);
}

.modal-empresa .datos {
	padding: 0;
	margin-bottom: 22px;
}

.me-reps {
	list-style: none;
	display: grid;
	gap: 4px;
	font-size: 14.5px;
}

@media (max-width: 960px) {
	.filtros-form.filtros-ofertas {
		grid-template-columns: 1fr 1fr;
	}

	.maestro {
		grid-template-columns: 1fr;
	}

	.panel.maestro-detalle {
		position: static;
		max-height: none;
		padding: 22px;
	}
}

@media (max-width: 560px) {
	.filtros-form.filtros-ofertas {
		grid-template-columns: 1fr;
	}

	.od-tit h2 {
		font-size: 28px;
	}
}

.ya-postulado {
	display: inline-block;
	font-size: 14px;
	font-weight: 700;
	color: var(--blue-deep);
	background: var(--blue-pale);
	padding: 11px 18px;
	border-radius: 8px;
}

.od-acc form {
	margin: 0;
}
````

### `ObrasAIR/usuarios/static/usuarios/aspirante.css`

````text
/* Panel del aspirante. Se apoya en index_style.css y admin.css (banda, indicadores, paneles, filas, barras). */

/* Estados de una postulación */
.estado.ok {
	background: var(--navy);
	color: var(--white);
}

.fecha-fila {
	font-size: 12px;
	color: var(--text-mid);
}

/* Botón pequeño dentro de las filas */
.btn-sm {
	padding: 7px 16px;
	font-size: 13px;
}

.der form {
	margin: 0;
}

.der {
	text-align: right;
}

/* Avisos (por ejemplo, al postularse desde el panel) */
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

/* Filas de datos del perfil */
.dato {
	display: flex;
	justify-content: space-between;
	gap: 14px;
	padding: 13px 24px;
	border-top: 1px solid var(--border);
}

.dato span {
	color: var(--text-mid);
	font-size: 13.5px;
	flex: none;
}

.dato b {
	font-weight: 600;
	font-size: 14.5px;
	text-align: right;
	word-break: break-word;
}

/* Hoja de vida */
.hv {
	padding: 4px 24px 24px;
}

.hv-archivo {
	display: flex;
	align-items: center;
	gap: 14px;
	padding: 14px 16px;
	background: var(--fog);
	border-radius: 12px;
	margin-bottom: 12px;
}

.hv-ico {
	flex: none;
	width: 44px;
	height: 44px;
	border-radius: 11px;
	display: grid;
	place-items: center;
	background: linear-gradient(135deg, var(--navy-light), var(--blue));
}

.hv-ico svg {
	width: 22px;
	height: 22px;
	fill: none;
	stroke: var(--white);
	stroke-width: 1.8;
	stroke-linecap: round;
	stroke-linejoin: round;
}

.hv-archivo .info {
	min-width: 0;
}

.hv-archivo .info b {
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.hv-acc {
	display: flex;
	gap: 8px;
	margin-bottom: 18px;
}

.hv-vacia {
	color: var(--text-mid);
	font-size: 14.5px;
	margin-bottom: 16px;
}

.hv-form {
	display: grid;
	gap: 10px;
}

.subir {
	position: relative;
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 10px;
	padding: 20px 16px;
	border: 2px dashed rgba(13, 31, 60, .22);
	border-radius: 12px;
	color: var(--text-mid);
	font-size: 14.5px;
	font-weight: 600;
	text-align: center;
	cursor: pointer;
	transition: border-color .2s, background .2s, color .2s;
}

.subir:hover,
.subir:focus-within {
	border-color: var(--blue);
	background: var(--blue-pale);
	color: var(--navy);
}

.subir svg {
	flex: none;
	width: 20px;
	height: 20px;
	fill: none;
	stroke: currentColor;
	stroke-width: 2;
	stroke-linecap: round;
	stroke-linejoin: round;
}

.subir span {
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.subir input {
	position: absolute;
	inset: 0;
	width: 100%;
	height: 100%;
	opacity: 0;
	cursor: pointer;
}

.hv-error {
	color: #B91C1C;
	font-size: 13px;
	min-height: 0;
}

.hv-form .btn:disabled {
	opacity: .5;
	cursor: not-allowed;
	transform: none;
}

.msg a {
	color: var(--blue-deep);
	font-weight: 700;
	text-decoration: underline;
}

/* Vincularme a una empresa */
.vinculo-card {
	max-width: 700px;
	margin: 24px auto 0;
}

.vinculo-form .grid-form {
	padding: 12px 24px 4px;
}

.vinculo-acc {
	padding: 8px 24px 24px;
}
````

### `ObrasAIR/usuarios/static/usuarios/empresa.css`

````text
/* Panel del representante de empresa. Se apoya en index_style.css y admin.css (banda, indicadores, paneles, filas, barras). */

/* Estados de una postulación */
.estado.ok {
	background: var(--navy);
	color: var(--white);
}

.fecha-fila {
	font-size: 12px;
	color: var(--text-mid);
}

.der {
	text-align: right;
}

/* Avisos */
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

.dato {
	display: flex;
	justify-content: space-between;
	gap: 14px;
	padding: 13px 24px;
	border-top: 1px solid var(--border);
}

.dato span {
	color: var(--text-mid);
	font-size: 13.5px;
	flex: none;
}

.dato b {
	font-weight: 600;
	font-size: 14.5px;
	text-align: right;
	word-break: break-word;
}

/* Gestión de la empresa */
.badge {
	display: inline-grid;
	place-items: center;
	min-width: 20px;
	height: 20px;
	padding: 0 6px;
	margin-left: 6px;
	border-radius: 99px;
	background: var(--blue);
	color: var(--white);
	font: 700 11.5px 'Barlow', sans-serif;
}

.btn-sm {
	padding: 7px 12px;
	border-radius: 9px;
	font-size: 13px;
}

.gestion-empresa {
	display: grid;
	grid-template-columns: 360px minmax(0, 1fr);
	gap: 22px;
	align-items: start;
	padding: 24px 0 56px;
}

.gestion-empresa.solo {
	grid-template-columns: minmax(0, 1fr);
	max-width: 860px;
	margin: 0 auto;
}

.contador {
	flex: none;
	min-width: 30px;
	height: 30px;
	display: grid;
	place-items: center;
	border-radius: 99px;
	background: var(--blue-pale);
	color: var(--blue-deep);
	font-weight: 700;
}

.lista-solicitudes {
	padding-bottom: 8px;
}

.solicitud {
	display: flex;
	flex-wrap: wrap;
	align-items: center;
	gap: 12px;
	padding: 14px 20px;
	border-top: 1px solid var(--border);
}

.solicitud .info {
	flex: 1 1 120px;
	min-width: 0;
	display: flex;
	flex-direction: column;
	gap: 2px;
}

.solicitud .info b {
	font-size: 14.5px;
}

.solicitud .info span {
	color: var(--text-mid);
	font-size: 13px;
}

.solicitud .info small {
	color: var(--text-mid);
	font-size: 11.5px;
}

.respuesta {
	display: flex;
	gap: 8px;
	width: 100%;
	margin: 0;
}

.respuesta .btn {
	flex: 1;
}

.empresa-form .grid-form {
	padding: 10px 24px 4px;
}

.empresa-form .campo.completo {
	grid-column: 1 / -1;
}

.empresa-acc {
	padding: 12px 24px 22px;
}

/* Datos dentro del modal del solicitante */
dialog.modal {
	width: min(560px, 92vw);
}

.datos {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 0 28px;
	padding: 0 0 8px;
	margin: 0;
}

.datos > div {
	padding: 12px 0;
	border-top: 1px solid var(--border);
}

.datos .completo {
	grid-column: 1 / -1;
}

.datos dt {
	font-size: 12.5px;
	font-weight: 600;
	color: var(--text-mid);
	margin-bottom: 4px;
}

.datos dd {
	font-size: 15px;
	font-weight: 600;
	margin: 0;
	word-break: break-word;
}

@media (max-width: 960px) {
	.gestion-empresa {
		grid-template-columns: 1fr;
	}

	.datos {
		grid-template-columns: 1fr;
	}
}

@media (max-width: 560px) {
	.solicitud {
		padding: 14px 16px;
	}

	.respuesta {
		flex-wrap: wrap;
	}
}
````

### `ObrasAIR/usuarios/static/usuarios/img/hero.svg`

````text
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
<rect y="684" width="1600" height="16" fill="#061a3a"/>
</svg>
````

### `ObrasAIR/usuarios/static/usuarios/img/login.svg`

````text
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
<rect y="780" width="600" height="20" fill="#04142e"/>
</svg>
````

### `ObrasAIR/oferta_empleo/__init__.py`

> Archivo vacío.

### `ObrasAIR/oferta_empleo/apps.py`

````text
from django.apps import AppConfig


class OfertaEmpleoConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'oferta_empleo'
````

### `ObrasAIR/oferta_empleo/admin.py`

````text
from django.contrib import admin
from .models import Empresa, RepresentanteEmpresa, OfertaEmpleo, SolicitudVinculo

admin.site.register(Empresa)
admin.site.register(RepresentanteEmpresa)
admin.site.register(OfertaEmpleo)
admin.site.register(SolicitudVinculo)
````

### `ObrasAIR/oferta_empleo/models.py`

````text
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


class SolicitudVinculo(models.Model):
    """Solicitud de un aspirante para vincularse a una empresa ya registrada."""

    class Estado(models.TextChoices):
        PENDIENTE = 'pendiente', 'Pendiente'
        APROBADA = 'aprobada', 'Aprobada'
        RECHAZADA = 'rechazada', 'Rechazada'

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name='solicitudes_vinculo')
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='solicitudes')
    cargo = models.CharField(max_length=50)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PENDIENTE)
    fecha_solicitud = models.DateTimeField(auto_now_add=True)
    fecha_respuesta = models.DateTimeField(null=True, blank=True)
    respondido_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                       null=True, blank=True, related_name='solicitudes_respondidas')

    class Meta:
        db_table = 'solicitud_vinculo'
        ordering = ['-fecha_solicitud']
        indexes = [models.Index(fields=['usuario', 'empresa'], name='solicitud_vinculo_idx')]

    def __str__(self):
        return f'{self.usuario.get_full_name()} -> {self.empresa.nombre_comercial} ({self.get_estado_display()})'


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

### `ObrasAIR/oferta_empleo/reglas.py`

````text
"""Reglas compartidas del panel de empresa.

Se usan desde las vistas y desde el context processor que pinta el badge de
solicitudes pendientes. Viven aquí para no importar `usuarios.views` desde un
context processor (sería un import circular).
"""

from .models import RepresentanteEmpresa, SolicitudVinculo


def vinculo_activo(usuario):
    """Vínculo activo más antiguo del usuario, con su empresa activa."""
    return (RepresentanteEmpresa.objects
            .filter(usuario=usuario, activo=True, empresa__activa=True)
            .select_related('empresa')
            .order_by('id')
            .first())


def primer_representante(empresa):
    """Representante activo más antiguo de la empresa (su cuenta debe estar activa)."""
    return (RepresentanteEmpresa.objects
            .filter(empresa=empresa, activo=True, usuario__is_active=True)
            .select_related('usuario')
            .order_by('id')
            .first())


def es_representante_principal(usuario, empresa):
    primero = primer_representante(empresa)
    return bool(primero and primero.usuario_id == usuario.pk)


def solicitudes_pendientes_de(usuario):
    """Solicitudes que el usuario puede responder (solo el representante principal)."""
    vinculo = vinculo_activo(usuario)
    if not vinculo or not es_representante_principal(usuario, vinculo.empresa):
        return SolicitudVinculo.objects.none()
    return SolicitudVinculo.objects.filter(
        empresa=vinculo.empresa, estado=SolicitudVinculo.Estado.PENDIENTE)
````

### `ObrasAIR/oferta_empleo/views.py`

````text
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import TemplateView

from usuarios.views import SoloAdminMixin
from .models import Empresa, OfertaEmpleo


class AdminOfertasView(SoloAdminMixin, TemplateView):
    template_name = 'oferta_empleo/admin/ofertas.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        g = self.request.GET
        ahora = timezone.now()
        f = {
            'q': g.get('q', '').strip(),
            'estado': g.get('estado', ''),
            'jornada': g.get('jornada', ''),
            'contrato': g.get('contrato', ''),
            'empresa': g.get('empresa', ''),
        }

        ofertas = (
            OfertaEmpleo.objects
            .select_related('empresa')
            .prefetch_related('empresa__representantes__usuario')
            .annotate(n_post=Count('postulaciones'))
            .order_by('-fecha_creacion')
        )

        if f['q']:
            ofertas = ofertas.filter(
                Q(nombre__icontains=f['q'])
                | Q(empresa__nombre_comercial__icontains=f['q'])
                | Q(empresa__ciudad__icontains=f['q'])
            )
        if f['estado'] == 'activas':
            ofertas = ofertas.filter(activa=True, fecha_cierre__gte=ahora)
        elif f['estado'] == 'vencidas':
            ofertas = ofertas.filter(activa=True, fecha_cierre__lt=ahora)
        elif f['estado'] == 'inactivas':
            ofertas = ofertas.filter(activa=False)
        if f['jornada'] in OfertaEmpleo.Jornada.values:
            ofertas = ofertas.filter(jornada=f['jornada'])
        if f['contrato'] in OfertaEmpleo.Contrato.values:
            ofertas = ofertas.filter(tipo_contrato=f['contrato'])
        if f['empresa'].isdigit():
            ofertas = ofertas.filter(empresa_id=int(f['empresa']))

        params = g.copy()
        params.pop('page', None)

        pagina = Paginator(ofertas, 10).get_page(g.get('page'))
        ctx.update({
            'pagina': pagina,
            'total': pagina.paginator.count,
            'f': f,
            'hay_filtros': any(f.values()),
            'qs': params.urlencode(),
            'ahora': ahora,
            'jornadas': OfertaEmpleo.Jornada.choices,
            'contratos': OfertaEmpleo.Contrato.choices,
            'empresas': Empresa.objects.order_by('nombre_comercial'),
        })
        return ctx


class AdminOfertaEliminarView(SoloAdminMixin, View):
    def post(self, request, pk):
        oferta = get_object_or_404(OfertaEmpleo, pk=pk)
        nombre = oferta.nombre
        oferta.delete()
        messages.success(request, f'La oferta «{nombre}» se eliminó correctamente.')
        destino = request.POST.get('next', '')
        if not url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}):
            destino = 'admin_ofertas'
        return redirect(destino)
````

### `ObrasAIR/oferta_empleo/urls.py`

````text
from django.urls import path

from .views import AdminOfertaEliminarView, AdminOfertasView

urlpatterns = [
    path('panel/ofertas/', AdminOfertasView.as_view(), name='admin_ofertas'),
    path('panel/ofertas/<int:pk>/eliminar/', AdminOfertaEliminarView.as_view(), name='admin_oferta_eliminar'),
]
````

### `ObrasAIR/oferta_empleo/tests.py`

````text
from django.test import TestCase

# Create your tests here.
````

### `ObrasAIR/oferta_empleo/migrations/__init__.py`

> Archivo vacío.

### `ObrasAIR/oferta_empleo/migrations/0001_initial.py`

````text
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

### `ObrasAIR/oferta_empleo/migrations/0002_solicitudvinculo.py`

````text
# Generated by Django 5.0.2 on 2026-12-02 02:06

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('oferta_empleo', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='SolicitudVinculo',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('cargo', models.CharField(max_length=50)),
                ('estado', models.CharField(choices=[('pendiente', 'Pendiente'), ('aprobada', 'Aprobada'), ('rechazada', 'Rechazada')], default='pendiente', max_length=20)),
                ('fecha_solicitud', models.DateTimeField(auto_now_add=True)),
                ('fecha_respuesta', models.DateTimeField(blank=True, null=True)),
                ('empresa', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='solicitudes', to='oferta_empleo.empresa')),
                ('respondido_por', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='solicitudes_respondidas', to=settings.AUTH_USER_MODEL)),
                ('usuario', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='solicitudes_vinculo', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'solicitud_vinculo',
                'ordering': ['-fecha_solicitud'],
                'indexes': [models.Index(fields=['usuario', 'empresa'], name='solicitud_vinculo_idx')],
            },
        ),
    ]
````

### `ObrasAIR/oferta_empleo/templates/oferta_empleo/admin/ofertas.html`

````text
{% extends 'usuarios/admin/base_admin.html' %}
{% load static %}

{% block titulo %}Ofertas de empleo{% endblock %}
{% block banda_titulo %}Ofertas de empleo{% endblock %}
{% block banda_texto %}Consulta las ofertas publicadas por las empresas y elimina las que sea necesario.{% endblock %}
{% block css %}<link rel="stylesheet" href="{% static 'usuarios/gestion.css' %}">{% endblock %}

{% block contenido %}
<div class="wrap">

    <section class="filtros">
        <div class="filtros-cab">
            <p class="resumen">
                <b>{{ total }}</b>
                oferta{{ total|pluralize }}{% if hay_filtros %} con estos filtros{% endif %}
            </p>
            <div class="filtros-acc">
                <a href="{% url 'admin_ofertas' %}" class="btn btn-outline">Limpiar filtros</a>
            </div>
        </div>

        <form class="filtros-form filtros-ofertas" method="get">
            <div class="field">
                <label for="q">Buscar</label>
                <input id="q" name="q" type="search" value="{{ f.q }}" placeholder="Oferta, empresa o ciudad">
            </div>
            <div class="field">
                <label for="estado">Estado</label>
                <select id="estado" name="estado" data-autoenvio>
                    <option value="" {% if not f.estado %}selected{% endif %}>Todos</option>
                    <option value="activas" {% if f.estado == 'activas' %}selected{% endif %}>Activas</option>
                    <option value="vencidas" {% if f.estado == 'vencidas' %}selected{% endif %}>Vencidas</option>
                    <option value="inactivas" {% if f.estado == 'inactivas' %}selected{% endif %}>Inactivas</option>
                </select>
            </div>
            <div class="field">
                <label for="jornada">Jornada</label>
                <select id="jornada" name="jornada" data-autoenvio>
                    <option value="" {% if not f.jornada %}selected{% endif %}>Todas</option>
                    {% for valor, etiqueta in jornadas %}
                    <option value="{{ valor }}" {% if f.jornada == valor %}selected{% endif %}>{{ etiqueta }}</option>
                    {% endfor %}
                </select>
            </div>
            <div class="field">
                <label for="contrato">Contrato</label>
                <select id="contrato" name="contrato" data-autoenvio>
                    <option value="" {% if not f.contrato %}selected{% endif %}>Todos</option>
                    {% for valor, etiqueta in contratos %}
                    <option value="{{ valor }}" {% if f.contrato == valor %}selected{% endif %}>{{ etiqueta }}</option>
                    {% endfor %}
                </select>
            </div>
            <div class="field">
                <label for="empresa">Empresa</label>
                <select id="empresa" name="empresa" data-autoenvio>
                    <option value="" {% if not f.empresa %}selected{% endif %}>Todas</option>
                    {% for e in empresas %}
                    <option value="{{ e.id }}" {% if f.empresa == e.id|stringformat:"s" %}selected{% endif %}>{{ e.nombre_comercial }}</option>
                    {% endfor %}
                </select>
            </div>
            <button class="btn btn-primary btn-buscar" type="submit">Buscar</button>
        </form>
    </section>

    {% for m in messages %}
        <div class="msg {{ m.tags }}" role="status">{{ m }}</div>
    {% endfor %}

    <div class="zona-ofertas">

        {# Sin selección: tarjetas, como en el index público #}
        <div class="grid" id="vista-tarjetas">
            {% for o in pagina %}
            <article class="card card-oferta" data-detalle="of-{{ o.pk }}">
                <div class="card-top">
                    <div class="avatar">{{ o.empresa.nombre_comercial|slice:":2"|upper }}</div>
                    <div>
                        <div class="empresa">{{ o.empresa.nombre_comercial }}</div>
                        <div class="lugar">{{ o.empresa.ciudad }}, {{ o.empresa.departamento }}</div>
                    </div>
                    {% if not o.activa %}<span class="estado off">Inactiva</span>
                    {% elif o.fecha_cierre < ahora %}<span class="estado venc">Vencida</span>
                    {% else %}<span class="estado on">Activa</span>{% endif %}
                </div>
                <h3>{{ o.nombre }}</h3>
                <div class="salario">${{ o.salario|floatformat:"0g" }} <small>/ mes</small></div>
                <div class="tags">
                    <span class="tag">{{ o.get_jornada_display }}</span>
                    <span class="tag">{{ o.get_tipo_contrato_display }}</span>
                    <span class="tag hot">{{ o.n_post }} postulaci{{ o.n_post|pluralize:"ón,ones" }}</span>
                </div>
                <p class="desc">{{ o.descripcion }}</p>
                <p class="req"><b>Requisitos:</b> {{ o.requisitos }}</p>
                <div class="card-foot">
                    <div class="fechas">Publicada hace {{ o.fecha_creacion|timesince }}<br>Cierra el {{ o.fecha_cierre|date:"j M Y" }}</div>
                    <button type="button" class="btn btn-primary">Ver detalle</button>
                </div>
            </article>
            {% empty %}
            <div class="panel vacio-grid">
                <div class="od-vacio">
                    <h2>{% if hay_filtros %}Sin resultados{% else %}Aún no hay ofertas{% endif %}</h2>
                    <p>{% if hay_filtros %}No hay ofertas que coincidan con los filtros. Prueba con otros o límpialos.{% else %}Cuando las empresas publiquen ofertas, aparecerán aquí.{% endif %}</p>
                </div>
            </div>
            {% endfor %}
        </div>

        {# Con una oferta seleccionada: lista a la izquierda y detalle a la derecha #}
        <div class="maestro" id="vista-maestro" hidden>

            <section class="panel maestro-lista" aria-label="Lista de ofertas">
                <div class="panel-cab">
                    <div><h2>Ofertas</h2><p>Elige una para ver su detalle</p></div>
                    <button type="button" class="ver" data-deseleccionar>Ver todas</button>
                </div>
                <div class="lista-ofertas">
                    {% for o in pagina %}
                    <button type="button" class="item-oferta" data-detalle="of-{{ o.pk }}">
                        <span class="av">{{ o.empresa.nombre_comercial|slice:":2"|upper }}</span>
                        <span class="io-info">
                            <b>{{ o.nombre }}</b>
                            <span>{{ o.empresa.nombre_comercial }} · {{ o.empresa.ciudad }}</span>
                            <span class="io-sal">${{ o.salario|floatformat:"0g" }}</span>
                        </span>
                        {% if not o.activa %}<span class="estado off">Inactiva</span>
                        {% elif o.fecha_cierre < ahora %}<span class="estado venc">Vencida</span>
                        {% else %}<span class="estado on">Activa</span>{% endif %}
                    </button>
                    {% endfor %}
                </div>
            </section>

            <section class="panel maestro-detalle" id="detalle-oferta" aria-live="polite">
                {% for o in pagina %}
                <article class="oferta-det" id="of-{{ o.pk }}" hidden>
                <header class="od-cab">
                    <span class="av">{{ o.empresa.nombre_comercial|slice:":2"|upper }}</span>
                    <div class="od-tit">
                        <h2>{{ o.nombre }}</h2>
                        <p class="od-emp">
                            <button type="button" class="enlace-emp" data-abrir-empresa>{{ o.empresa.nombre_comercial }}</button>
                            · {{ o.empresa.ciudad }}, {{ o.empresa.departamento }}
                        </p>
                    </div>
                    {% if not o.activa %}<span class="estado off">Inactiva</span>
                    {% elif o.fecha_cierre < ahora %}<span class="estado venc">Vencida</span>
                    {% else %}<span class="estado on">Activa</span>{% endif %}
                    <button type="button" class="od-cerrar" data-deseleccionar aria-label="Cerrar detalle">
                        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>
                    </button>
                </header>

                <div class="od-salario">${{ o.salario|floatformat:"0g" }} <small>/ mes</small></div>
                <div class="tags">
                    <span class="tag">{{ o.get_jornada_display }}</span>
                    {% if o.tiempo_horas %}<span class="tag">{{ o.tiempo_horas }} horas</span>{% endif %}
                    <span class="tag hot">{{ o.get_tipo_contrato_display }}</span>
                </div>

                <dl class="datos od-datos">
                    <div><dt>Publicada</dt><dd>{{ o.fecha_creacion|date:"j M Y" }}</dd></div>
                    <div><dt>Cierra</dt><dd>{{ o.fecha_cierre|date:"j M Y" }}</dd></div>
                    <div><dt>Postulaciones recibidas</dt><dd>{{ o.n_post }}</dd></div>
                    <div><dt>Ciudad</dt><dd>{{ o.empresa.ciudad }}</dd></div>
                    <div class="completo"><dt>Dirección del puesto</dt><dd>{{ o.direccion }}</dd></div>
                </dl>

                <div class="od-bloque">
                    <h3>Descripción</h3>
                    <p>{{ o.descripcion|linebreaksbr }}</p>
                </div>
                <div class="od-bloque">
                    <h3>Requisitos</h3>
                    <p>{{ o.requisitos|linebreaksbr }}</p>
                </div>

                <div class="od-acc">
                    <button type="button" class="btn btn-outline" data-empresa
                            data-nombre="{{ o.empresa.nombre_comercial }}"
                            data-razon="{{ o.empresa.razon_social }}"
                            data-nit="{{ o.empresa.nit }}"
                            data-departamento="{{ o.empresa.departamento }}"
                            data-ciudad="{{ o.empresa.ciudad }}"
                            data-telefono="{{ o.empresa.telefono }}"
                            data-correo="{{ o.empresa.email }}"
                            data-direccion="{{ o.empresa.direccion }}"
                            data-activa="{{ o.empresa.activa|yesno:'1,0' }}"
                            data-detalle="{% url 'admin_empresa_detalle' o.empresa.id %}"
                            data-representantes="{% for r in o.empresa.representantes.all %}{{ r.usuario.primer_nombre }} {{ r.usuario.primer_apellido }} ({{ r.cargo }}){% if not forloop.last %};{% endif %}{% endfor %}">Ver empresa</button>
                    <button type="button" class="btn btn-outline btn-aviso" data-eliminar
                            data-url="{% url 'admin_oferta_eliminar' o.pk %}" data-nombre="{{ o.nombre }}"
                            data-empresa-nombre="{{ o.empresa.nombre_comercial }}" data-postulaciones="{{ o.n_post }}">Eliminar oferta</button>
                </div>
            </article>
                {% endfor %}
            </section>

        </div>

        {% if pagina.paginator.num_pages > 1 %}
        <div class="pag-ofertas">
            {% if pagina.has_previous %}<a class="btn btn-outline btn-sm" href="?{{ qs }}{% if qs %}&{% endif %}page={{ pagina.previous_page_number }}">Anterior</a>{% endif %}
            <span>Página {{ pagina.number }} de {{ pagina.paginator.num_pages }}</span>
            {% if pagina.has_next %}<a class="btn btn-outline btn-sm" href="?{{ qs }}{% if qs %}&{% endif %}page={{ pagina.next_page_number }}">Siguiente</a>{% endif %}
        </div>
        {% endif %}

    </div>
</div>

<dialog id="modal-empresa" class="modal modal-empresa">
    <div class="me-cab">
        <div class="av" id="me-av"></div>
        <div class="me-tit">
            <h2 id="me-nombre"></h2>
            <span id="me-razon"></span>
        </div>
        <span class="estado" id="me-estado"></span>
    </div>

    <dl class="datos">
        <div><dt>NIT</dt><dd id="me-nit"></dd></div>
        <div><dt>Teléfono</dt><dd id="me-telefono"></dd></div>
        <div><dt>Departamento</dt><dd id="me-departamento"></dd></div>
        <div><dt>Ciudad</dt><dd id="me-ciudad"></dd></div>
        <div class="completo"><dt>Correo</dt><dd id="me-correo"></dd></div>
        <div class="completo"><dt>Dirección</dt><dd id="me-direccion"></dd></div>
        <div class="completo"><dt>Representantes</dt><dd><ul class="me-reps" id="me-reps"></ul></dd></div>
    </dl>

    <div class="modal-acc">
        <button type="button" class="btn btn-outline" id="me-cerrar">Cerrar</button>
        <a href="#" class="btn btn-primary" id="me-detalle">Ver ficha completa</a>
    </div>
</dialog>

<dialog id="modal-eliminar" class="modal">
    <form method="post" id="form-eliminar">
        {% csrf_token %}
        <input type="hidden" name="next" value="{{ request.get_full_path }}">
        <h2 id="eliminar-titulo"></h2>
        <p id="eliminar-texto"></p>
        <div class="modal-acc">
            <button type="button" class="btn btn-outline" id="eliminar-cancelar">Cancelar</button>
            <button type="submit" class="btn btn-peligro">Sí, eliminar</button>
        </div>
    </form>
</dialog>
{% endblock %}

{% block js %}
<script>
    var modalEmpresa = document.getElementById('modal-empresa');
    var modalEliminar = document.getElementById('modal-eliminar');
    var formEliminar = document.getElementById('form-eliminar');
    var vistaTarjetas = document.getElementById('vista-tarjetas');
    var vistaMaestro = document.getElementById('vista-maestro');
    var panelDetalle = document.getElementById('detalle-oferta');
    var tarjetas = document.querySelectorAll('.card-oferta');
    var items = document.querySelectorAll('.item-oferta');
    var detalles = document.querySelectorAll('.oferta-det');
    var actual = '';

    function pl(n, uno, varios) { return n + ' ' + (Number(n) === 1 ? uno : varios); }
    function poner(id, texto) { document.getElementById(id).textContent = texto || '—'; }

    /* Los filtros de lista se aplican al cambiarlos */
    document.querySelectorAll('[data-autoenvio]').forEach(function (s) {
        s.addEventListener('change', function () { s.form.submit(); });
    });

    /* Sin selección se ven las tarjetas; al elegir una, lista a la izquierda y detalle a la derecha */
    function esMovil() { return window.matchMedia('(max-width: 960px)').matches; }

    function seleccionar(id, desplazar) {
        var veniaDeTarjetas = vistaMaestro.hidden;
        actual = id;
        vistaTarjetas.hidden = true;
        vistaMaestro.hidden = false;
        items.forEach(function (i) {
            var activa = i.dataset.detalle === id;
            i.classList.toggle('activa', activa);
            i.setAttribute('aria-current', activa ? 'true' : 'false');
        });
        detalles.forEach(function (d) { d.hidden = d.id !== id; });
        history.replaceState(null, '', '#' + id);

        if (desplazar) {
            var destino = esMovil() ? panelDetalle : (veniaDeTarjetas ? vistaMaestro : null);
            if (destino) destino.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    }

    function deseleccionar() {
        if (vistaMaestro.hidden) return;
        var previa = actual;
        actual = '';
        items.forEach(function (i) { i.classList.remove('activa'); i.setAttribute('aria-current', 'false'); });
        detalles.forEach(function (d) { d.hidden = true; });
        vistaMaestro.hidden = true;
        vistaTarjetas.hidden = false;
        history.replaceState(null, '', window.location.pathname + window.location.search);
        var boton = document.querySelector('.card-oferta[data-detalle="' + previa + '"] button');
        if (boton) boton.focus();
    }

    tarjetas.forEach(function (t) {
        t.addEventListener('click', function () { seleccionar(t.dataset.detalle, true); });
    });

    items.forEach(function (i) {
        i.addEventListener('click', function () {
            if (i.classList.contains('activa')) deseleccionar();
            else seleccionar(i.dataset.detalle, true);
        });
    });

    document.querySelectorAll('[data-deseleccionar]').forEach(function (b) {
        b.addEventListener('click', deseleccionar);
    });

    document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && !document.querySelector('dialog[open]')) deseleccionar();
    });

    /* Si la dirección trae una oferta (por ejemplo al recargar), se abre seleccionada */
    var inicial = window.location.hash.slice(1);
    if (inicial && document.querySelector('.item-oferta[data-detalle="' + inicial + '"]')) {
        seleccionar(inicial, false);
    }

    /* Modal con los datos de la empresa que publica la oferta */
    document.querySelectorAll('[data-abrir-empresa]').forEach(function (enlace) {
        enlace.addEventListener('click', function () {
            enlace.closest('.oferta-det').querySelector('[data-empresa]').click();
        });
    });

    document.querySelectorAll('[data-empresa]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            var d = btn.dataset;
            poner('me-av', d.nombre.slice(0, 2).toUpperCase());
            poner('me-nombre', d.nombre);
            poner('me-razon', d.razon);
            poner('me-nit', d.nit);
            poner('me-telefono', d.telefono);
            poner('me-departamento', d.departamento);
            poner('me-ciudad', d.ciudad);
            poner('me-correo', d.correo);
            poner('me-direccion', d.direccion);

            var estado = document.getElementById('me-estado');
            var activa = d.activa === '1';
            estado.textContent = activa ? 'Activa' : 'Inactiva';
            estado.className = 'estado ' + (activa ? 'on' : 'off');

            var lista = document.getElementById('me-reps');
            lista.innerHTML = '';
            var reps = d.representantes ? d.representantes.split(';') : [];
            if (reps.length === 0) {
                var vacio = document.createElement('li');
                vacio.className = 'sin';
                vacio.textContent = 'Sin representante';
                lista.appendChild(vacio);
            }
            reps.forEach(function (r) {
                var li = document.createElement('li');
                li.textContent = r;
                lista.appendChild(li);
            });

            document.getElementById('me-detalle').href = d.detalle;
            modalEmpresa.showModal();
        });
    });

    /* Confirmación para eliminar una oferta */
    document.querySelectorAll('[data-eliminar]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            formEliminar.action = btn.dataset.url;
            document.getElementById('eliminar-titulo').textContent = '¿Eliminar la oferta "' + btn.dataset.nombre + '"?';
            document.getElementById('eliminar-texto').textContent =
                'Publicada por ' + btn.dataset.empresaNombre + '. Se eliminará de forma permanente junto con sus ' +
                pl(btn.dataset.postulaciones, 'postulación', 'postulaciones') + '. Esta acción no se puede deshacer.';
            modalEliminar.showModal();
        });
    });

    document.getElementById('me-cerrar').addEventListener('click', function () { modalEmpresa.close(); });
    document.getElementById('eliminar-cancelar').addEventListener('click', function () { modalEliminar.close(); });
    [modalEmpresa, modalEliminar].forEach(function (m) {
        m.addEventListener('click', function (e) { if (e.target === m) m.close(); });
    });
</script>
{% endblock %}
````

### `ObrasAIR/oferta_empleo/templates/aspirante/ofertas.html`

````text
{% extends 'usuarios/aspirante/base_aspirante.html' %}
{% load static %}

{% block titulo %}Ofertas de empleo{% endblock %}
{% block banda_titulo %}Ofertas de empleo{% endblock %}
{% block banda_texto %}Encuentra tu próximo trabajo en construcción y postúlate en un clic.{% endblock %}
{% block css %}<link rel="stylesheet" href="{% static 'usuarios/gestion.css' %}">{% endblock %}

{% block contenido %}
<div class="wrap">

    <section class="filtros">
        <div class="filtros-cab">
            <p class="resumen">
                <b>{{ total }}</b>
                oferta{{ total|pluralize }} disponible{{ total|pluralize }}{% if hay_filtros %} con estos filtros{% endif %}
            </p>
            <div class="filtros-acc">
                <a href="{% url 'aspirante_ofertas' %}" class="btn btn-outline">Limpiar filtros</a>
            </div>
        </div>

        <form class="filtros-form filtros-ofertas" method="get">
            <div class="field">
                <label for="q">Buscar</label>
                <input id="q" name="q" type="search" value="{{ f.q }}" placeholder="Oferta, empresa o ciudad">
            </div>
            <div class="field">
                <label for="jornada">Jornada</label>
                <select id="jornada" name="jornada" data-autoenvio>
                    <option value="" {% if not f.jornada %}selected{% endif %}>Todas</option>
                    {% for valor, etiqueta in jornadas %}
                    <option value="{{ valor }}" {% if f.jornada == valor %}selected{% endif %}>{{ etiqueta }}</option>
                    {% endfor %}
                </select>
            </div>
            <div class="field">
                <label for="contrato">Contrato</label>
                <select id="contrato" name="contrato" data-autoenvio>
                    <option value="" {% if not f.contrato %}selected{% endif %}>Todos</option>
                    {% for valor, etiqueta in contratos %}
                    <option value="{{ valor }}" {% if f.contrato == valor %}selected{% endif %}>{{ etiqueta }}</option>
                    {% endfor %}
                </select>
            </div>
            <div class="field">
                <label for="salario">Salario mensual</label>
                <select id="salario" name="salario" data-autoenvio>
                    <option value="" {% if not f.salario %}selected{% endif %}>Cualquiera</option>
                    <option value="bajo" {% if f.salario == 'bajo' %}selected{% endif %}>Hasta $1.500.000</option>
                    <option value="medio" {% if f.salario == 'medio' %}selected{% endif %}>$1.500.000 a $3.000.000</option>
                    <option value="alto" {% if f.salario == 'alto' %}selected{% endif %}>Más de $3.000.000</option>
                </select>
            </div>
            <div class="field">
                <label for="orden">Ordenar por</label>
                <select id="orden" name="orden" data-autoenvio>
                    <option value="" {% if not f.orden or f.orden == 'recientes' %}selected{% endif %}>Más recientes</option>
                    <option value="salario" {% if f.orden == 'salario' %}selected{% endif %}>Mayor salario</option>
                    <option value="cierre" {% if f.orden == 'cierre' %}selected{% endif %}>Cierran pronto</option>
                </select>
            </div>
            <button class="btn btn-primary btn-buscar" type="submit">Buscar</button>
        </form>
    </section>

    {% for m in messages %}
        {% if 'sin_hoja_vida' not in m.tags %}<div class="msg {{ m.tags }}" role="status">{{ m }}</div>{% endif %}
    {% endfor %}

    <div class="zona-ofertas">

        {# Sin selección: tarjetas, como en el index público #}
        <div class="grid" id="vista-tarjetas">
            {% for o in pagina %}
            <article class="card card-oferta" data-detalle="of-{{ o.pk }}">
                <div class="card-top">
                    <div class="avatar">{{ o.empresa.nombre_comercial|slice:":2"|upper }}</div>
                    <div>
                        <div class="empresa">{{ o.empresa.nombre_comercial }}</div>
                        <div class="lugar">{{ o.empresa.ciudad }}, {{ o.empresa.departamento }}</div>
                    </div>
                    {% if o.pk in ya_postuladas %}<span class="estado on">Postulado</span>{% endif %}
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
                    <button type="button" class="btn btn-primary">Ver detalle</button>
                </div>
            </article>
            {% empty %}
            <div class="panel vacio-grid">
                <div class="od-vacio">
                    <h2>{% if hay_filtros %}Sin resultados{% else %}No hay ofertas disponibles{% endif %}</h2>
                    <p>{% if hay_filtros %}No hay ofertas que coincidan con los filtros. Prueba con otros o límpialos.{% else %}Vuelve pronto: las empresas publican ofertas nuevas cada día.{% endif %}</p>
                </div>
            </div>
            {% endfor %}
        </div>

        {# Con una oferta seleccionada: lista a la izquierda y detalle a la derecha #}
        <div class="maestro" id="vista-maestro" hidden>

            <section class="panel maestro-lista" aria-label="Lista de ofertas">
                <div class="panel-cab">
                    <div><h2>Ofertas</h2><p>Elige una para ver su detalle</p></div>
                    <button type="button" class="ver" data-deseleccionar>Ver todas</button>
                </div>
                <div class="lista-ofertas">
                    {% for o in pagina %}
                    <button type="button" class="item-oferta" data-detalle="of-{{ o.pk }}">
                        <span class="av">{{ o.empresa.nombre_comercial|slice:":2"|upper }}</span>
                        <span class="io-info">
                            <b>{{ o.nombre }}</b>
                            <span>{{ o.empresa.nombre_comercial }} · {{ o.empresa.ciudad }}</span>
                            <span class="io-sal">${{ o.salario|floatformat:"0g" }}</span>
                        </span>
                        {% if o.pk in ya_postuladas %}<span class="estado on">Postulado</span>{% endif %}
                    </button>
                    {% endfor %}
                </div>
            </section>

            <section class="panel maestro-detalle" id="detalle-oferta" aria-live="polite">
                {% for o in pagina %}
                <article class="oferta-det" id="of-{{ o.pk }}" hidden>
                    <header class="od-cab">
                        <span class="av">{{ o.empresa.nombre_comercial|slice:":2"|upper }}</span>
                        <div class="od-tit">
                            <h2>{{ o.nombre }}</h2>
                            <p class="od-emp">{{ o.empresa.nombre_comercial }} · {{ o.empresa.ciudad }}, {{ o.empresa.departamento }}</p>
                        </div>
                        {% if o.pk in ya_postuladas %}<span class="estado on">Postulado</span>{% endif %}
                        <button type="button" class="od-cerrar" data-deseleccionar aria-label="Cerrar detalle">
                            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>
                        </button>
                    </header>

                    <div class="od-salario">${{ o.salario|floatformat:"0g" }} <small>/ mes</small></div>
                    <div class="tags">
                        <span class="tag">{{ o.get_jornada_display }}</span>
                        {% if o.tiempo_horas %}<span class="tag">{{ o.tiempo_horas }} horas</span>{% endif %}
                        <span class="tag hot">{{ o.get_tipo_contrato_display }}</span>
                    </div>

                    <dl class="datos od-datos">
                        <div><dt>Publicada</dt><dd>Hace {{ o.fecha_creacion|timesince }}</dd></div>
                        <div><dt>Cierra</dt><dd>{{ o.fecha_cierre|date:"j M Y" }}</dd></div>
                        <div><dt>Empresa</dt><dd>{{ o.empresa.nombre_comercial }}</dd></div>
                        <div><dt>Ubicación</dt><dd>{{ o.empresa.ciudad }}, {{ o.empresa.departamento }}</dd></div>
                        <div class="completo"><dt>Dirección del puesto</dt><dd>{{ o.direccion }}</dd></div>
                    </dl>

                    <div class="od-bloque">
                        <h3>Descripción</h3>
                        <p>{{ o.descripcion|linebreaksbr }}</p>
                    </div>
                    <div class="od-bloque">
                        <h3>Requisitos</h3>
                        <p>{{ o.requisitos|linebreaksbr }}</p>
                    </div>

                    <div class="od-acc">
                        {% if o.pk in ya_postuladas %}
                            <span class="ya-postulado">Ya te postulaste a esta oferta</span>
                        {% else %}
                            <form method="post" action="{% url 'postular' o.pk %}" data-postular{% if not tiene_hoja_vida %} data-sin-hv{% endif %}>
                                {% csrf_token %}
                                <input type="hidden" name="next" value="{{ request.get_full_path }}#of-{{ o.pk }}">
                                <button type="submit" class="btn btn-primary">Postularme</button>
                            </form>
                        {% endif %}
                    </div>
                </article>
                {% endfor %}
            </section>

        </div>

        {% if pagina.paginator.num_pages > 1 %}
        <div class="pag-ofertas">
            {% if pagina.has_previous %}<a class="btn btn-outline btn-sm" href="?{{ qs }}{% if qs %}&{% endif %}page={{ pagina.previous_page_number }}">Anterior</a>{% endif %}
            <span>Página {{ pagina.number }} de {{ pagina.paginator.num_pages }}</span>
            {% if pagina.has_next %}<a class="btn btn-outline btn-sm" href="?{{ qs }}{% if qs %}&{% endif %}page={{ pagina.next_page_number }}">Siguiente</a>{% endif %}
        </div>
        {% endif %}

    </div>
</div>

<dialog id="modal-hv" class="modal" data-abrir="{% for m in messages %}{% if 'sin_hoja_vida' in m.tags %}1{% endif %}{% endfor %}">
    <h2>Primero sube tu hoja de vida</h2>
    <p>Para postularte a una oferta necesitas tener tu hoja de vida cargada. Súbela desde tu perfil y luego vuelve a postularte.</p>
    <div class="modal-acc">
        <button type="button" class="btn btn-outline" id="hv-cerrar">Ahora no</button>
        <a href="{% url 'aspirante_perfil' %}" class="btn btn-primary">Ir a mi perfil</a>
    </div>
</dialog>
{% endblock %}

{% block js %}
<script>
    var vistaTarjetas = document.getElementById('vista-tarjetas');
    var vistaMaestro = document.getElementById('vista-maestro');
    var panelDetalle = document.getElementById('detalle-oferta');
    var tarjetas = document.querySelectorAll('.card-oferta');
    var items = document.querySelectorAll('.item-oferta');
    var detalles = document.querySelectorAll('.oferta-det');
    var actual = '';

    /* Los filtros de lista se aplican al cambiarlos */
    document.querySelectorAll('[data-autoenvio]').forEach(function (s) {
        s.addEventListener('change', function () { s.form.submit(); });
    });

    /* Sin selección se ven las tarjetas; al elegir una, lista a la izquierda y detalle a la derecha */
    function esMovil() { return window.matchMedia('(max-width: 960px)').matches; }

    function seleccionar(id, desplazar) {
        var veniaDeTarjetas = vistaMaestro.hidden;
        actual = id;
        vistaTarjetas.hidden = true;
        vistaMaestro.hidden = false;
        items.forEach(function (i) {
            var activa = i.dataset.detalle === id;
            i.classList.toggle('activa', activa);
            i.setAttribute('aria-current', activa ? 'true' : 'false');
        });
        detalles.forEach(function (d) { d.hidden = d.id !== id; });
        history.replaceState(null, '', '#' + id);

        if (desplazar) {
            var destino = esMovil() ? panelDetalle : (veniaDeTarjetas ? vistaMaestro : null);
            if (destino) destino.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    }

    function deseleccionar() {
        if (vistaMaestro.hidden) return;
        var previa = actual;
        actual = '';
        items.forEach(function (i) { i.classList.remove('activa'); i.setAttribute('aria-current', 'false'); });
        detalles.forEach(function (d) { d.hidden = true; });
        vistaMaestro.hidden = true;
        vistaTarjetas.hidden = false;
        history.replaceState(null, '', window.location.pathname + window.location.search);
        var boton = document.querySelector('.card-oferta[data-detalle="' + previa + '"] button');
        if (boton) boton.focus();
    }

    tarjetas.forEach(function (t) {
        t.addEventListener('click', function () { seleccionar(t.dataset.detalle, true); });
    });

    items.forEach(function (i) {
        i.addEventListener('click', function () {
            if (i.classList.contains('activa')) deseleccionar();
            else seleccionar(i.dataset.detalle, true);
        });
    });

    document.querySelectorAll('[data-deseleccionar]').forEach(function (b) {
        b.addEventListener('click', deseleccionar);
    });

    document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && !document.querySelector('dialog[open]')) deseleccionar();
    });

    /* Sin hoja de vida no se puede postular: se avisa en un modal que lleva al perfil */
    var modalHv = document.getElementById('modal-hv');
    document.querySelectorAll('[data-postular]').forEach(function (f) {
        f.addEventListener('submit', function (e) {
            if (f.hasAttribute('data-sin-hv')) {
                e.preventDefault();
                modalHv.showModal();
            }
        });
    });
    document.getElementById('hv-cerrar').addEventListener('click', function () { modalHv.close(); });
    modalHv.addEventListener('click', function (e) { if (e.target === modalHv) modalHv.close(); });

    /* Si la dirección trae una oferta (al recargar o al volver de postularse), se abre seleccionada */
    var inicial = window.location.hash.slice(1);
    if (inicial && document.querySelector('.item-oferta[data-detalle="' + inicial + '"]')) {
        seleccionar(inicial, false);
    }
    if (modalHv.dataset.abrir) modalHv.showModal();
</script>
{% endblock %}
````

### `ObrasAIR/postulaciones/__init__.py`

> Archivo vacío.

### `ObrasAIR/postulaciones/apps.py`

````text
from django.apps import AppConfig


class PostulacionesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'postulaciones'
````

### `ObrasAIR/postulaciones/admin.py`

````text
from django.contrib import admin
from .models import Postulacion

admin.site.register(Postulacion)
````

### `ObrasAIR/postulaciones/models.py`

````text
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

### `ObrasAIR/postulaciones/views.py`

````text
from django.shortcuts import render

# Create your views here.
````

### `ObrasAIR/postulaciones/tests.py`

````text
from django.test import TestCase

# Create your tests here.
````

### `ObrasAIR/postulaciones/migrations/__init__.py`

> Archivo vacío.

### `ObrasAIR/postulaciones/migrations/0001_initial.py`

````text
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

### `ObrasAIR/usuarios/static/usuarios/img/logo.png`

> Archivo binario omitido: logo.png (76 KB).

### `ObrasAIR/db.sqlite3`

> Archivo binario omitido: db.sqlite3 (resto histórico de SQLite, sin uso).

