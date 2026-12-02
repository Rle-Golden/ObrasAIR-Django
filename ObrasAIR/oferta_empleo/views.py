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

# ===== AÑADIR AL FINAL DE oferta_empleo/views.py =====
# Los imports de abajo van mejor al inicio del archivo, junto a los que ya tienes
# (si alguno ya existe, no lo repitas). El resto se pega después de tus vistas.

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View

from usuarios.views import SoloRepresentanteMixin
from .forms import OfertaEmpleoForm
from .models import OfertaEmpleo
from .reglas import vinculo_activo

POR_PAGINA = 6
JORNADAS = OfertaEmpleo._meta.get_field('jornada').choices
CONTRATOS = OfertaEmpleo._meta.get_field('tipo_contrato').choices


def _empresa_de(request):
    """Empresa del representante con vínculo activo, o None."""
    vinculo = vinculo_activo(request.user)
    return vinculo.empresa if vinculo else None


def filtrar_ofertas_empresa(get, empresa, mias):
    """Filtra con whitelist. mias=True: solo las de la empresa (incluye inactivas/vencidas);
    mias=False: lo que ve un aspirante (activas, empresa activa, no vencidas)."""
    f = {k: get.get(k, '').strip() for k in ('q', 'jornada', 'contrato', 'salario', 'orden', 'estado')}
    ahora = timezone.now()
    ofertas = OfertaEmpleo.objects.select_related('empresa').annotate(n_post=Count('postulaciones'))

    if mias:
        ofertas = ofertas.filter(empresa=empresa) if empresa else ofertas.none()
        if f['estado'] == 'activas':
            ofertas = ofertas.filter(activa=True, fecha_cierre__gte=ahora)
        elif f['estado'] == 'vencidas':
            ofertas = ofertas.filter(activa=True, fecha_cierre__lt=ahora)
        elif f['estado'] == 'inactivas':
            ofertas = ofertas.filter(activa=False)
    else:
        ofertas = ofertas.filter(activa=True, empresa__activa=True, fecha_cierre__gte=ahora)

    if f['q']:
        ofertas = ofertas.filter(
            Q(nombre__icontains=f['q']) | Q(descripcion__icontains=f['q'])
            | Q(empresa__nombre_comercial__icontains=f['q']) | Q(empresa__ciudad__icontains=f['q'])
        )
    if f['jornada'] in dict(JORNADAS):
        ofertas = ofertas.filter(jornada=f['jornada'])
    if f['contrato'] in dict(CONTRATOS):
        ofertas = ofertas.filter(tipo_contrato=f['contrato'])
    if f['salario'] == 'bajo':
        ofertas = ofertas.filter(salario__lt=1500000)
    elif f['salario'] == 'medio':
        ofertas = ofertas.filter(salario__gte=1500000, salario__lte=3000000)
    elif f['salario'] == 'alto':
        ofertas = ofertas.filter(salario__gt=3000000)

    orden = {'salario': ('-salario', '-fecha_creacion'), 'cierre': ('fecha_cierre',)}
    return ofertas.order_by(*orden.get(f['orden'], ('-fecha_creacion',))), f


def _render_ofertas(request, empresa, mias=None, form=None, form_action=None, titulo_modal='Publicar oferta'):
    """Pinta la página. Si llega un formulario con errores, reabre la ventana."""
    if mias is None:
        mias = request.GET.get('vista') == 'mias'
    ofertas, f = filtrar_ofertas_empresa(request.GET, empresa, mias)
    pagina = Paginator(ofertas, POR_PAGINA).get_page(request.GET.get('page'))

    params = request.GET.copy()
    params.pop('page', None)
    hay_filtros = any(v for k, v in f.items() if v)

    return render(request, 'oferta_empleo/empresa/ofertas.html', {
        'empresa': empresa,
        'mias': mias,
        'pagina': pagina,
        'total': pagina.paginator.count,
        'total_mias': OfertaEmpleo.objects.filter(empresa=empresa).count() if empresa else 0,
        'f': f,
        'hay_filtros': hay_filtros,
        'qs': params.urlencode(),
        'jornadas': JORNADAS,
        'contratos': CONTRATOS,
        'ahora': timezone.now(),
        'puede_publicar': bool(empresa and empresa.activa),
        'form': form or OfertaEmpleoForm(),
        'form_action': form_action or reverse('empresa_oferta_crear'),
        'titulo_modal': titulo_modal,
        'abrir_modal': bool(form is not None and form.errors),
    })


def _volver(request, pk=None):
    """Vuelve a "mis ofertas" (o a `next` si es seguro)."""
    destino = request.POST.get('next', '')
    if destino and url_has_allowed_host_and_scheme(destino, {request.get_host()}, request.is_secure()):
        return redirect(destino)
    return redirect(f"{reverse('empresa_ofertas')}?vista=mias")


class EmpresaOfertasView(SoloRepresentanteMixin, View):
    def get(self, request):
        return _render_ofertas(request, _empresa_de(request))


class EmpresaOfertaCrearView(SoloRepresentanteMixin, View):
    def post(self, request):
        empresa = _empresa_de(request)
        if empresa is None or not empresa.activa:
            messages.error(request, 'Tu cuenta no está vinculada a una empresa activa.')
            return redirect('empresa_ofertas')
        form = OfertaEmpleoForm(request.POST)
        if form.is_valid():
            oferta = form.save(commit=False)
            oferta.empresa = empresa  # nunca viene del cliente
            oferta.activa = True
            oferta.save()
            messages.success(request, f'Publicaste la oferta "{oferta.nombre}".')
            return _volver(request)
        return _render_ofertas(request, empresa, mias=True, form=form,
                               form_action=reverse('empresa_oferta_crear'))


class EmpresaOfertaEditarView(SoloRepresentanteMixin, View):
    def post(self, request, pk):
        empresa = _empresa_de(request)
        oferta = get_object_or_404(OfertaEmpleo, pk=pk, empresa=empresa)  # solo ofertas propias
        form = OfertaEmpleoForm(request.POST, instance=oferta)
        if form.is_valid():
            form.save()
            messages.success(request, f'Guardaste los cambios de "{oferta.nombre}".')
            return _volver(request)
        return _render_ofertas(request, empresa, mias=True, form=form,
                               form_action=reverse('empresa_oferta_editar', args=[pk]),
                               titulo_modal='Editar oferta')


class EmpresaOfertaEstadoView(SoloRepresentanteMixin, View):
    """Cierra o reabre una oferta (borrado lógico: conserva las postulaciones)."""

    def post(self, request, pk):
        oferta = get_object_or_404(OfertaEmpleo, pk=pk, empresa=_empresa_de(request))
        if oferta.activa:
            oferta.activa = False
            messages.success(request, f'Cerraste la oferta "{oferta.nombre}".')
        elif oferta.fecha_cierre < timezone.now():
            messages.error(request, 'La fecha de cierre ya pasó: edita la oferta y pon una fecha nueva para reabrirla.')
            return _volver(request)
        else:
            oferta.activa = True
            messages.success(request, f'Reabriste la oferta "{oferta.nombre}".')
        oferta.save(update_fields=['activa'])
        return _volver(request)


class EmpresaOfertaEliminarView(SoloRepresentanteMixin, View):
    def post(self, request, pk):
        oferta = get_object_or_404(OfertaEmpleo, pk=pk, empresa=_empresa_de(request))
        nombre = oferta.nombre
        oferta.delete()  # borra también sus postulaciones (CASCADE)
        messages.success(request, f'Eliminaste la oferta "{nombre}".')
        return redirect(f"{reverse('empresa_ofertas')}?vista=mias")