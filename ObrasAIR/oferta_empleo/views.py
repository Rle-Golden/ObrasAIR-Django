from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import TemplateView

from usuarios.views import SoloAdminMixin
from .models import Empresa, OfertaEmpleo


class AdminOfertasView(SoloAdminMixin, TemplateView):
    template_name = 'oferta_empleo/admin/ofertas.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        g = self.request.GET
        ahora = timezone.now()
        f = {
            'q': g.get('q', '').strip(),
            'estado': g.get('estado', ''),
            'jornada': g.get('jornada', ''),
            'contrato': g.get('contrato', ''),
            'empresa': g.get('empresa', ''),
        }

        ofertas = (
            OfertaEmpleo.objects
            .select_related('empresa')
            .prefetch_related('empresa__representantes__usuario')
            .annotate(n_post=Count('postulaciones'))
            .order_by('-fecha_creacion')
        )

        if f['q']:
            ofertas = ofertas.filter(
                Q(nombre__icontains=f['q'])
                | Q(empresa__nombre_comercial__icontains=f['q'])
                | Q(empresa__ciudad__icontains=f['q'])
            )
        if f['estado'] == 'activas':
            ofertas = ofertas.filter(activa=True, fecha_cierre__gte=ahora)
        elif f['estado'] == 'vencidas':
            ofertas = ofertas.filter(activa=True, fecha_cierre__lt=ahora)
        elif f['estado'] == 'inactivas':
            ofertas = ofertas.filter(activa=False)
        if f['jornada'] in OfertaEmpleo.Jornada.values:
            ofertas = ofertas.filter(jornada=f['jornada'])
        if f['contrato'] in OfertaEmpleo.Contrato.values:
            ofertas = ofertas.filter(tipo_contrato=f['contrato'])
        if f['empresa'].isdigit():
            ofertas = ofertas.filter(empresa_id=int(f['empresa']))

        params = g.copy()
        params.pop('page', None)

        pagina = Paginator(ofertas, 10).get_page(g.get('page'))
        ctx.update({
            'pagina': pagina,
            'total': pagina.paginator.count,
            'f': f,
            'hay_filtros': any(f.values()),
            'qs': params.urlencode(),
            'ahora': ahora,
            'jornadas': OfertaEmpleo.Jornada.choices,
            'contratos': OfertaEmpleo.Contrato.choices,
            'empresas': Empresa.objects.order_by('nombre_comercial'),
        })
        return ctx


class AdminOfertaEliminarView(SoloAdminMixin, View):
    def post(self, request, pk):
        oferta = get_object_or_404(OfertaEmpleo, pk=pk)
        nombre = oferta.nombre
        oferta.delete()
        messages.success(request, f'La oferta «{nombre}» se eliminó correctamente.')
        destino = request.POST.get('next', '')
        if not url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}):
            destino = 'admin_ofertas'
        return redirect(destino)

