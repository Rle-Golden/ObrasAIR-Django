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