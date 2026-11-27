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