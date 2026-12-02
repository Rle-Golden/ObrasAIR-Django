from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import TemplateView

from usuarios.views import SoloAspiranteMixin
from .models import Postulacion
from .reglas import (ESTADOS_RETIRABLES, MENSAJES_ESTADO, PASOS, Estado, clase_estado,
                     oferta_vigente)


def destino_seguro(request):
    """Vuelve a la página de origen (campo `next`) o, si no es segura, a Mis postulaciones."""
    destino = request.POST.get('next', '')
    if url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}):
        return destino
    return reverse('aspirante_postulaciones')


class AspirantePostulacionesView(SoloAspiranteMixin, TemplateView):
    template_name = 'postulaciones/aspirante/postulaciones.html'
    por_pagina = 8

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        g = self.request.GET
        f = {'q': g.get('q', '').strip(), 'estado': g.get('estado', '')}

        postulaciones = (Postulacion.objects.filter(usuario=self.request.user)
                         .select_related('oferta__empresa').order_by('-fecha_postulacion'))
        if f['q']:
            postulaciones = postulaciones.filter(
                Q(oferta__nombre__icontains=f['q']) | Q(oferta__empresa__nombre_comercial__icontains=f['q']))
        if f['estado'] == 'en_proceso':
            postulaciones = postulaciones.filter(estado__in=ESTADOS_RETIRABLES)
        elif f['estado'] in (Estado.CONTRATADO, Estado.RECHAZADA, Estado.RETIRADA):
            postulaciones = postulaciones.filter(estado=f['estado'])

        pagina = Paginator(postulaciones, self.por_pagina).get_page(g.get('page'))
        pagina.object_list = list(pagina.object_list)

        ahora = timezone.now()
        claves = [clave for clave, _ in PASOS]
        for p in pagina.object_list:
            p.vigente = oferta_vigente(p.oferta, ahora)
            p.retirable = p.estado in ESTADOS_RETIRABLES
            p.paso = claves.index(p.estado) if p.estado in claves else -1
            p.mensaje_estado = MENSAJES_ESTADO.get(p.estado, '')
            p.chip = clase_estado(p.estado)

        params = g.copy()
        params.pop('page', None)
        ctx.update(
            pagina=pagina,
            total=pagina.paginator.count,
            f=f,
            hay_filtros=any(f.values()),
            qs=params.urlencode(),
            pasos=PASOS,
        )
        return ctx


class PostulacionRetirarView(SoloAspiranteMixin, View):
    """El aspirante se retira de una oferta: la postulación queda como "retirada" (no se borra)."""

    def post(self, request, pk):
        postulacion = get_object_or_404(Postulacion.objects.select_related('oferta'),
                                        pk=pk, usuario=request.user)
        if postulacion.estado not in ESTADOS_RETIRABLES:
            messages.error(request, 'Esta postulación ya no se puede retirar.')
        else:
            postulacion.estado = Estado.RETIRADA
            postulacion.save()
            messages.success(request, f'Te retiraste de «{postulacion.oferta.nombre}».')
        return redirect(destino_seguro(request))


class PostulacionReactivarView(SoloAspiranteMixin, View):
    """Vuelve a postular a una oferta de la que el aspirante se había retirado."""

    def post(self, request, pk):
        postulacion = get_object_or_404(Postulacion.objects.select_related('oferta__empresa'),
                                        pk=pk, usuario=request.user)
        oferta = postulacion.oferta
        if postulacion.estado != Estado.RETIRADA:
            messages.info(request, 'Esta postulación sigue activa.')
        elif not oferta_vigente(oferta):
            messages.error(request, 'Esa oferta ya cerró, por lo que no puedes volver a postularte.')
        elif not hasattr(request.user, 'hoja_vida'):
            messages.error(request, 'Antes de postularte debes subir tu hoja de vida.')
        else:
            postulacion.estado = Estado.ENVIADA
            postulacion.save()
            messages.success(request, f'Volviste a postularte a «{oferta.nombre}». ¡Mucha suerte!')
        return redirect(destino_seguro(request))