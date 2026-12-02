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
