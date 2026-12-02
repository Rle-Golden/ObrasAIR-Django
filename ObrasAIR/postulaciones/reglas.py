"""Reglas de negocio de las postulaciones (qué se puede hacer según el estado)."""
from django.utils import timezone

from .models import Postulacion

Estado = Postulacion.Estado

# Avance normal de un proceso de selección
PASOS = [
    (Estado.ENVIADA.value, 'Enviada'),
    (Estado.EN_REVISION.value, 'En revisión'),
    (Estado.PRESELECCIONADA.value, 'Preseleccionada'),
    (Estado.ENTREVISTA.value, 'Entrevista'),
    (Estado.CONTRATADO.value, 'Contratado'),
]

# Estados desde los que el aspirante todavía puede retirarse
ESTADOS_RETIRABLES = (
    Estado.ENVIADA.value,
    Estado.EN_REVISION.value,
    Estado.PRESELECCIONADA.value,
    Estado.ENTREVISTA.value,
)

# Lo que se le explica al aspirante en cada estado
MENSAJES_ESTADO = {
    Estado.ENVIADA.value: 'Tu postulación fue enviada. La empresa aún no la ha revisado.',
    Estado.EN_REVISION.value: 'La empresa está revisando tu hoja de vida.',
    Estado.PRESELECCIONADA.value: 'Quedaste en la lista de preseleccionados. La empresa te tendrá en cuenta para los siguientes pasos.',
    Estado.ENTREVISTA.value: 'Pasaste a la etapa de entrevista. Está pendiente que la empresa se comunique contigo.',
    Estado.CONTRATADO.value: '¡Felicitaciones! La empresa te contrató para este cargo.',
    Estado.RECHAZADA.value: 'La empresa decidió no continuar con tu postulación en esta oferta.',
    Estado.RETIRADA.value: 'Retiraste tu postulación de esta oferta.',
}


def oferta_vigente(oferta, ahora=None):
    """Una oferta admite postulaciones si está activa, su empresa está activa y no ha vencido."""
    ahora = ahora or timezone.now()
    return oferta.activa and oferta.empresa.activa and oferta.fecha_cierre >= ahora


def clase_estado(estado):
    """Clase CSS del distintivo de estado (ok = contratado, off = cerrada, on = en proceso)."""
    if estado == Estado.CONTRATADO.value:
        return 'ok'
    if estado in (Estado.RECHAZADA.value, Estado.RETIRADA.value):
        return 'off'
    return 'on'