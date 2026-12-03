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

   # Windows PowerShell
   .\venv\Scripts\Activate.ps1

   # Windows CMD
   venv\Scripts\activate.bat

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
   # Ejecuta desde la raíz del repositorio:
   cd ObrasAIR
   python reset_db.py
   cd ..
   ```

   ```sql
   -- Opción B: manualmente desde tu cliente MySQL/MariaDB
   CREATE DATABASE obras_air CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

6. Entra a la carpeta que contiene `manage.py` y aplica las migraciones:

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

8. Configura Gmail API para habilitar el envío de correos de recuperación. Esto
   se requiere en la misma terminal desde la que ejecutarás Django. Sigue la
   [guía de configuración de Gmail API](RECUPERACION_CONTRASENA_GMAIL_API.md)
   para crear el cliente OAuth y obtener el refresh token.

   En PowerShell:

   ```powershell
   $env:GMAIL_API_CLIENT_ID = "TU_ID_DE_CLIENTE"
   $env:GMAIL_API_CLIENT_SECRET = "TU_SECRETO_DE_CLIENTE"
   $env:GMAIL_API_REFRESH_TOKEN = "TU_REFRESH_TOKEN"
   $env:DEFAULT_FROM_EMAIL = "Obras AIR <obrasair3@gmail.com>"
   ```

   En CMD:

   ```cmd
   set "GMAIL_API_CLIENT_ID=TU_ID_DE_CLIENTE"
   set "GMAIL_API_CLIENT_SECRET=TU_SECRETO_DE_CLIENTE"
   set "GMAIL_API_REFRESH_TOKEN=TU_REFRESH_TOKEN"
   set "DEFAULT_FROM_EMAIL=Obras AIR <obrasair3@gmail.com>"
   ```

   No guardes estas credenciales en el código ni las compartas. Las variables
   deben estar configuradas en la misma terminal que inicia el servidor. Sin
   ellas, el proyecto puede iniciar, pero el envío de recuperación fallará.

9. Inicia el servidor desde `ObrasAIR/`:

   ```bash
   python manage.py runserver
   ```

   Si el entorno virtual no está activado, usa desde esa carpeta:

   ```powershell
   & "..\venv\Scripts\python.exe" manage.py runserver
   ```

   Para usar otro puerto, por ejemplo `8001`, ejecuta
   `python manage.py runserver 8001`.

10. Abre <http://127.0.0.1:8000/> (o el puerto que hayas indicado) en el
    navegador.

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
- Recuperación de contraseña mediante Gmail API y OAuth 2.0. Requiere configurar
  las variables de entorno indicadas en la guía.

**Pendiente**

- Publicar, editar y cerrar ofertas y revisar postulantes desde el panel de
  empresa.
- Página "mis postulaciones" del aspirante (hoy solo el resumen del inicio).
- Gestión del estado de las postulaciones por parte de la empresa.
- Páginas legales y algunos enlaces del panel/footer.
- Notificación por correo de las solicitudes (hoy solo badge y bandeja in-app).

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

En Windows, si no activaste `venv`, ejecuta el intérprete incluido en el
repositorio:

```powershell
& "..\venv\Scripts\python.exe" manage.py check
& "..\venv\Scripts\python.exe" manage.py test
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
