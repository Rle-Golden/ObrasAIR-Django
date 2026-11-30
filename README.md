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
