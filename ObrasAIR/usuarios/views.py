import re
from io import BytesIO
from xml.sax.saxutils import escape

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import DetailView, FormView, TemplateView, UpdateView

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from oferta_empleo.models import Empresa, OfertaEmpleo, RepresentanteEmpresa, SolicitudVinculo
from oferta_empleo.reglas import es_representante_principal, vinculo_activo
from postulaciones.models import Postulacion
from .forms import EmpresaForm, HojaVidaForm, PerfilForm, RegistroForm, SolicitudVinculoForm
from .models import HojaVida, Rol, Usuario


SALARIOS = {'bajo': (None, 1500000), 'medio': (1500000, 3000000), 'alto': (3000000, None)}


def destino_por_rol(usuario):
    nombres = {'Administrador': 'admin_index', 'Aspirante': 'aspirante_index'}
    return reverse(nombres.get(usuario.rol.tipo_rol, 'inicio'))


class SoloAdminMixin(UserPassesTestMixin):
    def test_func(self):
        u = self.request.user
        return u.is_authenticated and u.rol.tipo_rol == 'Administrador'


class SoloAspiranteMixin(UserPassesTestMixin):
    def test_func(self):
        u = self.request.user
        return u.is_authenticated and u.rol.tipo_rol == 'Aspirante'

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            return redirect(destino_por_rol(self.request.user))
        return super().handle_no_permission()


class InicioSesionView(LoginView):
    template_name = 'usuarios/inicio_sesion.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        return self.get_redirect_url() or destino_por_rol(self.request.user)


class RegistroView(FormView):
    template_name = 'usuarios/registro.html'
    form_class = RegistroForm

    def form_valid(self, form):
        usuario = form.save()
        login(self.request, usuario)
        if form.solicitud_pendiente:
            messages.info(
                self.request,
                f'Tu solicitud para vincularte a «{form.solicitud_pendiente.empresa.nombre_comercial}» '
                'fue enviada. Tu cuenta tendrá acceso al panel de empresa cuando el representante '
                'principal la apruebe.'
            )
        else:
            messages.success(self.request, '¡Tu cuenta fue creada correctamente!')
        return redirect(destino_por_rol(usuario))


class ComprobarNitView(View):
    """Consulta pública usada por el registro para saber si un NIT ya existe."""

    def get(self, request):
        nit = request.GET.get('nit', '').strip()
        if not re.fullmatch(r'\d{5,12}', nit):
            return JsonResponse({'valido': False})
        empresa = Empresa.objects.filter(nit=int(nit)).first()
        if not empresa:
            return JsonResponse({'valido': True, 'existe': False})
        return JsonResponse({
            'valido': True,
            'existe': True,
            'activa': empresa.activa,
            'nombre': empresa.nombre_comercial,
        })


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

        if not hasattr(request.user, 'hoja_vida'):
            messages.error(request, 'Antes de postularte debes subir tu hoja de vida.', extra_tags='sin_hoja_vida')
            return redirect(destino)

        oferta = get_object_or_404(OfertaEmpleo, pk=pk, activa=True, fecha_cierre__gte=timezone.now())
        _, creada = Postulacion.objects.get_or_create(usuario=request.user, oferta=oferta)
        if creada:
            messages.success(request, f'Te postulaste a «{oferta.nombre}». ¡Mucha suerte!')
        else:
            messages.info(request, 'Ya te habías postulado a esta oferta.')
        return redirect(destino)


class EmpresasAdminView(SoloAdminMixin, TemplateView):
    template_name = 'usuarios/admin/empresas.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        q = self.request.GET.get('q', '').strip()

        empresas = (Empresa.objects
                    .annotate(n_ofertas=Count('ofertas', distinct=True),
                              n_postulaciones=Count('ofertas__postulaciones', distinct=True))
                    .prefetch_related('representantes__usuario')
                    .order_by('-id'))
        if q:
            filtro = (Q(nombre_comercial__icontains=q) | Q(razon_social__icontains=q)
                      | Q(ciudad__icontains=q) | Q(email__icontains=q))
            if q.isdigit():
                filtro |= Q(nit__icontains=q)
            empresas = empresas.filter(filtro)

        pagina = Paginator(empresas, 10).get_page(self.request.GET.get('page'))
        params = self.request.GET.copy()
        params.pop('page', None)
        ctx.update(pagina=pagina, total=pagina.paginator.count, q=q, qs=params.urlencode())
        return ctx


class EmpresaDetalleView(SoloAdminMixin, DetailView):
    model = Empresa
    template_name = 'usuarios/admin/empresa_detalle.html'
    context_object_name = 'empresa'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        empresa = self.object
        ofertas = empresa.ofertas.annotate(n_post=Count('postulaciones')).order_by('-fecha_creacion')
        ctx.update(
            representantes=empresa.representantes.select_related('usuario'),
            ofertas=ofertas,
            n_ofertas=ofertas.count(),
            n_postulaciones=Postulacion.objects.filter(oferta__empresa=empresa).count(),
        )
        return ctx


class EmpresaEliminarView(SoloAdminMixin, View):
    def post(self, request, pk):
        empresa = get_object_or_404(Empresa, pk=pk)
        nombre = empresa.nombre_comercial
        empresa.delete()
        messages.success(request, f'La empresa «{nombre}» fue eliminada.')
        return redirect('admin_empresas')


def filtrar_usuarios(get):
    f = {
        'q': get.get('q', '').strip(),
        'estado': get.get('estado', ''),
        'rol': get.get('rol', ''),
        'empresa': get.get('empresa', ''),
    }
    usuarios = Usuario.objects.select_related('rol').order_by('primer_nombre', 'primer_apellido')

    if f['q']:
        usuarios = usuarios.filter(
            Q(primer_nombre__icontains=f['q']) | Q(segundo_nombre__icontains=f['q']) |
            Q(primer_apellido__icontains=f['q']) | Q(segundo_apellido__icontains=f['q']) |
            Q(email__icontains=f['q']) | Q(numero_documento__icontains=f['q'])
        )
    if f['estado'] == 'activos':
        usuarios = usuarios.filter(is_active=True)
    elif f['estado'] == 'inactivos':
        usuarios = usuarios.filter(is_active=False)
    if f['rol'] in Rol.Tipo.values:
        usuarios = usuarios.filter(rol__tipo_rol=f['rol'])
    if f['empresa'].isdigit():
        ids = RepresentanteEmpresa.objects.filter(empresa_id=f['empresa']).values_list('usuario_id', flat=True)
        usuarios = usuarios.filter(pk__in=ids)
    return usuarios, f


def empresas_de(usuarios):
    mapa = {}
    vinculos = RepresentanteEmpresa.objects.filter(usuario_id__in=[u.pk for u in usuarios]).select_related('empresa')
    for v in vinculos:
        mapa.setdefault(v.usuario_id, []).append(v.empresa.nombre_comercial)
    return mapa


def motivo_bloqueo(request, usuario):
    if usuario.pk == request.user.pk:
        return 'No puedes cambiar tu propia cuenta.'
    es_admin = usuario.rol.tipo_rol == Rol.Tipo.ADMIN
    admins_activos = Usuario.objects.filter(rol__tipo_rol=Rol.Tipo.ADMIN, is_active=True).count()
    if es_admin and usuario.is_active and admins_activos <= 1:
        return 'Debe quedar al menos un administrador activo.'
    return None


def volver(request):
    destino = request.POST.get('next', '')
    if url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}):
        return redirect(destino)
    return redirect('admin_usuarios')


class UsuariosAdminView(SoloAdminMixin, TemplateView):
    template_name = 'usuarios/admin/usuarios.html'
    por_pagina = 10

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        usuarios, f = filtrar_usuarios(self.request.GET)

        pagina = Paginator(usuarios, self.por_pagina).get_page(self.request.GET.get('page'))
        pagina.object_list = list(pagina.object_list)
        mapa = empresas_de(pagina.object_list)
        for u in pagina.object_list:
            u.nombres_empresas = mapa.get(u.pk, [])

        params = self.request.GET.copy()
        params.pop('page', None)

        ctx.update({
            'pagina': pagina,
            'total': usuarios.count(),
            'f': f,
            'qs': params.urlencode(),
            'hay_filtros': any(f.values()),
            'roles': Rol.Tipo.choices,
            'empresas': Empresa.objects.annotate(n_rep=Count('representantes'))
                               .filter(n_rep__gt=0).order_by('nombre_comercial'),
        })
        return ctx


class UsuarioEstadoView(SoloAdminMixin, View):
    def post(self, request, pk):
        usuario = get_object_or_404(Usuario.objects.select_related('rol'), pk=pk)
        error = motivo_bloqueo(request, usuario)
        if error:
            messages.error(request, error)
        else:
            usuario.is_active = not usuario.is_active
            usuario.save(update_fields=['is_active'])
            estado = 'activada' if usuario.is_active else 'inactivada'
            messages.success(request, f'La cuenta de {usuario.get_full_name()} fue {estado}.')
        return volver(request)


class UsuarioRolView(SoloAdminMixin, View):
    def post(self, request, pk):
        usuario = get_object_or_404(Usuario.objects.select_related('rol'), pk=pk)
        nuevo = request.POST.get('rol', '')
        if nuevo not in Rol.Tipo.values:
            messages.error(request, 'Elige un rol válido.')
        elif nuevo == usuario.rol.tipo_rol:
            messages.success(request, f'{usuario.get_full_name()} ya tenía ese rol.')
        else:
            error = motivo_bloqueo(request, usuario)
            if error:
                messages.error(request, error)
            else:
                usuario.rol = get_object_or_404(Rol, tipo_rol=nuevo)
                usuario.save(update_fields=['rol'])
                messages.success(request, f'{usuario.get_full_name()} ahora es {nuevo}.')
        return volver(request)


def sigla_documento(usuario):
    texto = usuario.get_tipo_documento_display()
    return texto[1:texto.index(')')] if texto.startswith('(') and ')' in texto else texto


def construir_pdf(filas, filtros_texto, fecha, total):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=landscape(A4), title='Reporte de usuarios', author='ObrasAIR',
        leftMargin=1.5 * cm, rightMargin=1.5 * cm, topMargin=1.5 * cm, bottomMargin=1.6 * cm,
    )
    navy, fog = colors.HexColor('#0D1F3C'), colors.HexColor('#F7F9FC')
    titulo = ParagraphStyle('t', fontName='Helvetica-Bold', fontSize=20, textColor=navy, leading=24)
    normal = ParagraphStyle('n', fontName='Helvetica', fontSize=9.5, textColor=colors.HexColor('#455A7A'), leading=13)
    celda = ParagraphStyle('c', fontName='Helvetica', fontSize=8.5, leading=11, textColor=navy)
    cabeza = ParagraphStyle('h', parent=celda, fontName='Helvetica-Bold', textColor=colors.white)

    historia = [
        Paragraph('Reporte de usuarios', titulo),
        Spacer(1, 4),
        Paragraph(f'ObrasAIR - Generado el {fecha:%d/%m/%Y a las %H:%M}', normal),
        Paragraph(f'<b>Filtros:</b> {escape(filtros_texto)}', normal),
        Paragraph(f'<b>Total:</b> {total} usuario{"" if total == 1 else "s"}', normal),
        Spacer(1, 12),
    ]

    encabezados = ['Usuario', 'Documento', 'Correo', 'Rol', 'Empresa', 'Estado']
    datos = [[Paragraph(h, cabeza) for h in encabezados]]
    for fila in filas:
        datos.append([Paragraph(escape(str(x)), celda) for x in fila])

    tabla = Table(datos, colWidths=[6 * cm, 3.6 * cm, 6.4 * cm, 4 * cm, 4.5 * cm, 2.2 * cm], repeatRows=1)
    tabla.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), navy),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, fog]),
        ('LINEBELOW', (0, 0), (-1, -1), 0.4, colors.HexColor('#DCE3EE')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
    ]))
    historia.append(tabla)
    if not filas:
        historia += [Spacer(1, 14), Paragraph('No hay usuarios con estos filtros.', normal)]

    def pie(canvas, documento):
        canvas.saveState()
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(colors.HexColor('#64748B'))
        canvas.drawString(1.5 * cm, 0.9 * cm, 'ObrasAIR - Reporte de usuarios')
        canvas.drawRightString(landscape(A4)[0] - 1.5 * cm, 0.9 * cm, f'Página {documento.page}')
        canvas.restoreState()

    doc.build(historia, onFirstPage=pie, onLaterPages=pie)
    return buffer.getvalue()


class UsuariosPdfView(SoloAdminMixin, View):
    def get(self, request):
        usuarios, f = filtrar_usuarios(request.GET)
        usuarios = list(usuarios)
        mapa = empresas_de(usuarios)

        partes = []
        if f['q']:
            partes.append(f'búsqueda "{f["q"]}"')
        if f['estado'] in ('activos', 'inactivos'):
            partes.append(f'estado: {f["estado"]}')
        if f['rol'] in Rol.Tipo.values:
            partes.append(f'rol: {f["rol"]}')
        if f['empresa'].isdigit():
            empresa = Empresa.objects.filter(pk=f['empresa']).first()
            if empresa:
                partes.append(f'empresa: {empresa.nombre_comercial}')

        filas = [
            (
                u.get_full_name(),
                f'{sigla_documento(u)} {u.numero_documento}',
                u.email,
                u.rol.tipo_rol,
                ', '.join(mapa.get(u.pk, [])) or '-',
                'Activo' if u.is_active else 'Inactivo',
            )
            for u in usuarios
        ]
        ahora = timezone.localtime()
        pdf = construir_pdf(filas, '; '.join(partes) or 'ninguno (todos los usuarios)', ahora, len(filas))

        respuesta = HttpResponse(pdf, content_type='application/pdf')
        respuesta['Content-Disposition'] = f'inline; filename="reporte_usuarios_{ahora:%Y%m%d_%H%M}.pdf"'
        return respuesta


class AspiranteIndexView(SoloAspiranteMixin, TemplateView):
    template_name = 'usuarios/aspirante/index.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        usuario = self.request.user

        conteos = dict(Postulacion.objects.filter(usuario=usuario)
                       .values_list('estado').annotate(n=Count('id')))
        total = sum(conteos.values())
        etiquetas = dict(Postulacion.Estado.choices)
        por_estado = [{'nombre': etiquetas[e], 'total': n, 'pct': round(n * 100 / total)}
                      for e, n in conteos.items()]

        ya_postuladas = list(Postulacion.objects.filter(usuario=usuario).values_list('oferta_id', flat=True))
        activas = OfertaEmpleo.objects.filter(activa=True, empresa__activa=True,
                                              fecha_cierre__gte=timezone.now())

        ctx.update(
            total_postulaciones=total,
            en_proceso=sum(conteos.get(e, 0) for e in ('enviada', 'en_revision', 'preseleccionada', 'entrevista')),
            contratado=conteos.get('contratado', 0),
            ofertas_disponibles=activas.count(),
            por_estado=por_estado,
            mis_postulaciones=(Postulacion.objects.filter(usuario=usuario)
                               .select_related('oferta__empresa').order_by('-fecha_postulacion')[:5]),
            ofertas=(activas.exclude(id__in=ya_postuladas).select_related('empresa')
                     .order_by('-fecha_creacion')[:5]),
            tiene_hoja_vida=HojaVida.objects.filter(usuario=usuario).exists(),
            solicitud_pendiente=(SolicitudVinculo.objects
                                 .filter(usuario=usuario, estado=SolicitudVinculo.Estado.PENDIENTE)
                                 .select_related('empresa').first()),
        )
        return ctx


class AspiranteOfertasView(SoloAspiranteMixin, TemplateView):
    template_name = 'aspirante/ofertas.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ahora = timezone.now()
        ofertas = (OfertaEmpleo.objects.filter(
            activa=True, empresa__activa=True, fecha_cierre__gte=ahora
        ).select_related('empresa'))
        jornadas = OfertaEmpleo.Jornada.choices
        contratos = OfertaEmpleo.Contrato.choices
        f = {
            'q': self.request.GET.get('q', '').strip(),
            'jornada': self.request.GET.get('jornada', ''),
            'contrato': self.request.GET.get('contrato', ''),
            'salario': self.request.GET.get('salario', ''),
            'orden': self.request.GET.get('orden', 'recientes'),
        }

        if f['q']:
            ofertas = ofertas.filter(
                Q(nombre__icontains=f['q']) |
                Q(descripcion__icontains=f['q']) |
                Q(empresa__nombre_comercial__icontains=f['q']) |
                Q(empresa__ciudad__icontains=f['q'])
            )
        if f['jornada'] in dict(jornadas):
            ofertas = ofertas.filter(jornada=f['jornada'])
        if f['contrato'] in dict(contratos):
            ofertas = ofertas.filter(tipo_contrato=f['contrato'])
        minimo, maximo = SALARIOS.get(f['salario'], (None, None))
        if minimo:
            ofertas = ofertas.filter(salario__gte=minimo)
        if maximo:
            ofertas = ofertas.filter(salario__lte=maximo)
        ofertas = ofertas.order_by({
            'salario': '-salario',
            'cierre': 'fecha_cierre',
        }.get(f['orden'], '-fecha_creacion'))

        pagina = Paginator(ofertas, 6).get_page(self.request.GET.get('page'))
        params = self.request.GET.copy()
        params.pop('page', None)
        ya_postuladas = set(
            Postulacion.objects.filter(usuario=self.request.user)
            .values_list('oferta_id', flat=True)
        )

        ctx.update(
            pagina=pagina,
            total=pagina.paginator.count,
            f=f,
            jornadas=jornadas,
            contratos=contratos,
            qs=params.urlencode(),
            ya_postuladas=ya_postuladas,
            hay_filtros=any(f[key] for key in ('q', 'jornada', 'contrato', 'salario')),
            tiene_hoja_vida=HojaVida.objects.filter(usuario=self.request.user).exists(),
        )
        return ctx


class AspiranteVincularEmpresaView(SoloAspiranteMixin, FormView):
    """Un aspirante ya registrado solicita vincularse a una empresa existente."""

    template_name = 'usuarios/aspirante/vincular_empresa.html'
    form_class = SolicitudVinculoForm

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['usuario'] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['solicitud_pendiente'] = (SolicitudVinculo.objects
                                      .filter(usuario=self.request.user,
                                              estado=SolicitudVinculo.Estado.PENDIENTE)
                                      .select_related('empresa').first())
        ctx['solicitudes_previas'] = (SolicitudVinculo.objects
                                      .filter(usuario=self.request.user)
                                      .exclude(estado=SolicitudVinculo.Estado.PENDIENTE)
                                      .select_related('empresa')
                                      .order_by('-fecha_solicitud')[:5])
        return ctx

    def form_valid(self, form):
        solicitud = form.save()
        messages.info(
            self.request,
            f'Tu solicitud para vincularte a «{solicitud.empresa.nombre_comercial}» fue enviada.')
        return redirect('aspirante_index')


class AspirantePerfilView(SoloAspiranteMixin, UpdateView):
    form_class = PerfilForm
    template_name = 'usuarios/aspirante/perfil.html'
    success_url = reverse_lazy('aspirante_perfil')

    def get_object(self, queryset=None):
        return Usuario.objects.get(pk=self.request.user.pk)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['hoja_vida'] = HojaVida.objects.filter(usuario=self.request.user).first()
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Cambios guardados correctamente.')
        return super().form_valid(form)


class AspiranteEliminarCuentaView(SoloAspiranteMixin, View):
    def post(self, request):
        usuario = request.user
        hoja = HojaVida.objects.filter(usuario=usuario).first()
        if hoja:
            hoja.archivo.delete(save=False)
        logout(request)
        usuario.delete()
        return redirect('inicio')


class HojaVidaSubirView(SoloAspiranteMixin, View):
    def post(self, request):
        form = HojaVidaForm(request.POST, request.FILES)
        if not form.is_valid():
            for errores in form.errors.values():
                for e in errores:
                    messages.error(request, e)
            return redirect('aspirante_perfil')

        archivo = form.cleaned_data['archivo']
        hoja = HojaVida.objects.filter(usuario=request.user).first()
        if hoja:
            hoja.archivo.delete(save=False)
        else:
            hoja = HojaVida(usuario=request.user)
            hoja.archivo = archivo
            hoja.nombre_archivo = archivo.name[:150]
            hoja.fecha_subida = timezone.now()
            hoja.save()
            messages.success(request, 'Tu hoja de vida se guardó correctamente.')
        return redirect('aspirante_perfil')


class HojaVidaEliminarView(SoloAspiranteMixin, View):
    def post(self, request):
        hoja = HojaVida.objects.filter(usuario=request.user).first()
        if hoja:
            hoja.archivo.delete(save=False)
            hoja.delete()
            messages.success(request, 'Tu hoja de vida fue eliminada.')
        return redirect('aspirante_perfil')


class HojaVidaVerView(SoloAspiranteMixin, View):
    def get(self, request):
        hoja = get_object_or_404(HojaVida, usuario=request.user)
        try:
            return FileResponse(hoja.archivo.open('rb'), content_type='application/pdf',
                                filename=hoja.nombre_archivo)
        except FileNotFoundError:
            raise Http404('No se encontró el archivo en el servidor.')

def destino_por_rol(usuario):
    """Dónde debe aterrizar cada rol al entrar."""
    nombres = {
        'Administrador': 'admin_index',
        'Aspirante': 'aspirante_index',
        'Representante de empresa': 'empresa_index',
    }
    return reverse(nombres.get(usuario.rol.tipo_rol, 'inicio'))


class SoloRepresentanteMixin(UserPassesTestMixin):
    """Solo deja pasar a usuarios con rol Representante de empresa."""
    def test_func(self):
        u = self.request.user
        return u.is_authenticated and u.rol.tipo_rol == 'Representante de empresa'

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            return redirect(destino_por_rol(self.request.user))
        return super().handle_no_permission()


class EmpresaIndexView(SoloRepresentanteMixin, TemplateView):
    template_name = 'usuarios/empresa/index.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        empresas = Empresa.objects.filter(representantes__usuario=self.request.user,
                                          representantes__activo=True).distinct()
        ofertas = OfertaEmpleo.objects.filter(empresa__in=empresas)
        postulaciones = Postulacion.objects.filter(oferta__empresa__in=empresas)

        conteos = dict(postulaciones.values_list('estado').annotate(n=Count('id')))
        total = sum(conteos.values())
        etiquetas = dict(Postulacion.Estado.choices)

        ctx.update(
            empresa=empresas.first(),
            ofertas_activas=ofertas.filter(activa=True, fecha_cierre__gte=timezone.now()).count(),
            total_postulaciones=total,
            por_revisar=conteos.get('enviada', 0) + conteos.get('en_revision', 0),
            contratados=conteos.get('contratado', 0),
            por_estado=[{'nombre': etiquetas[e], 'total': n, 'pct': round(n * 100 / total)}
                        for e, n in conteos.items()],
            postulaciones_recientes=(postulaciones.select_related('usuario', 'oferta')
                                     .order_by('-fecha_postulacion')[:5]),
            mis_ofertas=ofertas.annotate(n_post=Count('postulaciones')).order_by('-fecha_creacion')[:5],
        )
        return ctx


class EmpresaGestionView(SoloRepresentanteMixin, View):
    """Datos de la empresa y panel de solicitudes de vinculación."""

    template_name = 'usuarios/empresa/gestion.html'

    def _contexto(self, request, form=None):
        vinculo = vinculo_activo(request.user)
        if not vinculo:
            return {'empresa': None, 'form': None, 'solicitudes': [],
                    'puede_editar': False, 'puede_responder': False,
                    'representantes': [], 'resumen': None, 'total_pendientes': 0}

        empresa = vinculo.empresa
        puede = es_representante_principal(request.user, empresa)
        solicitudes = []
        if puede:
            solicitudes = list(SolicitudVinculo.objects
                                .filter(empresa=empresa, estado=SolicitudVinculo.Estado.PENDIENTE)
                                .select_related('usuario')
                                .order_by('fecha_solicitud'))

        formulario = form if form is not None else EmpresaForm(instance=empresa)
        if not puede:
            for campo in formulario.fields.values():
                campo.disabled = True

        return {
            'empresa': empresa,
            'vinculo': vinculo,
            'form': formulario,
            'puede_editar': puede,
            'solicitudes': solicitudes,
            'puede_responder': puede,
            'total_pendientes': len(solicitudes),
            'representantes': empresa.representantes.filter(activo=True).select_related('usuario'),
            'resumen': {
                'ofertas': empresa.ofertas.count(),
                'activas': empresa.ofertas.filter(activa=True, fecha_cierre__gte=timezone.now()).count(),
                'postulaciones': Postulacion.objects.filter(oferta__empresa=empresa).count(),
            },
        }

    def get(self, request):
        return render(request, self.template_name, self._contexto(request))

    def post(self, request):
        vinculo = vinculo_activo(request.user)
        if not vinculo:
            messages.error(request, 'Tu cuenta no está vinculada a una empresa activa.')
            return redirect('empresa_index')
        if not es_representante_principal(request.user, vinculo.empresa):
            messages.error(request, 'Solo el representante principal puede modificar los datos de la empresa.')
            return redirect('empresa_gestion')

        form = EmpresaForm(request.POST, instance=vinculo.empresa)
        if form.is_valid():
            form.save()
            messages.success(request, 'Los datos de la empresa se actualizaron correctamente.')
            return redirect('empresa_gestion')
        return render(request, self.template_name, self._contexto(request, form=form))


class EmpresaPerfilView(SoloRepresentanteMixin, UpdateView):
    form_class = PerfilForm
    template_name = 'usuarios/empresa/perfil.html'
    success_url = reverse_lazy('empresa_perfil')

    def get_object(self, queryset=None):
        return self.request.user

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        vinculo = vinculo_activo(self.request.user)
        ctx['vinculo'] = vinculo
        ctx['es_principal'] = bool(
            vinculo and es_representante_principal(self.request.user, vinculo.empresa)
        )
        ctx['es_unico'] = bool(
            vinculo and vinculo.empresa.representantes.filter(activo=True).count() == 1
        )
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Cambios guardados correctamente.')
        return super().form_valid(form)


class EmpresaEliminarCuentaView(SoloRepresentanteMixin, View):
    def post(self, request):
        usuario = request.user
        vinculo = vinculo_activo(usuario)

        with transaction.atomic():
            if vinculo:
                Empresa.objects.select_for_update().get(pk=vinculo.empresa_id)
                representantes_activos = vinculo.empresa.representantes.filter(activo=True).count()
                if representantes_activos <= 1:
                    messages.error(
                        request,
                        f'Eres el único representante de {vinculo.empresa.nombre_comercial}. '
                        'Vincula primero a otra persona antes de eliminar tu cuenta.'
                    )
                    return redirect('empresa_perfil')

            hoja = HojaVida.objects.filter(usuario=usuario).first()
            archivo = hoja.archivo if hoja else None
            logout(request)
            usuario.delete()
            if archivo:
                transaction.on_commit(lambda: archivo.delete(save=False))

        return redirect('inicio')


class SolicitudResponderView(SoloRepresentanteMixin, View):
    """Aprueba o rechaza una solicitud de vinculación (solo el representante principal)."""

    def post(self, request, pk):
        vinculo = vinculo_activo(request.user)
        if not vinculo:
            messages.error(request, 'Tu cuenta no está vinculada a una empresa activa.')
            return redirect('empresa_index')

        empresa = vinculo.empresa
        if not es_representante_principal(request.user, empresa):
            messages.error(request, 'Solo el representante principal puede responder solicitudes.')
            return redirect('empresa_gestion')

        solicitud = get_object_or_404(
            SolicitudVinculo, pk=pk, empresa=empresa,
            estado=SolicitudVinculo.Estado.PENDIENTE)
        accion = request.POST.get('accion')

        if accion == 'aprobar':
            if not solicitud.usuario.is_active:
                messages.error(request, 'La cuenta del solicitante está inactiva.')
                return redirect('empresa_gestion')
            with transaction.atomic():
                RepresentanteEmpresa.objects.update_or_create(
                    usuario=solicitud.usuario, empresa=empresa,
                    defaults={'cargo': solicitud.cargo, 'activo': True},
                )
                rol, _ = Rol.objects.get_or_create(tipo_rol='Representante de empresa')
                usuario = solicitud.usuario
                usuario.rol = rol
                usuario.save(update_fields=['rol'])
                solicitud.estado = SolicitudVinculo.Estado.APROBADA
                solicitud.fecha_respuesta = timezone.now()
                solicitud.respondido_por = request.user
                solicitud.save(update_fields=['estado', 'fecha_respuesta', 'respondido_por'])
            messages.success(request, f'{usuario.get_full_name()} ahora es representante de la empresa.')
        elif accion == 'rechazar':
            solicitud.estado = SolicitudVinculo.Estado.RECHAZADA
            solicitud.fecha_respuesta = timezone.now()
            solicitud.respondido_por = request.user
            solicitud.save(update_fields=['estado', 'fecha_respuesta', 'respondido_por'])
            messages.info(request, 'La solicitud fue rechazada. El aspirante podrá volver a solicitarla.')
        else:
            messages.error(request, 'Acción no válida.')

        return redirect('empresa_gestion')

