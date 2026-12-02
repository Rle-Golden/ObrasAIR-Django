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
