from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Prefetch, Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import TemplateView

from oferta_empleo.models import Empresa, OfertaEmpleo, RepresentanteEmpresa
from usuarios.models import HojaVida
from usuarios.views import SoloAspiranteMixin, SoloRepresentanteMixin
from .models import Postulacion
from .reglas import (ESTADOS_RETIRABLES, MENSAJES_ESTADO, PASOS, Estado, clase_estado,
                     oferta_vigente)

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, portrait
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


ESTADOS_EDITABLES_EMPRESA = (
    Estado.ENVIADA.value,
    Estado.EN_REVISION.value,
    Estado.PRESELECCIONADA.value,
    Estado.ENTREVISTA.value,
    Estado.RECHAZADA.value,
    Estado.CONTRATADO.value,
)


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


def _consultar_postulaciones_empresa(request):
    empresas = list(
        Empresa.objects.filter(
            representantes__usuario=request.user,
            representantes__activo=True,
            activa=True,
        ).distinct().order_by('nombre_comercial')
    )
    ofertas = OfertaEmpleo.objects.filter(empresa__in=empresas).select_related('empresa')
    get = request.GET
    f = {
        'q': get.get('q', '').strip(),
        'estado': get.get('estado', ''),
        'oferta': get.get('oferta', ''),
        'empresa': get.get('empresa', ''),
        'vigencia': get.get('vigencia', ''),
        'contrato': get.get('contrato', ''),
        'orden': get.get('orden', 'recientes'),
        'desde': get.get('desde', ''),
        'hasta': get.get('hasta', ''),
    }

    postulaciones = (Postulacion.objects
                     .filter(oferta__in=ofertas)
                     .select_related('oferta__empresa', 'usuario', 'usuario__hoja_vida'))

    if f['q']:
        postulaciones = postulaciones.filter(
            Q(usuario__primer_nombre__icontains=f['q']) |
            Q(usuario__segundo_nombre__icontains=f['q']) |
            Q(usuario__primer_apellido__icontains=f['q']) |
            Q(usuario__segundo_apellido__icontains=f['q']) |
            Q(usuario__email__icontains=f['q']) |
            Q(usuario__numero_documento__icontains=f['q']) |
            Q(oferta__nombre__icontains=f['q'])
        )
    estados_validos = dict(Postulacion.Estado.choices)
    if f['estado'] in estados_validos:
        postulaciones = postulaciones.filter(estado=f['estado'])
    if f['oferta'].isdigit() and ofertas.filter(pk=f['oferta']).exists():
        postulaciones = postulaciones.filter(oferta_id=f['oferta'])
    if f['empresa'].isdigit() and any(str(e.pk) == f['empresa'] for e in empresas):
        postulaciones = postulaciones.filter(oferta__empresa_id=f['empresa'])

    ahora = timezone.now()
    oferta_abierta = Q(
        oferta__activa=True,
        oferta__empresa__activa=True,
        oferta__fecha_cierre__gte=ahora,
    )
    if f['vigencia'] == 'abiertas':
        postulaciones = postulaciones.filter(oferta_abierta)
    elif f['vigencia'] == 'cerradas':
        postulaciones = postulaciones.exclude(oferta_abierta)

    contratos = dict(OfertaEmpleo.Contrato.choices)
    if f['contrato'] in contratos:
        postulaciones = postulaciones.filter(oferta__tipo_contrato=f['contrato'])

    desde = parse_date(f['desde'])
    hasta = parse_date(f['hasta'])
    if desde:
        postulaciones = postulaciones.filter(fecha_postulacion__date__gte=desde)
    if hasta:
        postulaciones = postulaciones.filter(fecha_postulacion__date__lte=hasta)

    return empresas, ofertas, postulaciones, f, ahora


def _ordenar_postulaciones(postulaciones, orden):
    if orden == 'antiguas':
        return postulaciones.order_by('fecha_postulacion', 'pk')
    if orden == 'nombre':
        return postulaciones.order_by(
            'usuario__primer_apellido', 'usuario__primer_nombre', 'fecha_postulacion')
    return postulaciones.order_by('-fecha_postulacion', '-pk')


class EmpresaPostulacionesView(SoloRepresentanteMixin, TemplateView):
    template_name = 'postulaciones/empresa/postulaciones.html'
    por_pagina = 8

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        empresas, ofertas, postulaciones, f, ahora = _consultar_postulaciones_empresa(self.request)
        ordenadas = _ordenar_postulaciones(postulaciones, f['orden'])
        ofertas_con_postulaciones = (
            ofertas.filter(pk__in=postulaciones.order_by().values('oferta_id').distinct())
            .annotate(nuevas=Count(
                'postulaciones',
                filter=Q(postulaciones__estado=Estado.ENVIADA.value),
                distinct=True,
            ))
            .prefetch_related(Prefetch(
                'postulaciones',
                queryset=ordenadas,
                to_attr='postulados',
            ))
            .order_by('-fecha_creacion', '-pk')
        )
        pagina = Paginator(ofertas_con_postulaciones, self.por_pagina).get_page(
            self.request.GET.get('page'))

        for oferta in pagina.object_list:
            oferta.vigente = oferta_vigente(oferta, ahora)
            oferta.nuevas = oferta.nuevas or 0
            for postulacion in oferta.postulados:
                postulacion.consultable = postulacion.estado != Estado.RETIRADA.value
                postulacion.tiene_cv = bool(getattr(postulacion.usuario, 'hoja_vida', None))
                postulacion.chip = clase_estado(postulacion.estado)

        params = self.request.GET.copy()
        params.pop('page', None)
        params.pop('jornada', None)
        filtros = ('q', 'estado', 'oferta', 'empresa', 'vigencia', 'contrato')
        filtros += ('desde', 'hasta')
        ctx.update(
            pagina=pagina,
            total=postulaciones.count(),
            f=f,
            empresas=empresas,
            ofertas_filtro=ofertas.order_by('nombre'),
            estados=Postulacion.Estado.choices,
            estados_editables=[
                choice for choice in Postulacion.Estado.choices
                if choice[0] in ESTADOS_EDITABLES_EMPRESA
            ],
            contratos=OfertaEmpleo.Contrato.choices,
            qs=params.urlencode(),
            hay_filtros=any(f[campo] for campo in filtros),
        )
        return ctx


def _parrafo_pdf(texto, estilo):
    return Paragraph(escape(str(texto)).replace('\n', '<br/>'), estilo)


def _estilos_pdf():
    azul = colors.HexColor('#0D1F3C')
    return {
        'azul': azul,
        'titulo': ParagraphStyle(
            'TituloReportePostulaciones',
            fontName='Helvetica-Bold',
            fontSize=17,
            leading=21,
            textColor=azul,
            spaceAfter=8,
        ),
        'marca': ParagraphStyle(
            'MarcaReportePostulaciones',
            fontName='Helvetica-Bold',
            fontSize=20,
            leading=23,
            textColor=azul,
        ),
        'seccion': ParagraphStyle(
            'SeccionReportePostulaciones',
            fontName='Helvetica-Bold',
            fontSize=11,
            leading=14,
            textColor=azul,
            spaceBefore=8,
            spaceAfter=5,
        ),
        'celda': ParagraphStyle(
            'CeldaReportePostulaciones',
            fontName='Helvetica',
            fontSize=8,
            leading=10,
            textColor=azul,
        ),
        'etiqueta': ParagraphStyle(
            'EtiquetaReportePostulaciones',
            fontName='Helvetica-Bold',
            fontSize=8,
            leading=10,
            textColor=colors.HexColor('#455A7A'),
        ),
        'encabezado': ParagraphStyle(
            'EncabezadoReportePostulaciones',
            fontName='Helvetica-Bold',
            fontSize=8,
            leading=10,
            textColor=colors.white,
        ),
        'meta': ParagraphStyle(
            'MetaReportePostulaciones',
            fontName='Helvetica',
            fontSize=7.5,
            leading=9.5,
            textColor=azul,
        ),
    }


def _estilizar_tabla_pdf(tabla, encabezado=True):
    estilo = [
        ('ROWBACKGROUNDS', (0, 1 if encabezado else 0), (-1, -1),
         [colors.white, colors.HexColor('#F2F5FA')]),
        ('GRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#DCE3EE')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]
    if encabezado:
        estilo.append(('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0D1F3C')))
    tabla.setStyle(TableStyle(estilo))
    return tabla


def _encabezado_reporte_pdf(documento, empresas, usuario, estilos):
    ancho = documento.pagesize[0] - documento.leftMargin - documento.rightMargin
    ruta_logo = Path(settings.BASE_DIR) / 'usuarios' / 'static' / 'usuarios' / 'img' / 'logo.png'
    logo = Image(str(ruta_logo), width=1.35 * cm, height=1.35 * cm, kind='proportional')
    marca = Table(
        [[logo, Paragraph('ObrasAIR', estilos['marca'])]],
        colWidths=[1.65 * cm, ancho - 1.65 * cm],
        hAlign='LEFT',
    )
    marca.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LINEBELOW', (0, 0), (-1, -1), 1, colors.HexColor('#DCE3EE')),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))

    estilo_meta = estilos['meta']
    empresas_texto = []
    for empresa in empresas:
        empresas_texto.append(
            f'<b>{escape(empresa.nombre_comercial)}</b>'
            f' (NIT {empresa.nit})<br/>'
            f'{escape(empresa.razon_social)}<br/>'
            f'{escape(empresa.direccion)} · {escape(empresa.ciudad)}, '
            f'{escape(empresa.departamento)}<br/>'
            f'Tel. {empresa.telefono} · {escape(empresa.email)}'
        )
    cargos = list(RepresentanteEmpresa.objects.filter(
        usuario=usuario,
        empresa__in=empresas,
        activo=True,
    ).values_list('cargo', flat=True).distinct())
    persona_lineas = [
        f'<b>{escape(usuario.get_full_name())}</b>',
        f'{escape(usuario.get_tipo_documento_display())} {usuario.numero_documento}',
        escape(usuario.email),
        f'Tel. {usuario.telefono}',
    ]
    if cargos:
        persona_lineas.append(f'Cargo: {escape(", ".join(cargos))}')
    persona_lineas.append(
        f'Generado el {timezone.localtime().strftime("%d/%m/%Y %H:%M")}'
    )

    metadatos = Table(
        [[
            Paragraph('<b>EMPRESA(S)</b><br/>' + '<br/><br/>'.join(empresas_texto), estilo_meta),
            Paragraph('<b>GENERADO POR</b><br/>' + '<br/>'.join(persona_lineas), estilo_meta),
        ]],
        colWidths=[ancho * 0.59, ancho * 0.41],
        hAlign='LEFT',
    )
    metadatos.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F5F8FC')),
        ('BOX', (0, 0), (-1, -1), 0.6, colors.HexColor('#DCE3EE')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 9),
        ('RIGHTPADDING', (0, 0), (-1, -1), 9),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    return [marca, Spacer(1, 8), metadatos, Spacer(1, 12)]


def _construir_pdf(titulo, nombre_archivo, request, empresas, contenido):
    buffer = BytesIO()
    pagina = portrait(A4)
    documento = SimpleDocTemplate(
        buffer,
        pagesize=pagina,
        title=titulo,
        author='ObrasAIR',
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )
    estilos = _estilos_pdf()
    flujo = _encabezado_reporte_pdf(documento, empresas, request.user, estilos)
    flujo.extend([
        Paragraph(escape(titulo), estilos['titulo']),
        *contenido,
    ])
    documento.build(flujo)

    respuesta = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    respuesta['Content-Disposition'] = f'inline; filename="{nombre_archivo}"'
    return respuesta


def _respuesta_pdf(titulo, encabezados, filas, nombre_archivo, request, empresas):
    estilos = _estilos_pdf()
    if filas:
        datos = [[_parrafo_pdf(texto, estilos['encabezado']) for texto in encabezados]]
        datos.extend([
            [_parrafo_pdf(valor, estilos['celda']) for valor in fila]
            for fila in filas
        ])
        ancho = portrait(A4)[0] - 3 * cm
        tabla = Table(
            datos,
            colWidths=[ancho / len(encabezados)] * len(encabezados),
            repeatRows=1,
            hAlign='LEFT',
        )
        contenido = [_estilizar_tabla_pdf(tabla)]
    else:
        contenido = [Paragraph(
            'No hay resultados para los filtros seleccionados.',
            estilos['celda'],
        )]
    return _construir_pdf(titulo, nombre_archivo, request, empresas, contenido)


def _tabla_oferta_postulados_pdf(oferta, datos_oferta, postulaciones, ancho):
    estilos = _estilos_pdf()
    datos = [[
        _parrafo_pdf(f'Oferta: {oferta.nombre}', estilos['encabezado']),
        '',
        '',
        '',
    ]]
    filas_oferta = []
    for etiqueta, valor in datos_oferta:
        indice = len(datos)
        filas_oferta.append(indice)
        datos.append([
            _parrafo_pdf(etiqueta, estilos['etiqueta']),
            _parrafo_pdf(valor, estilos['celda']),
            '',
            '',
        ])

    fila_encabezado_postulantes = len(datos)
    datos.append([
        _parrafo_pdf(texto, estilos['encabezado'])
        for texto in ('Aspirante', 'Documento', 'Contacto', 'Estado / fecha / hoja de vida')
    ])
    filas_postulantes = []
    for postulacion in postulaciones:
        usuario = postulacion.usuario
        filas_postulantes.append(len(datos))
        datos.append([
            _parrafo_pdf(usuario.get_full_name(), estilos['celda']),
            _parrafo_pdf(
                f'{usuario.get_tipo_documento_display()} {usuario.numero_documento}',
                estilos['celda'],
            ),
            Paragraph(
                f'{escape(usuario.email)}<br/>Tel. {escape(str(usuario.telefono))}',
                estilos['celda'],
            ),
            Paragraph(
                f'Estado: {escape(postulacion.get_estado_display())}<br/>'
                f'Postulado: {timezone.localtime(postulacion.fecha_postulacion).strftime("%d/%m/%Y")}<br/>'
                f'Hoja de vida: {"Sí" if getattr(usuario, "hoja_vida", None) else "No"}',
                estilos['celda'],
            ),
        ])
    if not postulaciones:
        filas_postulantes.append(len(datos))
        datos.append([
            _parrafo_pdf('Sin postulados', estilos['celda']),
            '',
            '',
            '',
        ])

    fila_fechas = len(datos)
    datos.extend([
        [
            _parrafo_pdf('Fecha de creación', estilos['etiqueta']),
            _parrafo_pdf(
                timezone.localtime(oferta.fecha_creacion).strftime('%d/%m/%Y'),
                estilos['celda'],
            ),
            _parrafo_pdf('Fecha de cierre', estilos['etiqueta']),
            _parrafo_pdf(
                timezone.localtime(oferta.fecha_cierre).strftime('%d/%m/%Y'),
                estilos['celda'],
            ),
        ],
    ])

    tabla = Table(
        datos,
        colWidths=[ancho * fraccion for fraccion in (0.18, 0.16, 0.31, 0.35)],
        repeatRows=1,
        hAlign='LEFT',
    )
    reglas = [
        ('SPAN', (0, 0), (-1, 0)),
        ('BACKGROUND', (0, 0), (-1, 0), estilos['azul']),
        ('BACKGROUND', (0, fila_encabezado_postulantes),
         (-1, fila_encabezado_postulantes), estilos['azul']),
        ('GRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#DCE3EE')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('BACKGROUND', (0, fila_fechas), (-1, fila_fechas),
         colors.HexColor('#F5F8FC')),
    ]
    for fila in filas_oferta + filas_postulantes:
        if fila % 2:
            reglas.append(('BACKGROUND', (0, fila), (-1, fila), colors.HexColor('#F2F5FA')))
    for fila in filas_oferta:
        reglas.append(('SPAN', (1, fila), (3, fila)))
    if not postulaciones:
        reglas.append(('SPAN', (0, filas_postulantes[0]), (-1, filas_postulantes[0])))
    tabla.setStyle(TableStyle(reglas))
    return tabla


class EmpresaPostulacionesPdfView(SoloRepresentanteMixin, View):
    def get(self, request):
        empresas, _, postulaciones, f, _ = _consultar_postulaciones_empresa(request)
        postulaciones = list(_ordenar_postulaciones(postulaciones, f['orden']))
        ofertas = {}
        for postulacion in postulaciones:
            grupo = ofertas.setdefault(postulacion.oferta_id, {
                'oferta': postulacion.oferta,
                'postulaciones': [],
            })
            grupo['postulaciones'].append(postulacion)

        empresas_reporte = {
            grupo['oferta'].empresa_id: grupo['oferta'].empresa
            for grupo in ofertas.values()
        }
        empresas_reporte = sorted(
            empresas_reporte.values(),
            key=lambda empresa: empresa.nombre_comercial,
        ) or empresas

        pagina = portrait(A4)
        ancho = pagina[0] - (1.5 * cm * 2)
        contenido = []
        grupos_ordenados = sorted(
            ofertas.values(),
            key=lambda grupo: (
                grupo['oferta'].empresa.nombre_comercial,
                grupo['oferta'].nombre,
            ),
        )
        for grupo in grupos_ordenados:
            oferta = grupo['oferta']
            lugar = ', '.join(filter(None, (
                oferta.direccion,
                oferta.empresa.ciudad,
                oferta.empresa.departamento,
            )))
            contenido.extend([
                _tabla_oferta_postulados_pdf(oferta, [
                    ('Requisitos', oferta.requisitos),
                    ('Descripción', oferta.descripcion),
                    ('Lugar', lugar),
                ], grupo['postulaciones'], ancho),
                Spacer(1, 12),
            ])
        if not contenido:
            contenido.append(Paragraph(
                'No hay resultados para los filtros seleccionados.',
                _estilos_pdf()['celda'],
            ))
        return _construir_pdf(
            'Reporte de postulaciones',
            'reporte_postulaciones.pdf',
            request,
            empresas_reporte,
            contenido,
        )


class EmpresaOfertasPdfView(SoloRepresentanteMixin, View):
    def get(self, request):
        empresas, ofertas, postulaciones, _, ahora = _consultar_postulaciones_empresa(request)
        conteos = dict(
            postulaciones.order_by().values('oferta_id')
            .annotate(total=Count('pk'))
            .values_list('oferta_id', 'total')
        )
        ofertas = ofertas.filter(pk__in=list(conteos)).order_by(
            'empresa__nombre_comercial', '-fecha_creacion')
        filas = [
            (
                oferta.empresa.nombre_comercial,
                oferta.nombre,
                'Abierta' if oferta_vigente(oferta, ahora) else 'Cerrada',
                oferta.fecha_cierre.strftime('%d/%m/%Y'),
                conteos[oferta.pk],
            )
            for oferta in ofertas
        ]
        return _respuesta_pdf(
            'Reporte de ofertas con postulados',
            ['Empresa', 'Oferta', 'Vigencia', 'Fecha de cierre', 'Postulados'],
            filas,
            'reporte_ofertas_postulados.pdf',
            request,
            empresas,
        )


class EmpresaOfertaPostuladosPdfView(SoloRepresentanteMixin, View):
    def get(self, request, pk):
        empresas_usuario = Empresa.objects.filter(
            representantes__usuario=request.user,
            representantes__activo=True,
            activa=True,
        )
        oferta = get_object_or_404(
            OfertaEmpleo.objects.filter(empresa__in=empresas_usuario),
            pk=pk,
        )
        postulaciones = list(
            Postulacion.objects.filter(oferta=oferta)
            .select_related('usuario', 'usuario__hoja_vida')
            .order_by('usuario__primer_apellido', 'usuario__primer_nombre', 'pk')
        )

        pagina = portrait(A4)
        ancho = pagina[0] - (1.5 * cm * 2)
        estilos = _estilos_pdf()
        salario = '$' + f'{oferta.salario:,}'.replace(',', '.')
        jornada = oferta.get_jornada_display()
        if oferta.tiempo_horas:
            jornada = f'{jornada} ({oferta.tiempo_horas} horas)'
        lugar = ', '.join(filter(None, (
            oferta.direccion,
            oferta.empresa.ciudad,
            oferta.empresa.departamento,
        )))
        datos_oferta = [
            ('Empresa', oferta.empresa.nombre_comercial),
            ('Oferta', oferta.nombre),
            ('Estado', 'Activa' if oferta.activa else 'Inactiva'),
            ('Salario mensual', f'{salario} / mes'),
            ('Jornada', jornada),
            ('Tipo de contrato', oferta.get_tipo_contrato_display()),
            ('Lugar', lugar),
            ('Descripción', oferta.descripcion),
            ('Requisitos', oferta.requisitos),
        ]
        if oferta.tiempo_horas:
            datos_oferta.append(('Horas', str(oferta.tiempo_horas)))
        contenido = [
            _tabla_oferta_postulados_pdf(oferta, datos_oferta, postulaciones, ancho),
        ]
        return _construir_pdf(
            f'Reporte de oferta: {oferta.nombre}',
            f'reporte_oferta_{oferta.pk}_postulados.pdf',
            request,
            [oferta.empresa],
            contenido,
        )


class EmpresaHojaVidaView(SoloRepresentanteMixin, View):
    def get(self, request, pk):
        postulacion = get_object_or_404(
            Postulacion.objects.select_related('usuario', 'oferta__empresa').filter(
                oferta__empresa__in=Empresa.objects.filter(
                    representantes__usuario=request.user,
                    representantes__activo=True,
                    activa=True,
                )
            ),
            pk=pk,
        )
        hoja = get_object_or_404(HojaVida, usuario=postulacion.usuario)
        try:
            return FileResponse(
                hoja.archivo.open('rb'),
                content_type='application/pdf',
                filename=hoja.nombre_archivo,
            )
        except FileNotFoundError:
            raise Http404('No se encontró la hoja de vida en el servidor.')


class EmpresaPostulacionEstadoView(SoloRepresentanteMixin, View):
    def post(self, request, pk):
        postulacion = get_object_or_404(
            Postulacion.objects.filter(
                oferta__empresa__in=Empresa.objects.filter(
                    representantes__usuario=request.user,
                    representantes__activo=True,
                    activa=True,
                )
            ),
            pk=pk,
        )
        destino = request.POST.get('next', '')
        if not url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}):
            destino = reverse('empresa_postulaciones')

        nuevo_estado = request.POST.get('estado', '')
        if nuevo_estado not in ESTADOS_EDITABLES_EMPRESA:
            messages.error(request, 'Elige un estado válido para la postulación.')
        elif postulacion.estado == Estado.RETIRADA.value:
            messages.error(request, 'No puedes cambiar el estado de una postulación retirada.')
        elif postulacion.estado == nuevo_estado:
            messages.info(request, 'La postulación ya tiene ese estado.')
        else:
            postulacion.estado = nuevo_estado
            postulacion.save(update_fields=['estado', 'fecha_actualizacion'])
            messages.success(request, 'El estado de la postulación se actualizó correctamente.')
        return redirect(destino)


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