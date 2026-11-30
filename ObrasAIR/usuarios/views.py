from django.contrib.auth import login
from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.db.models import Count
from django.shortcuts import render
from django.urls import reverse, reverse_lazy
from django.views.generic import FormView, TemplateView

from oferta_empleo.models import Empresa, OfertaEmpleo
from postulaciones.models import Postulacion
from .forms import RegistroForm
from .models import Rol, Usuario

from django.contrib import messages
from django.contrib.auth import login, logout
from django.shortcuts import redirect, render
from django.views import View
from django.views.generic import FormView, TemplateView, UpdateView

from .forms import RegistroForm, PerfilForm

from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme


def IndexView(request):
    return render(request, 'usuarios/index.html')


class InicioSesionView(LoginView):
    template_name = 'usuarios/inicio_sesion.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        destino = self.get_redirect_url()
        if destino:
            return destino
        if self.request.user.rol.tipo_rol == 'Administrador':
            return reverse('admin_index')
        return reverse('inicio')


class RegistroView(FormView):
    template_name = 'usuarios/registro.html'
    form_class = RegistroForm
    success_url = reverse_lazy('inicio')

    def form_valid(self, form):
        login(self.request, form.save())
        return super().form_valid(form)


class SoloAdminMixin(UserPassesTestMixin):
    """Solo deja pasar a usuarios con rol Administrador."""
    def test_func(self):
        u = self.request.user
        return u.is_authenticated and u.rol.tipo_rol == 'Administrador'


class AdminIndexView(SoloAdminMixin, TemplateView):
    template_name = 'usuarios/admin/index.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        total = Usuario.objects.count()
        roles = Rol.objects.annotate(total=Count('usuario')).order_by('-total')
        ctx.update(
            total_usuarios=total,
            total_empresas=Empresa.objects.count(),
            ofertas_activas=OfertaEmpleo.objects.filter(activa=True).count(),
            total_postulaciones=Postulacion.objects.count(),
            ofertas=OfertaEmpleo.objects.select_related('empresa').order_by('-fecha_creacion')[:5],
            usuarios=Usuario.objects.select_related('rol').order_by('-id_usuario')[:5],
            empresas=Empresa.objects.annotate(n_ofertas=Count('ofertas')).order_by('-id')[:5],
            por_rol=[
                {'nombre': r.tipo_rol, 'total': r.total, 'pct': round(r.total * 100 / total) if total else 0}
                for r in roles
            ],
        )
        return ctx

class PerfilAdminView(SoloAdminMixin, UpdateView):
    form_class = PerfilForm
    template_name = 'usuarios/admin/perfil.html'
    success_url = reverse_lazy('admin_perfil')

    def get_object(self, queryset=None):
        # Copia nueva del usuario, para que la cabecera no cambie si el formulario tiene errores
        return Usuario.objects.get(pk=self.request.user.pk)

    def form_valid(self, form):
        messages.success(self.request, 'Cambios guardados correctamente.')
        return super().form_valid(form)


class EliminarCuentaView(SoloAdminMixin, View):
    def post(self, request):
        usuario = request.user
        hay_otro_admin = Usuario.objects.filter(
            rol__tipo_rol='Administrador', is_active=True).exclude(pk=usuario.pk).exists()
        if not hay_otro_admin:
            messages.error(request, 'No puedes eliminar la única cuenta de administrador.')
            return redirect('admin_perfil')
        logout(request)
        usuario.delete()
        return redirect('inicio')

SALARIOS = {'bajo': (None, 1500000), 'medio': (1500000, 3000000), 'alto': (3000000, None)}


def IndexView(request):
    ahora = timezone.now()
    activas = OfertaEmpleo.objects.filter(activa=True, empresa__activa=True, fecha_cierre__gte=ahora)
    ofertas = activas.select_related('empresa')

    jornadas = OfertaEmpleo.Jornada.choices
    contratos = OfertaEmpleo.Contrato.choices
    f = {
        'q': request.GET.get('q', '').strip(),
        'ciudad': request.GET.get('ciudad', '').strip(),
        'jornada': request.GET.get('jornada', ''),
        'contratos': request.GET.getlist('contrato'),
        'salario': request.GET.get('salario', ''),
        'orden': request.GET.get('orden', 'recientes'),
    }
    f['jornada_label'] = dict(jornadas).get(f['jornada'], '')

    if f['q']:
        ofertas = ofertas.filter(Q(nombre__icontains=f['q']) | Q(descripcion__icontains=f['q'])
                                 | Q(empresa__nombre_comercial__icontains=f['q']))
    if f['ciudad']:
        ofertas = ofertas.filter(empresa__ciudad__icontains=f['ciudad'])
    if f['jornada'] in dict(jornadas):
        ofertas = ofertas.filter(jornada=f['jornada'])
    validos = [c for c in f['contratos'] if c in dict(contratos)]
    if validos:
        ofertas = ofertas.filter(tipo_contrato__in=validos)
    minimo, maximo = SALARIOS.get(f['salario'], (None, None))
    if minimo:
        ofertas = ofertas.filter(salario__gte=minimo)
    if maximo:
        ofertas = ofertas.filter(salario__lte=maximo)
    ofertas = ofertas.order_by({'salario': '-salario', 'cierre': 'fecha_cierre'}.get(f['orden'], '-fecha_creacion'))

    pagina = Paginator(ofertas, 6).get_page(request.GET.get('page'))
    params = request.GET.copy()
    params.pop('page', None)

    ya_postuladas = set()
    if request.user.is_authenticated:
        ya_postuladas = set(Postulacion.objects.filter(usuario=request.user).values_list('oferta_id', flat=True))

    return render(request, 'usuarios/index.html', {
        'pagina': pagina, 'total': pagina.paginator.count, 'f': f,
        'jornadas': jornadas, 'contratos': contratos,
        'qs': params.urlencode(), 'ya_postuladas': ya_postuladas,
        'total_activas': activas.count(),
        'total_empresas': Empresa.objects.filter(activa=True).count(),
        'total_aspirantes': Usuario.objects.filter(rol__tipo_rol='Aspirante').count(),
    })


class PostularView(View):
    def post(self, request, pk):
        if not request.user.is_authenticated:
            return redirect('login')
        destino = request.POST.get('next', '')
        if not url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}):
            destino = reverse('inicio')

        if request.user.rol.tipo_rol != 'Aspirante':
            messages.error(request, 'Solo los aspirantes pueden postularse a una oferta.')
            return redirect(destino)

        oferta = get_object_or_404(OfertaEmpleo, pk=pk, activa=True, fecha_cierre__gte=timezone.now())
        _, creada = Postulacion.objects.get_or_create(usuario=request.user, oferta=oferta)
        if creada:
            messages.success(request, f'Te postulaste a «{oferta.nombre}». ¡Mucha suerte!')
        else:
            messages.info(request, 'Ya te habías postulado a esta oferta.')
        return redirect(destino)
