# Contexto del proyecto ObrasAIR (para agentes de IA / Claude)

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

El proyecto tiene tres apps y **el negocio vive en dos de ellas**:

| App | Responsabilidad | Peso |
|---|---|---|
| `usuarios` | Cuentas, roles, autenticación, paneles (admin/aspirante/empresa), hoja de vida y casi todas las vistas | La más grande |
| **`oferta_empleo`** | **Empresas, representantes, solicitudes de vínculo y ofertas** | Modelos + reglas + vistas admin y gestión de ofertas |
| **`postulaciones`** | **Postulaciones de aspirantes y empresas** | Modelo, vistas, rutas y plantillas |

Si una tarea toca empresas, ofertas o postulaciones, **empieza por leer §5 y
§6** de este documento: ahí está el detalle de esas dos apps y las trampas que
más tiempo cuestan.

### Roles (`usuarios.Rol.Tipo`)

| Rol | Valor exacto en BD | Qué hace hoy |
|---|---|---|
| Administrador | `Administrador` | Panel `/panel/`: métricas, ofertas, usuarios (con PDF), empresas y su perfil |
| Representante de empresa | `Representante de empresa` | Panel `/empresa/`: inicio, ofertas, postulaciones, gestión y perfil |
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
    ├── oferta_empleo/                  <- DOMINIO: empresas, ofertas y solicitudes
    │   ├── admin.py                    <- registra Empresa, RepresentanteEmpresa,
    │   │                                  OfertaEmpleo y SolicitudVinculo
    │   ├── models.py                   <- Empresa, RepresentanteEmpresa, SolicitudVinculo, OfertaEmpleo
    │   ├── forms.py                    <- formulario de ofertas con cargos agrupados
    │   ├── reglas.py                   <- vínculo activo, representante principal, solicitudes
    │   ├── views.py                    <- administración y publicación/gestión de ofertas de empresa
    │   ├── urls.py                     <- /panel/ofertas/ y /empresa/ofertas/
    │   ├── migrations/                 <- 0001_initial + 0002_solicitudvinculo
    │   └── templates/
    │       ├── aspirante/ofertas.html            <- la renderiza AspiranteOfertasView (usuarios)
    │       ├── oferta_empleo/admin/ofertas.html  <- la renderiza AdminOfertasView
    │       └── oferta_empleo/empresa/ofertas.html <- la renderiza EmpresaOfertasView
    └── postulaciones/                  <- DOMINIO: seguimiento de postulaciones
        ├── models.py                   <- Postulacion (estado + único usuario/oferta)
        ├── admin.py                    <- registra Postulacion en /admin/
        ├── views.py                    <- listados, estados, CV y reportes
        ├── urls.py                     <- rutas de aspirante y representante de empresa
        ├── tests.py
        ├── migrations/0001_initial.py
        └── templates/postulaciones/empresa/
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

### `oferta_empleo` (detalle en §5)

- **`Empresa`** → `empresa`. `nit` (`BigIntegerField`, único), `nombre_comercial`
  (50), `razon_social` (150), `departamento` (40), `ciudad` (60), `telefono`
  (`BigIntegerField`), `email` (120), `direccion` (120), `activa` (borrado
  lógico). `__str__` devuelve `nombre_comercial`.
- **`RepresentanteEmpresa`** → `representante_empresa`. FK `usuario` (sin
  `related_name` → `representanteempresa_set`), FK `empresa`
  (`related_name='representantes'`), `cargo` (50), `activo`. Único
  `(usuario, empresa)` → `representante_unico`. `activo` ya se usa: solo los
  vínculos activos cuentan para el panel y para elegir al representante
  principal.
- **`SolicitudVinculo`** → `solicitud_vinculo`. FK `usuario`
  (`related_name='solicitudes_vinculo'`), FK `empresa`
  (`related_name='solicitudes'`), `cargo` (50), `estado`
  (`pendiente`/`aprobada`/`rechazada`, por defecto `pendiente`),
  `fecha_solicitud` (`auto_now_add`), `fecha_respuesta` (nullable),
  `respondido_por` (FK `Usuario`, `SET_NULL`, `solicitudes_respondidas`).
  `Meta`: `db_table='solicitud_vinculo'`, `ordering=['-fecha_solicitud']`,
  índice `(usuario, empresa)` → `solicitud_vinculo_idx`. **No** hay índice único
  de pendientes: MySQL no soporta índices parciales y se valida en los
  formularios.
- **`OfertaEmpleo`** → `oferta_empleo`. FK `empresa` (`related_name='ofertas'`),
  `nombre` (120), `descripcion` (`TextField`, 400), `requisitos`
  (`TextField`, 200), `jornada` (`completo`/`medio`/`horas`), `tiempo_horas`
  (entero nullable; solo tiene sentido con `jornada='horas'`), `tipo_contrato`
  (`fijo`/`indefinido`/`servicios`/`obra`/`aprendizaje`), `salario`
  (`BigIntegerField`), `direccion` (125), `fecha_creacion` (`auto_now_add`),
  `fecha_cierre`, `activa`. **Sin `Meta.ordering`**: ordena explícitamente en
  cada vista.

### `postulaciones` (detalle en §6)

- **`Postulacion`** → `postulacion`. FK `usuario`
  (`related_name='postulaciones'`, `CASCADE`), FK `oferta`
  (`related_name='postulaciones'`, `CASCADE`), `estado`
  (`enviada`/`en_revision`/`preseleccionada`/`entrevista`/`rechazada`/`contratado`/`retirada`,
  por defecto `enviada`), `fecha_postulacion` (`auto_now_add`),
  `fecha_actualizacion` (`auto_now`). Único `(usuario, oferta)` →
  `postulacion_unica`: no se puede postular dos veces. **No hay máquina de
  estados** ni historial de cambios.

---

## 4. Rutas y vistas

`ObrasAIR/ObrasAIR/urls.py` incluye `admin/`, `usuarios.urls`,
`oferta_empleo.urls` y `postulaciones.urls`. La mayoría de rutas de paneles vive
en `usuarios.urls`; `oferta_empleo.urls` aporta las de administración y gestión
de ofertas, y `postulaciones.urls` las de seguimiento de postulaciones. La acción
de postularse a una oferta sigue en `PostularView` (`usuarios.views`).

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
| `/empresa/ofertas/` | `empresa_ofertas` | `EmpresaOfertasView` | Representante de empresa |
| `/empresa/ofertas/crear/` | `empresa_oferta_crear` | `EmpresaOfertaCrearView` (POST) | Representante de empresa |
| `/empresa/ofertas/<pk>/editar/` | `empresa_oferta_editar` | `EmpresaOfertaEditarView` (POST) | Representante de empresa |
| `/empresa/ofertas/<pk>/estado/` | `empresa_oferta_estado` | `EmpresaOfertaEstadoView` (POST) | Representante de empresa |
| `/empresa/ofertas/<pk>/eliminar/` | `empresa_oferta_eliminar` | `EmpresaOfertaEliminarView` (POST) | Representante de empresa |
| `/empresa/gestion/` | `empresa_gestion` | `EmpresaGestionView` (GET/POST) | Representante de empresa |
| `/empresa/perfil/` | `empresa_perfil` | `EmpresaPerfilView` | Representante de empresa |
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
- **`EmpresaGestionView`**: los representantes activos consultan los datos de
  su empresa; solo el representante principal puede editarlos y responder
  solicitudes.
- **`EmpresaOfertasView`**: lista ofertas del mercado o las de la propia empresa,
  con filtros y paginación. Las vistas asociadas permiten crear, editar, cerrar,
  reabrir y eliminar ofertas propias.
- **`OfertaEmpleoForm`**: ofrece un selector de cargos de construcción agrupados
  desde labores de apoyo hasta puestos profesionales y especializados. Al editar,
  conserva como opción el nombre de una oferta antigua que no esté en el listado.
- **`SolicitudResponderView`**: aprobar crea/activa el `RepresentanteEmpresa` y
  cambia el rol del solicitante a `Representante de empresa`; rechazar lo deja
  como `Aspirante` y permite reintentar.
- **`SoloAdminMixin` / `SoloAspiranteMixin` / `SoloRepresentanteMixin`**:
  `UserPassesTestMixin` que exigen `rol.tipo_rol`. Anónimos van al login;
  las vistas de aspirante/empresa redirigen a la página del rol actual si cambió.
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

- `usuarios/empresa/base_empresa.html`: layout con navbar enlazado a Inicio,
  Ofertas, Postulaciones, Gestión de la empresa (badge de pendientes) y Mi perfil.
- `usuarios/empresa/index.html`: KPIs de la empresa, postulaciones recientes,
  ofertas y distribución por estado; enlaces a las listas y aviso con enlace a la
  gestión si hay solicitudes.
- `usuarios/empresa/gestion.html`: edición de los datos de la empresa (`EmpresaForm`,
  NIT en solo lectura) y bandeja lateral de solicitudes con "Ver datos",
  "Aprobar" y "Rechazar". Solo el representante principal puede modificar los
  datos o responder solicitudes.
- `oferta_empleo/templates/oferta_empleo/empresa/ofertas.html`: consulta del
  mercado, listado de ofertas propias, filtros, publicación, edición, cierre,
  reapertura y eliminación.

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
- Panel de empresa: inicio, ofertas (publicar, editar, cerrar/reabrir y
  eliminar), postulaciones, gestión y perfil.
- Django admin para empresas, representantes, ofertas, postulaciones y
  solicitudes.

**Pendiente / incompleto** (no prometer que existe)

- Página **"mis postulaciones"** del aspirante (hoy solo el resumen del inicio y
  el enlace `#` de la navbar).
- **Gestión de postulaciones** por parte de la empresa (cambiar `estado`).
- Recuperación de contraseña, páginas legales/FAQ y algunos enlaces `#`
  ("Ver todas" del inicio admin y "Postulaciones" del aspirante).
- Enlace al panel del aspirante desde la landing.
- Notificación por correo de solicitudes (solo badge/bandeja in-app).
- Servido directo de `/media/` (la CV se sirve por `HojaVidaVerView`).
- Tests: hay pruebas enfocadas de rutas de ofertas, registro y permisos; faltan
  pruebas de integración con base de datos para los flujos completos.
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
    `requirements.txt`. **Ver §9 (Reportes PDF)**: es el patrón a clonar para
    cualquier reporte nuevo.
11. **`HojaVida.archivo` requiere `uuid`** (ya importado). Si se toca
    `ruta_hoja_vida`, mantener el `import uuid`.
12. **`PostularView` exige hoja de vida**; si se prueba la postulación sin CV,
    redirige con el mensaje `sin_hoja_vida` (no crea la postulación).
13. **`AspiranteOfertasView` vive en `usuarios/views.py`** pero su plantilla en
    `oferta_empleo/templates/aspirante/ofertas.html` (funciona por `APP_DIRS`).
14. **La app `usuarios` concentra autenticación y paneles.** `oferta_empleo`
    contiene modelos, reglas y vistas de administración/gestión de ofertas;
    `postulaciones` contiene el modelo y las vistas de postulaciones.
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
- **Reportes PDF**: ver §9. Único sistema de reportes que funciona hoy es el
  reporte de usuarios; clonar `UsuariosPdfView` + `construir_pdf`, no inventar
  otro mecanismo ni otra librería.

---

## 9. Reportes (PDF): especificación y paso a paso para crear nuevos

> Esta sección está escrita **para Claude (o cualquier agente de IA)**. El único
> sistema de reportes que funciona hoy es el **reporte de usuarios en PDF**
> (panel de administración). Todo lo que sigue describe **exactamente** cómo
> está hecho ese reporte y sirve de **plantilla** para crear reportes nuevos
> clonándolo. Si algo aquí contradice el código, manda el código.

### 9.1. Qué funciona hoy (único sistema de reportes)

Reporte **"Reporte de usuarios"** (PDF) del panel de administrador:

- **URL:** `/panel/usuarios/pdf/` (método **GET**, solo lectura).
- **Nombre de ruta:** `admin_usuarios_pdf`, registrado en
  `ObrasAIR/usuarios/urls.py`:
  `path('panel/usuarios/pdf/', UsuariosPdfView.as_view(), name='admin_usuarios_pdf')`.
- **Vista:** `UsuariosPdfView(SoloAdminMixin, View)`, `def get(self, request)`,
  en `ObrasAIR/usuarios/views.py`. **No** se usa `FormView`/`TemplateView`; no
  renderiza plantilla HTML; devuelve el PDF directamente.
- **Acceso:** `SoloAdminMixin` (`UserPassesTestMixin`, exige
  `rol.tipo_rol == 'Administrador'`, §4). Anónimos → login; autenticados sin
  rol Administrador → **403**. No se confía en parámetros del cliente (§8).
- **Librería:** **`reportlab` `5.1.2`** (`requirements.txt`, **Django 5.0.2**;
  trampa §7.10). No hay otra librería de reportes, no hay WeasyPrint, no se usa
  `django.contrib.admin` ni `xhtml2pdf`. **No añadir dependencias.**
  API **Platypus**: `SimpleDocTemplate`, `Paragraph`, `Spacer`, `Table`,
  `TableStyle`, `ParagraphStyle`, `colors`, `A4`, `landscape`, `cm`
  (`reportlab.lib`, `reportlab.lib.pagesizes`, `reportlab.lib.styles`,
  `reportlab.lib.units`, `reportlab.platypus`). Los imports ya existen al tope
  de `usuarios/views.py`; `BytesIO` (`io`) y `escape` (`xml.sax.saxutils`)
  también.
- **Generador:** `construir_pdf(filas, filtros_texto, fecha, total)` en
  `usuarios/views.py`. Construye el PDF en memoria con `BytesIO`, **nunca
  escribe a disco**, no toca `MEDIA_ROOT`/`media/`, no crea migraciones.
- **Respuesta HTTP:** `HttpResponse(pdf_bytes, content_type='application/pdf')`
  + cabecera `Content-Disposition: inline; filename="reporte_usuarios_YYYYMMDD_HHMM.pdf"`
  (`inline` abre en el navegador; usar `attachment` para forzar descarga;
  nombre de archivo **ASCII**, con marca de tiempo `timezone.localtime()`
  `:%Y%m%d_%H%M`). No se envían `django.contrib.messages`, no hay redirección,
  **no se necesita `{% csrf_token %}`** (GET + no modifica nada).
- **Contenido de la tabla:** `filas` = lista de tuplas por usuario:
  `(u.get_full_name(), f'{sigla_documento(u)} {u.numero_documento}', u.email, u.rol.tipo_rol, ', '.join(mapa.get(u.pk, [])) or '-', 'Activo' if u.is_active else 'Inactivo')`.
  - `sigla_documento(u)`: saca la sigla `CC/CE/PA/PPT/PEP` de
    `get_tipo_documento_display()`.
  - `empresas_de(usuarios)`: **una sola consulta** a `RepresentanteEmpresa`
    (`select_related('empresa')`, `pk__in=[...]`) → mapa `{usuario_id: [nombres]}`;
    **patrón anti-N+1 a reutilizar**. Sin empresa → `'-'`.
  - **Sin paginación** en el reporte: `usuarios = list(usuarios)` exporta todo
    lo que coincide con los filtros; el `Paginator`/`page` es solo de la vista
    de lista `UsuariosAdminView`. **Orden:** `order_by('primer_nombre', 'primer_apellido')`.
- **Cabecera del PDF:** título `Reporte de usuarios`, subtítulo
  `ObrasAIR - Generado el %d/%m/%Y a las %H:%M` (`timezone.localtime()`, §7.8:
  `TIME_ZONE='UTC'`, `LANGUAGE_CODE='en-us'`, interfaz en español; `strftime`
  explícito, no `{% now %}`/`|date`, eso es de plantillas HTML),
  `<b>Filtros:</b> ...`, `<b>Total:</b> N usuario(s)`.
  `SimpleDocTemplate(..., title='Reporte de usuarios', author='ObrasAIR')`.
- **Estilo fijo (copiar literal):**
  - `pagesize=landscape(A4)`, márgenes `1.5*cm` / `1.5*cm` / `1.5*cm` / `1.6*cm`.
  - Colores: navy `#0D1F3C`, fog `#F7F9FC`, gris `#455A7A`, `#DCE3EE`, `#64748B`.
  - Fuentes base-14 `Helvetica` / `Helvetica-Bold` (sin TTF, **no** hay
    `STATICFILES_DIRS`, §5); acentos españoles (`á é í ó ú ñ ¿ ¡`) salen bien.
  - `titulo` 20/24, `normal` 9.5/13, `celda` 8.5/11, `cabeza` negrita blanca.
  - Tabla `Table(datos, colWidths=[6 * cm, 3.6 * cm, 6.4 * cm, 4 * cm, 4.5 * cm, 2.2 * cm], repeatRows=1)`
    (cabecera se repite en cada página; `colWidths` hay que ajustarlos a
    `landscape(A4)` = 29.7cm − 3cm márgenes = 26.7cm útiles; **multiplicar
    cada número por `cm`, no `[...]*cm`**; la suma no debe exceder el ancho útil
    o se recorta; `LEFTPADDING`/`RIGHTPADDING` no cuentan en `colWidths`).
  - `TableStyle`: `BACKGROUND (0,0)-(-1,0) navy`, `ROWBACKGROUNDS [white, fog]`,
    `LINEBELOW 0.4 #DCE3EE`, `VALIGN MIDDLE`, `TOP/BOTTOMPADDING 6`, `LEFTPADDING 7`.
  - Pie `pie(canvas, documento)` en `onFirstPage=` **y** `onLaterPages=`:
    `saveState`/`restoreState`, `Helvetica 8 #64748B`, izquierda
    `ObrasAIR - Reporte de usuarios`, derecha `Página {documento.page}`.
  - Resultado vacío: `Spacer` + `Paragraph('No hay usuarios con estos filtros.', normal)`.
- **Escapado (CRÍTICO):** `Paragraph` interpreta **mini-HTML** (`<b>`, `&`, `<`,
  `>`). **Toda celda** se envuelve `Paragraph(escape(str(x)), celda)` con
  `escape` de `xml.sax.saxutils`; el `filtros_texto` también `escape(...)`.
  Nunca insertar texto de usuario/BD crudo. Valores `None`/vacíos → `or '-'`.
  `drawString` del pie no escapa pero no recibe datos no confiables.
- **Números/fechas:** reportlab **no** aplica los filtros de Django
  (`floatformat`, `|date`, `|localize`, §7.8). Formatear **a mano** en Python
  (moneda COP sin decimales; el propio repo usa separador anglosajón `3,000,000`;
  `LANGUAGE_CODE='en-us'`); `salario` es `BigIntegerField`. Fechas con
  `timezone.localtime()` + `strftime`, no `django.utils.formats`. **Reportlab
  no sabe qué es un `Decimal`/`datetime` en una celda de `Paragraph`: pasar
  siempre `str`.**
- **Idioma:** código, comentarios, textos del PDF, nombres y mensajes en
  **español** (§8); nombres de campos/columnas de BD reales (§3, §7.3, no hay
  `es-CO`); conservar `db_column`, `related_name`, `db_table`.

### 9.2. Reutilizar los filtros del listado (no duplicar consultas)

El reporte de usuarios **no** tiene lógica de filtrado propia: reutiliza la
**misma función** que la vista de lista, sobre el **mismo `request.GET`**:

- `filtrar_usuarios(get)` (`usuarios/views.py`) devuelve `(usuarios, f)`.
  La llama `UsuariosAdminView` **y** `UsuariosPdfView`. **Regla:** extraer una
  función `filtrar_xxx(get)` compartida; **no** copiar el `.filter(...)` dentro
  de la vista PDF (recordar §7.1: ya hay duplicación histórica; no crear
  una tercera copia).
- `f` es un dict con claves `q`, `estado`, `rol`, `empresa`; `UsuariosPdfView` recibe el
  **querystring completo** que la página de lista tiene ahora (los mismos
  nombres de parámetro que el formulario `GET`, §4 `usuarios/admin/usuarios.html`):
  - `q`: `.strip()`, `icontains` sobre `primer_nombre`, `segundo_nombre`,
    `primer_apellido`, `segundo_apellido`, `email`, `numero_documento` (`Q(...)|`).
  - `estado`: `activos` → `is_active=True`; `inactivos` → `is_active=False`.
  - `rol`: solo si `f['rol'] in Rol.Tipo.values` (`Administrador`,
    `Representante de empresa`, `Aspirante`, strings literales §1; si no, se ignora).
  - `empresa`: `f['empresa'].isdigit()` → `pk__in=RepresentanteEmpresa.objects.filter(empresa_id=...).values_list('usuario_id', flat=True)`.
  - `select_related('rol')` base; orden fijo. `page` **no** entra en el reporte.
- **Validación de entrada (§8):** nunca `.filter(**request.GET)`, nunca `raw`;
  whitelist de valores (`in Rol.Tipo.values`, `.isdigit()`, `.strip()`),
  `get_object_or_404(Empresa, pk=...)`; no redirigir a `next` aquí; no confiar
  en rol enviado por el cliente (el mixin revalida contra BD).
- **Eco de filtros en la cabecera:** construir `partes` (lista) → `filtros_texto`
  = `'; '.join(partes) or 'ninguno (todos los usuarios)'`. En el reporte actual:
  `búsqueda "X"`, `estado: activos|inactivos`, `rol: X`, `empresa: NOMBRE`.
  `Total: N usuario(s)`. Para reportes nuevos, **documentar en el PDF qué
  filtros se aplicaron**.
- **Enlace en la plantilla** (`usuarios/admin/usuarios.html`, patrón a copiar):
  `<a href="{% url 'admin_xxx_pdf' %}{% if qs %}?{{ qs }}{% endif %}" class="btn btn-primary btn-pdf" target="_blank" rel="noopener">Generar reporte PDF</a>`
  - `qs` lo pone la vista de lista: `params = request.GET.copy(); params.pop('page', None); params.urlencode()`
    (sin `page`; URL-encoded; `qs` vacío → sin `?`). Misma `qs` para paginación.
  - **No `{% csrf_token %}`** (GET). `target="_blank"` + `rel="noopener"`.
  - Reutilizar clases `.btn .btn-primary .btn-pdf`; **sin CSS nuevo** (§8).
    Icono SVG inline opcional. Texto `Generar reporte PDF`.

### 9.3. Especificación técnica mínima de un reporte nuevo

Checklist que Claude debe cumplir antes de dar un reporte por hecho:

1. **Vista `View` clase**, `def get`, **solo lectura**, `GET`, sin `POST`, sin
   `{% csrf_token %}`, sin `messages`, sin `redirect`, sin escribir BD/disco.
2. **Permisos:** mixin de rol correcto (`SoloAdminMixin`, `SoloAspiranteMixin`,
   `SoloRepresentanteMixin`, §4; `Representante principal` §7.21 para panel
   empresa si aplica). Rol string literal.
3. **PDF válido:** `content_type='application/pdf'`, bytes de `BytesIO`,
   `Content-Disposition` con `filename="*.pdf"` + timestamp `%Y%m%d_%H%M`,
   `timezone.localtime()`. `inline` por defecto.
4. **ORM correcto (§3/§7.3):** nombres de campo Django (no `db_column`),
   `db_table` no se toca; **soft delete** §7.9 (`Empresa.activa`,
   `OfertaEmpleo.activa`, `RepresentanteEmpresa.activo`, `Usuario.is_active`):
   **decidir y documentar** si el reporte incluye inactivos; `activa=True` no
   basta en `OfertaEmpleo` (también `empresa__activa`, `fecha_cierre >= now`, §4).
   Estados de negocio (`Postulacion.estado`, `SolicitudVinculo.estado`, §3)
   filtrar explícitamente si aplica.
5. **Rendimiento:** sin N+1; `select_related`/`prefetch_related`; mapas en una
   consulta (`empresas_de`); `list(...)`; **sin paginador** en el export;
   `.count()`/`aggregate` si solo se necesitan totales.
6. **Filtros compartidos** `filtrar_xxx(get)` (§9.2); `qs` sin `page`.
7. **Escapado y robustez:** `escape(str(...))`, `or '-'`, `None`-safe,
   números/fechas formateados a mano (§9.1, §7.8).
8. **Estilo:** copiar estilos/colores/`TableStyle`/pie de `construir_pdf`;
   `repeatRows=1`; `onFirstPage`/`onLaterPages`; `landscape(A4)` (o A4 vertical
   si hay pocas columnas); `colWidths` que sumen el ancho útil; título +
   `Filtros:` + `Total:` + `Generado el...`; `title`/`author`.
9. **Dónde poner el código** (§7.14): hoy la lógica vive en
   `usuarios/views.py` y rutas en `usuarios/urls.py`. Para un reporte de otra
   app, crear la vista en `oferta_empleo/views.py` (o `postulaciones/views.py`)
   + ruta en su `urls.py`; `oferta_empleo` tiene `urls.py`, `postulaciones`
   **no** (§4); importar `reportlab` allí. **No** tocar `ObrasAIR/urls.py`.
10. **Ruta** con `{% url %}` nombrada `admin_<x>_pdf` (o `<rol>_<x>_pdf`); nombre
    único; **no** romper `ObrasAIR/urls.py` (dos `urlpatterns`, gana la última,
    §7.1) ni `usuarios/urls.py`. Orden `/panel/usuarios/pdf/` antes de
    `/panel/usuarios/<int:pk>/...` (`<int:pk>` no captura `pdf`, pero mantener convención).

### 9.4. Paso a paso para crear un reporte nuevo (clonando `UsuariosPdfView`)

Requisitos previos: revisar `git status` (§7.15; no `git add -A`); trabajar
desde `ObrasAIR/` con `venv` (`.\venv\Scripts\Activate.ps1`, §2); `reportlab`
instalado (`pip show reportlab`; `requirements.txt` §2); **`python manage.py
check`** en verde como punto de partida. Leer `usuarios/views.py`,
`usuarios/urls.py`, `usuarios/templates/usuarios/admin/usuarios.html` y §3/§4/§7.

1. **Elegir la fuente de datos.** QuerySet Django sobre modelos reales (§3);
   decidir filtros y soft delete (§9.3.4); `order_by(...)`; `select_related`.
   No tocar el esquema: no hace falta `makemigrations`/`migrate` para un reporte.
2. **Extraer/reutilizar el filtrado.** Crear `filtrar_xxx(get)` que devuelva
   `(queryset, f)` y usarla en **la vista de lista y en el PDF** (patrón
   `filtrar_usuarios`, §9.2). No duplicar `.filter()`. Preparar el eco de
   filtros `partes`/`filtros_texto`.
3. **Crear la vista.** `class XxxPdfView(SoloAdminMixin, View): def get(...)`
   (ajustar mixin). Construir `filas` (lista de tuplas/strings; `escape` se
   aplica en el generador; `or '-'`); `total = len(filas)`; `fecha =
   timezone.localtime()`; `pdf = construir_pdf_xxx(filas, filtros_texto, fecha, total)`;
   `respuesta = HttpResponse(pdf, content_type='application/pdf')`;
   `respuesta['Content-Disposition'] = f'inline; filename="reporte_xxx_{fecha:%Y%m%d_%H%M}.pdf"'`;
   `return respuesta`. `list(queryset)`.
4. **Crear el generador `construir_pdf_xxx(filas, filtros_texto, fecha, total)`.**
   Copiar `construir_pdf`: `BytesIO`; `SimpleDocTemplate`; `landscape(A4)`;
   márgenes; `title`/`author`; `historia = [Paragraph titulo, Spacer, Paragraph
   subtítulo, Paragraph Filtros, Paragraph Total, Spacer]`; `encabezados`;
   `datos = [[Paragraph(h, cabeza)...]]`; `datos.append([Paragraph(escape(str(x)), celda)...])`;
   `Table(colWidths=..., repeatRows=1)` + `TableStyle`; vacío; `def pie(...)`;
   `doc.build(historia, onFirstPage=pie, onLaterPages=pie)`; `return buffer.getvalue()`.
   Renombrar textos/footer; ajustar `colWidths`. (Si las columnas coinciden con
   las de usuarios se puede llamar a `construir_pdf`, pero **está codificada
   para 6 columnas de usuario**; clonar es más seguro.)
5. **Registrar la ruta.** En `usuarios/urls.py`:
   `path('panel/xxx/pdf/', XxxPdfView.as_view(), name='admin_xxx_pdf')` + añadir
   `XxxPdfView` al `from .views import (...)`. (O en `urls.py` de la app si se
   creó la vista en otra app, §9.3.9.) No tocar `ObrasAIR/urls.py`.
6. **Añadir el botón/enlace** en la plantilla del listado, al lado de los
   filtros: `{% url 'admin_xxx_pdf' %}{% if qs %}?{{ qs }}{% endif %}`,
   `target="_blank"`, `rel="noopener"`, clase `.btn-pdf`; **asegurar que la
   vista de lista pasa `qs`** (`request.GET.copy()`, `pop('page')`, `urlencode`)
   con los **mismos nombres de parámetro** que usa `filtrar_xxx`. Sin `{% csrf_token %}`.
7. **Filtros echo + totales + fecha** en la cabecera del PDF (§9.2); idioma
   español; números/fechas manuales (§9.1).
8. **Estilo** reutilizando `construir_pdf`; sin CSS nuevo; sin fuentes nuevas;
   sin tocar `requirements.txt`.
9. **Verificar (como Claude, no asumir):** `python manage.py check`;
   `python manage.py test`; `python manage.py runserver`, iniciar sesión como
   **Administrador**; abrir la página filtrada y comparar PDF vs pantalla;
   probar sin filtros, con filtros, con resultado **vacío**, con caracteres
   especiales (`&`, `<`, `>`, acentos, ñ) y con `qs` combinado; comprobar
   `Content-Type`, `Content-Disposition`, `Página N`, cabecera repetida;
   anónimo→login, no-admin→403; `page` ignorado; nombre de archivo. Reportar
   honestamente lo verificado y lo no verificado (p. ej. si MySQL no está
   arriba no se pudo `migrate`/probar el servidor).

### 9.5. Plantilla lista para copiar (para Claude)

Estructura **espejo** de `UsuariosPdfView` + `construir_pdf`, que hoy funciona.
Adaptar `Xxx`, `xxx`, columnas, filtros. Código, comentarios y textos en
español. `reportlab`, `BytesIO`, `escape`, `timezone`, `HttpResponse`, `View`,
`SoloAdminMixin` ya importados en `usuarios/views.py`; si va en otra app,
importarlos allí.

```python
# ObrasAIR/usuarios/views.py  (o views.py de la app correspondiente)

def filtrar_xxx(get):
    """Mismo filtro para la vista de lista y el reporte. Devuelve (queryset, f)."""
    f = {
        'q': get.get('q', '').strip(),
        # ... mismos nombres que el formulario GET de la lista ...
    }
    queryset = ModeloXxx.objects.select_related(...).order_by(...)  # campos reales, §3
    # ... aplicar filtros validados (whitelist, isdigit, Q(...)|, activa/is_active) ...
    return queryset, f


def construir_pdf_xxx(filas, filtros_texto, fecha, total):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=landscape(A4), title='Reporte XXX', author='ObrasAIR',
        leftMargin=1.5 * cm, rightMargin=1.5 * cm, topMargin=1.5 * cm, bottomMargin=1.6 * cm,
    )
    navy, fog = colors.HexColor('#0D1F3C'), colors.HexColor('#F7F9FC')
    titulo = ParagraphStyle('t', fontName='Helvetica-Bold', fontSize=20, textColor=navy, leading=24)
    normal = ParagraphStyle('n', fontName='Helvetica', fontSize=9.5, textColor=colors.HexColor('#455A7A'), leading=13)
    celda = ParagraphStyle('c', fontName='Helvetica', fontSize=8.5, leading=11, textColor=navy)
    cabeza = ParagraphStyle('h', parent=celda, fontName='Helvetica-Bold', textColor=colors.white)

    historia = [
        Paragraph('Reporte XXX', titulo),
        Spacer(1, 4),
        Paragraph(f'ObrasAIR - Generado el {fecha:%d/%m/%Y a las %H:%M}', normal),
        Paragraph(f'<b>Filtros:</b> {escape(filtros_texto)}', normal),
        Paragraph(f'<b>Total:</b> {total}', normal),
        Spacer(1, 12),
    ]

    encabezados = ['Columna 1', 'Columna 2', 'Columna 3']
    datos = [[Paragraph(h, cabeza) for h in encabezados]]
    for fila in filas:
        datos.append([Paragraph(escape(str(x)), celda) for x in fila])  # escape XML; or '-' si vacío

    tabla = Table(datos, colWidths=[9 * cm, 9 * cm, 8.7 * cm], repeatRows=1)  # ajustar; landscape(A4) - 3cm márgenes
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
        historia += [Spacer(1, 14), Paragraph('No hay resultados con estos filtros.', normal)]

    def pie(canvas, documento):
        canvas.saveState()
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(colors.HexColor('#64748B'))
        canvas.drawString(1.5 * cm, 0.9 * cm, 'ObrasAIR - Reporte XXX')
        canvas.drawRightString(landscape(A4)[0] - 1.5 * cm, 0.9 * cm, f'Página {documento.page}')
        canvas.restoreState()

    doc.build(historia, onFirstPage=pie, onLaterPages=pie)
    return buffer.getvalue()


class XxxPdfView(SoloAdminMixin, View):  # ajustar mixin de rol, §4
    def get(self, request):
        objetos, f = filtrar_xxx(request.GET)
        objetos = list(objetos)  # sin paginación; una consulta + mapas, sin N+1

        # ... construir mapas auxiliares en UNA consulta (patrón empresas_de) ...
        filas = [
            ('...', '...', '...')  # strings ya formateados; None -> '-'; números/fechas a mano
            for obj in objetos
        ]

        partes = []  # eco de filtros aplicados (usar f); ej. f'rol: {f["rol"]}'
        filtros_texto = '; '.join(partes) or 'ninguno (todo)'

        ahora = timezone.localtime()
        pdf = construir_pdf_xxx(filas, filtros_texto, ahora, len(filas))
        respuesta = HttpResponse(pdf, content_type='application/pdf')
        respuesta['Content-Disposition'] = f'inline; filename="reporte_xxx_{ahora:%Y%m%d_%H%M}.pdf"'
        return respuesta
```

Ruta:

```python
# ObrasAIR/usuarios/urls.py
from .views import XxxPdfView  # añadir a los imports existentes del `from .views import (...)`
path('panel/xxx/pdf/', XxxPdfView.as_view(), name='admin_xxx_pdf'),  # dentro de urlpatterns
```

Botón (en la plantilla del listado; `qs` viene de la vista de lista,
`request.GET.copy()` + `pop('page', None)` + `urlencode()`; **sin** `{% csrf_token %}`):

```django
<a href="{% url 'admin_xxx_pdf' %}{% if qs %}?{{ qs }}{% endif %}"
   class="btn btn-primary btn-pdf" target="_blank" rel="noopener">Generar reporte PDF</a>
```

### 9.6. Trampas específicas de reportes (recordatorio para Claude)

- `reportlab` **no** usa CSS ni filtros de Django; `Paragraph` **sí** parsea
  mini-HTML → `escape(str(...))` siempre; `<b>` solo donde se quiere negrita.
- `colWidths`, `repeatRows=1`, `onFirstPage`/`onLaterPages`, `saveState/restoreState`.
- **PDF bytes**, `Content-Type`, `Content-Disposition`, `inline`/`attachment`,
  `timezone.localtime()`, `TIME_ZONE='UTC'`, `LANGUAGE_CODE='en-us'` (§7.8),
  formato manual de números COP/fechas.
- **Filtros compartidos**; `qs` sin `page`; `urlencode`; `page` no afecta el PDF.
- **Validar entradas**; `Rol.Tipo.values`; `.isdigit()`; `get_object_or_404`; §8.
- **Permisos** del mixin; 403; no confiar en rol del cliente; no `next`.
- **Soft delete** §7.9; `select_related`/`prefetch_related`; sin N+1; sin paginador.
- **No** crear migración, no `MEDIA_ROOT`, no guardar el PDF, no `git add -A` (§7.15),
  no tocar `ObrasAIR/urls.py` (§7.1), no borrar `pymysql.version_info` (§2),
  no instalar otra librería, no otro idioma; **sin CSS nuevo** (§5/§8).
- Verificar con `python manage.py check`, `python manage.py test`, `runserver`
  + login Administrador; comparar con el patrón vivo `/panel/usuarios/pdf/`.
- Código/comentarios/textos en **español** (§8).

---

## 10. Comandos útiles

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

## 11. Prompt corto para arrancar una sesión de IA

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
