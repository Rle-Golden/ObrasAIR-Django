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
