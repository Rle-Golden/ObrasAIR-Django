# Contexto del proyecto ObrasAIR (para agentes de IA)

> Documento de traspaso. Describe qué es el proyecto, cómo se ejecuta, cómo está
> organizado y qué trampas tiene. **No es código**: si algo aquí contradice al
> código, manda el código (y conviene actualizar este archivo).
>
> 📦 **Documento completo y autocontenido:** [`TRASPASO_COMPLETO.md`](TRASPASO_COMPLETO.md).
> Incluye todo el detalle (modelo de datos, rutas, formularios, plantillas,
> backlog y **el código fuente íntegro de los 50 archivos de texto**), pensado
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
| Administrador | `Administrador` | Entra al panel `/panel/`, ve KPIs y edita su perfil |
| Representante de empresa | `Representante de empresa` | Se registra junto con su empresa; **aún no tiene panel** |
| Aspirante | `Aspirante` | Navega ofertas y se postula |

Los valores de rol se comparan con **strings literales** en vistas y plantillas
(`'Administrador'`, `'Aspirante'`, `'Representante de empresa'`). Si se renombran,
hay que buscar todas las comparaciones.

---

## 2. Cómo se ejecuta

```
ObrasAIR-Django/                        <- raíz del repo
├── AGENTS.md                           <- este documento
├── README.md                           <- presentación e instalación manual
├── requirements.txt                    <- dependencias (Django 5.0.2, PyMySQL, ...)
├── venv/                               <- entorno virtual Python 3.14.6 (no se versiona)
└── ObrasAIR/                           <- proyecto Django (aquí se ejecutan los comandos)
    ├── manage.py                       <- CLI de Django
    ├── reset_db.py                     <- DESTRUCTIVO: dropea y recrea la BD obras_air
    ├── database_obrasair.sql           <- diseño SQL antiguo, NO coincide con los modelos
    ├── db.sqlite3                      <- resto histórico de SQLite, sin uso
    ├── ObrasAIR/                       <- paquete de configuración
    │   ├── __init__.py                 <- parche PyMySQL (install_as_MySQLdb + version_info)
    │   ├── settings.py                 <- apps, BD MySQL, auth, estáticos, i18n
    │   ├── urls.py                     <- /admin/ y include('usuarios.urls')
    │   ├── asgi.py                     <- entrada ASGI
    │   └── wsgi.py                     <- entrada WSGI
    ├── usuarios/                       <- APP PRINCIPAL: toda la lógica de negocio
    │   ├── __init__.py
    │   ├── admin.py                    <- vacío: Usuario/Rol/HojaVida NO están en /admin/
    │   ├── apps.py                     <- UsuariosConfig
    │   ├── forms.py                    <- RegistroForm (aspirante/empresa) y PerfilForm
    │   ├── models.py                   <- Rol, Usuario (AUTH_USER_MODEL), HojaVida
    │   ├── urls.py                     <- rutas: inicio, login, logout, registro, panel, postular
    │   ├── views.py                    <- IndexView, login, registro, panel admin, PostularView
    │   ├── tests.py                    <- stub vacío
    │   ├── migrations/
    │   │   ├── __init__.py
    │   │   └── 0001_initial.py         <- crea rol, usuario y hoja_vida
    │   ├── static/usuarios/
    │   │   ├── index_style.css         <- base visual compartida
    │   │   ├── index_dinamico.css      <- landing: filtros, tarjetas, paginación
    │   │   ├── inicio_sesion.css       <- login
    │   │   ├── registro.css            <- registro
    │   │   ├── admin.css               <- panel del administrador
    │   │   ├── perfil.css              <- perfil del administrador
    │   │   └── img/
    │   │       ├── logo.png            <- logo ObrasAIR
    │   │       ├── hero.svg            <- ilustración del hero
    │   │       └── login.svg           <- ilustración del login
    │   └── templates/usuarios/
    │       ├── index.html              <- landing + buscador + ofertas + modal login
    │       ├── inicio_sesion.html      <- formulario de login
    │       ├── registro.html           <- registro con selector aspirante/empresa
    │       └── admin/
    │           ├── base_admin.html     <- layout del panel (navbar, banda, footer)
    │           ├── index.html          <- KPIs y listados recientes
    │           └── perfil.html         <- edición de perfil + eliminar cuenta
    ├── oferta_empleo/                  <- app de empresas/ofertas (solo modelos)
    │   ├── __init__.py
    │   ├── admin.py                    <- registra Empresa, RepresentanteEmpresa, OfertaEmpleo
    │   ├── apps.py                     <- OfertaEmpleoConfig
    │   ├── models.py                   <- Empresa, RepresentanteEmpresa, OfertaEmpleo
    │   ├── views.py                    <- vacío (sin lógica)
    │   ├── tests.py                    <- stub vacío
    │   └── migrations/
    │       ├── __init__.py
    │       └── 0001_initial.py         <- crea empresa, representante_empresa, oferta_empleo
    └── postulaciones/                  <- app de postulaciones (solo modelos)
        ├── __init__.py
        ├── admin.py                    <- registra Postulacion
        ├── apps.py                     <- PostulacionesConfig
        ├── models.py                   <- Postulacion (estados + unique usuario/oferta)
        ├── views.py                    <- vacío (la acción vive en usuarios.views.PostularView)
        ├── tests.py                    <- stub vacío
        └── migrations/
            ├── __init__.py
            └── 0001_initial.py         <- crea postulacion
```

Carpetas generadas que se omiten arriba: `__pycache__/` (bytecode versionado por
error), `.git/` y el interior de `venv/` (miles de archivos de dependencias).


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
- `ObrasAIR/db.sqlite3` **no se usa** (es un resto de cuando el proyecto arrancó
  con SQLite). No cambiar `DATABASES` a sqlite por comodidad.
- `reset_db.py` **borra y recrea** la base `obras_air` (pide contraseña por consola).
  Es destructivo: no ejecutarlo sin confirmación del usuario.
- `database_obrasair.sql` es un **diseño SQL antiguo y desactualizado**: los
  nombres de columnas y las claves foráneas NO coinciden con los modelos
  (`nit_empresa`, `id_oferta_empleo`, `estado_oferta`, `hoja_vida` por
  `numero_documento`, enums con etiquetas largas, etc.). La fuente de verdad del
  esquema son **las migraciones de Django**, no ese `.sql`.

### Dependencias

`requirements.txt` (raíz): Django 5.0.2, PyMySQL 1.2.4, asgiref, sqlparse,
tzdata, y `cryptography`/`cffi`/`pycparser` (necesarias para autenticación
`caching_sha2_password` de MySQL moderno).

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
  - `createsuperuser` pedirá además: tipo_documento, numero_documento,
    primer_nombre, primer_apellido, telefono y direccion (son `REQUIRED_FIELDS`).
- **`HojaVida`** → tabla `hoja_vida`. OneToOne con `Usuario`
  (`related_name='hoja_vida'`), `archivo` (`upload_to='hojas_vida/'`),
  `nombre_archivo`, `fecha_subida`. **Aún no hay formulario, vista ni plantilla
  que la use, y no existe `MEDIA_ROOT`/`MEDIA_URL`.** Es el mayor pendiente.

### `oferta_empleo`

- **`Empresa`** → `empresa`. `nit` (único), `nombre_comercial`, `razon_social`,
  `departamento`, `ciudad`, `telefono`, `email`, `direccion`, `activa`.
- **`RepresentanteEmpresa`** → `representante_empresa`. FK `usuario`, FK
  `empresa` (`related_name='representantes'`), `cargo`, `activo`. Restricción
  única `(usuario, empresa)`.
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
  Restricción única `(usuario, oferta)` → no se puede postular dos veces.

---

## 4. Rutas y vistas

`ObrasAIR/ObrasAIR/urls.py` incluye solo `admin/` y `usuarios.urls`. Las apps
`oferta_empleo` y `postulaciones` **no tienen `urls.py`** ni vistas propias
(sus `views.py` son plantillas vacías). Toda la lógica vive en `usuarios/views.py`.

| URL | Nombre | Vista | Acceso |
|---|---|---|---|
| `/` | `inicio` | `IndexView` | Público |
| `/iniciar-sesion/` | `login` | `InicioSesionView` (LoginView) | Público |
| `/cerrar-sesion/` | `logout` | `LogoutView` (POST) | Autenticado |
| `/registro/` | `registro` | `RegistroView` | Público |
| `/panel/` | `admin_index` | `AdminIndexView` | Solo Administrador |
| `/panel/perfil/` | `admin_perfil` | `PerfilAdminView` | Solo Administrador |
| `/panel/perfil/eliminar/` | `admin_eliminar_cuenta` | `EliminarCuentaView` (POST) | Solo Administrador |
| `/ofertas/<pk>/postular/` | `postular` | `PostularView` (POST) | Autenticado + Aspirante |
| `/admin/` | — | Django admin | `is_staff` |

### Comportamiento clave

- **`IndexView`** (la segunda definición del archivo; la primera quedó muerta):
  lista ofertas con `activa=True`, `empresa__activa=True` y
  `fecha_cierre >= ahora`. Filtros por texto (`q` en nombre/descripción/empresa),
  ciudad, jornada, tipo de contrato (múltiple) y rango salarial
  (`bajo` < 1.5M, `medio` 1.5–3M, `alto` > 3M). Orden: recientes / salario /
  cierre. Paginación de 6. Calcula `ya_postuladas` para el usuario.
- **`InicioSesionView`**: si es Administrador redirige a `admin_index`; el resto a
  `inicio`. Respeta `next` si es seguro.
- **`RegistroView`** + **`RegistroForm`**: un solo formulario para aspirante y
  empresa; el rol se elige con un `HiddenInput` que cambia por JS
  (`registro.html`). Si el rol es `Representante de empresa`, crea
  `Usuario` + `Empresa` + `RepresentanteEmpresa` en una transacción. Valida
  documento (5–12 dígitos), celular (10 dígitos empezando en 3), solo letras en
  nombres, email único (case-insensitive), NIT único, y usa los validadores de
  contraseña de Django. Al registrarse, inicia sesión automáticamente.
- **`PostularView`**: solo `POST`. Exige rol Aspirante; usa `get_or_create` para
  evitar duplicados; valida `next` con `url_has_allowed_host_and_scheme`.
- **`EliminarCuentaView`**: impide borrar la última cuenta de Administrador.
- **`SoloAdminMixin`**: `UserPassesTestMixin` que exige
  `user.rol.tipo_rol == 'Administrador'`. Anónimos van al login; autenticados sin
  permiso reciben 403.

### Panel de administración propio (`/panel/`)

- `usuarios/admin/base_admin.html`: layout del panel (navbar con enlaces
  temporales `href="#"` para Ofertas, Usuarios y Empresas).
- `usuarios/admin/index.html`: KPIs (usuarios, empresas, ofertas activas,
  postulaciones), últimas 5 ofertas/usuarios/empresas y distribución por rol.
- `usuarios/admin/perfil.html`: edición de datos personales con modo
  lectura/edición por JS y modal para eliminar la cuenta.

El **Django admin** (`/admin/`) solo tiene registrados `Empresa`,
`RepresentanteEmpresa`, `OfertaEmpleo` y `Postulacion`.
`usuarios/admin.py` está **vacío**, así que `Usuario`, `Rol` y `HojaVida` no se
gestionan desde `/admin/`.

---

## 5. Plantillas y estáticos

Plantillas en `usuarios/templates/usuarios/` (no hay carpeta global de
templates; `APP_DIRS=True`):

- `index.html`: landing + buscador + listado de ofertas + modal de login.
- `inicio_sesion.html`: login con mostrar/ocultar contraseña.
- `registro.html`: registro con selector aspirante/empresa.
- `admin/base_admin.html`, `admin/index.html`, `admin/perfil.html`.

Estáticos en `usuarios/static/usuarios/`: `index_style.css` (base), 
`index_dinamico.css`, `inicio_sesion.css`, `registro.css`, `admin.css`,
`perfil.css`, y `img/` (`logo.png`, `hero.svg`, `login.svg`).

Convenciones visuales: CSS plano con variables, clases en español
(`.campo`, `.btn`, `.panel`, `.fila`), iconos SVG inline, sin dependencias
externas. `STATIC_URL = 'static/'` (sin barra inicial) y no hay
`STATICFILES_DIRS`.

---

## 6. Estado actual: qué funciona y qué falta

**Funciona**

- Landing con búsqueda, filtros, orden y paginación.
- Registro de aspirantes y de empresas (con su representante).
- Login/logout por email.
- Postulación de aspirantes (con anti-duplicados).
- Panel de administrador con métricas y edición/borrado de su cuenta.
- Django admin para empresas, ofertas y postulaciones.

**Pendiente / incompleto** (no prometer que existe)

- Panel para **Representante de empresa**: publicar/editar/cerrar ofertas y ver
  postulantes. Hoy no existe; al iniciar sesión una empresa cae en `inicio`.
- Panel/sección para **Aspirante**: "mis postulaciones" y estado del proceso.
- **Hoja de vida**: falta `MEDIA_ROOT`/`MEDIA_URL`, formulario, vista, plantilla
  y validación de PDF/DOC/DOCX (el README ya promete esa función).
- **Gestión de postulaciones** por parte de la empresa (cambiar `estado`).
- Enlaces `href="#"` del panel y del footer (términos, privacidad, FAQ,
  "¿Olvidaste tu contraseña?", "Ver todas", "Gestionar empresas").
- Tests: los tres `tests.py` son stubs vacíos.
- `HojaVida` y `Rol.estado_rol` / `RepresentanteEmpresa.activo` no se usan aún.

---

## 7. Trampas conocidas (leer antes de editar)

1. **Duplicados en `usuarios/views.py` y `ObrasAIR/urls.py`.** Hay dos
   definiciones de `IndexView` y dos listas `urlpatterns`; gana la última. No
   "arreglar" borrando a ciegas: la primera versión es código muerto y la
   segunda es la real. También hay imports repetidos. Si se limpia, hacerlo en
   un commit aparte y probar la landing.
2. **Nombres de columnas personalizados.** Muchos campos usan `db_column`
   (`email_usuario`, `password_usuario`, `estado_usuario`, `usuario_id_rol`,
   `id_usuario`, `ruta_archivo`). Cambiar el nombre del campo sin migración
   rompe la BD. Cualquier cambio de modelo exige `makemigrations` + `migrate`.
3. **`db.sqlite3` es basura histórica.** No lo uses ni lo borres sin avisar.
4. **`database_obrasair.sql` no refleja el esquema real.** No lo uses para
   escribir consultas ni migraciones.
5. **`__pycache__` y `db.sqlite3` están versionados** y no hay `.gitignore` en la
   raíz (solo dentro de `venv/`). Conviene añadir uno, pero es un cambio aparte.
6. **Credenciales y `SECRET_KEY` hardcodeadas**, `DEBUG=True`,
   `ALLOWED_HOSTS=[]`. No apto para producción tal cual.
7. **`LANGUAGE_CODE='en-us'` y `TIME_ZONE='UTC'`** con interfaz en español. Por
   eso los números usan separador anglosajón (`floatformat:"0g"` →
   `3,000,000`). Si se cambia a `es-CO`, revisar formatos de fecha/precio.
8. **`Empresa.activa` y `OfertaEmpleo.activa`** son borrado lógico; la landing
   filtra por ambas y por `fecha_cierre`. No basta con `activa=True`.
9. **La app `usuarios` concentra todo.** Antes de crear vistas en
   `oferta_empleo`/`postulaciones`, decidir si se mantiene esa organización o se
   migra la lógica a cada app (hoy no hay `urls.py` en ellas).
10. **El repo está a medio commitear**: hay archivos modificados y sin seguimiento
    (`forms.py`, `static/`, plantillas nuevas, `requirements.txt`). Revisar
    `git status` antes de trabajar y no hacer `git add -A` a ciegas (arrastraría
    `__pycache__`, `db.sqlite3` y `venv`).
11. **Rama única `main`.** No hay flujo de ramas definido.

---

## 8. Convenciones de trabajo

- Código, comentarios, textos de UI, mensajes y nombres de tablas/columnas en
  **español**.
- Vistas basadas en clases cuando hay formularios/login
  (`FormView`, `LoginView`, `UpdateView`, `TemplateView`); funciones para la
  landing y acciones simples (`IndexView`, `PostularView` es `View`).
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
> email con roles Administrador / Representante de empresa / Aspirante. Toda la
> lógica está en la app `usuarios`; `oferta_empleo` y `postulaciones` solo tienen
> modelos. Ejecuta los comandos desde `ObrasAIR/` con el `venv` de la raíz. La
> fuente de verdad del esquema son las migraciones (ignora
> `database_obrasair.sql` y `db.sqlite3`). No toques `pymysql.version_info` en
> `ObrasAIR/__init__.py`. Antes de cambiar algo, lee `AGENTS.md` completo y revisa
> `git status`; hay código duplicado en `usuarios/views.py` y `urls.py`.
