from io import BytesIO
from xml.sax.saxutils import escape

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Prefetch, Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import TemplateView

from oferta_empleo.models import Empresa, OfertaEmpleo
from usuarios.models import HojaVida
from usuarios.views import SoloAspiranteMixin, SoloRepresentanteMixin
from .models import Postulacion
from .reglas import (ESTADOS_RETIRABLES, MENSAJES_ESTADO, PASOS, Estado, clase_estado,
                     oferta_vigente)

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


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
        for campo in ('jornada', 'desde', 'hasta'):
            params.pop(campo, None)
        filtros = ('q', 'estado', 'oferta', 'empresa', 'vigencia', 'contrato')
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


def _respuesta_pdf(titulo, encabezados, filas, nombre_archivo):
    buffer = BytesIO()
    pagina = landscape(A4)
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
    color_titulo = colors.HexColor('#0D1F3C')
    titulo_estilo = ParagraphStyle(
        'TituloReportePostulaciones',
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=color_titulo,
    )
    celda = ParagraphStyle('CeldaReportePostulaciones', fontName='Helvetica', fontSize=8, leading=10)
    encabezado = ParagraphStyle(
        'EncabezadoReportePostulaciones',
        parent=celda,
        fontName='Helvetica-Bold',
        textColor=colors.white,
    )
    datos = [[Paragraph(escape(str(texto)), encabezado) for texto in encabezados]]
    datos.extend([
        [Paragraph(escape(str(valor)), celda) for valor in fila]
        for fila in filas
    ])
    contenido = [
        Paragraph(escape(titulo), titulo_estilo),
        Spacer(1, 10),
    ]
    if filas:
        ancho = (pagina[0] - documento.leftMargin - documento.rightMargin) / len(encabezados)
        tabla = Table(datos, colWidths=[ancho] * len(encabezados), repeatRows=1)
        tabla.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), color_titulo),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F2F5FA')]),
            ('GRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#DCE3EE')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        contenido.append(tabla)
    else:
        contenido.append(Paragraph('No hay resultados para los filtros seleccionados.', celda))
    documento.build(contenido)

    respuesta = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    respuesta['Content-Disposition'] = f'inline; filename="{nombre_archivo}"'
    return respuesta


class EmpresaPostulacionesPdfView(SoloRepresentanteMixin, View):
    def get(self, request):
        _, _, postulaciones, f, _ = _consultar_postulaciones_empresa(request)
        postulaciones = _ordenar_postulaciones(postulaciones, f['orden'])
        filas = [
            (
                post.usuario.get_full_name(),
                f'{post.usuario.get_tipo_documento_display()} {post.usuario.numero_documento}',
                post.oferta.nombre,
                post.oferta.empresa.nombre_comercial,
                post.get_estado_display(),
                timezone.localtime(post.fecha_postulacion).strftime('%d/%m/%Y'),
            )
            for post in postulaciones
        ]
        return _respuesta_pdf(
            'Reporte de postulaciones',
            ['Aspirante', 'Documento', 'Oferta', 'Empresa', 'Estado', 'Fecha'],
            filas,
            'reporte_postulaciones.pdf',
        )


class EmpresaOfertasPdfView(SoloRepresentanteMixin, View):
    def get(self, request):
        _, ofertas, postulaciones, _, ahora = _consultar_postulaciones_empresa(request)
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

        buffer = BytesIO()
        pagina = landscape(A4)
        documento = SimpleDocTemplate(
            buffer,
            pagesize=pagina,
            title=f'Reporte de oferta: {oferta.nombre}',
            author='ObrasAIR',
            leftMargin=1.4 * cm,
            rightMargin=1.4 * cm,
            topMargin=1.3 * cm,
            bottomMargin=1.3 * cm,
        )
        titulo_estilo = ParagraphStyle(
            'TituloReporteOferta',
            fontName='Helvetica-Bold',
            fontSize=19,
            leading=23,
            textColor=colors.HexColor('#0D1F3C'),
            spaceAfter=4,
        )
        oferta_estilo = ParagraphStyle(
            'NombreOfertaReporte',
            fontName='Helvetica-Bold',
            fontSize=13,
            leading=16,
            textColor=colors.HexColor('#1A3560'),
        )
        subtitulo_estilo = ParagraphStyle(
            'SubtituloReporteOferta',
            fontName='Helvetica',
            fontSize=9,
            leading=12,
            textColor=colors.HexColor('#455A7A'),
        )
        seccion_estilo = ParagraphStyle(
            'SeccionReporteOferta',
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=15,
            textColor=colors.HexColor('#0D1F3C'),
            spaceBefore=9,
            spaceAfter=5,
        )
        etiqueta_estilo = ParagraphStyle(
            'EtiquetaReporteOferta',
            fontName='Helvetica-Bold',
            fontSize=7.5,
            leading=9,
            textColor=colors.HexColor('#60738F'),
        )
        valor_tarjeta_estilo = ParagraphStyle(
            'ValorTarjetaReporteOferta',
            fontName='Helvetica-Bold',
            fontSize=10,
            leading=13,
            textColor=colors.HexColor('#0D1F3C'),
        )
        detalle_estilo = ParagraphStyle(
            'DetalleReporteOferta',
            fontName='Helvetica',
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor('#0D1F3C'),
        )
        celda_estilo = ParagraphStyle(
            'CeldaAspiranteReporte',
            fontName='Helvetica',
            fontSize=7.5,
            leading=9.5,
            textColor=colors.HexColor('#0D1F3C'),
        )
        encabezado_estilo = ParagraphStyle(
            'EncabezadoAspiranteReporte',
            parent=celda_estilo,
            fontName='Helvetica-Bold',
            textColor=colors.white,
        )

        def parrafo(texto, estilo):
            return Paragraph(escape(str(texto)), estilo)

        def parrafo_multilinea(texto, estilo):
            return Paragraph(escape(str(texto)).replace('\n', '<br/>'), estilo)

        salario = '$' + f'{oferta.salario:,}'.replace(',', '.')
        jornada = oferta.get_jornada_display()
        if oferta.tiempo_horas:
            jornada = f'{jornada} ({oferta.tiempo_horas} horas)'
        datos_oferta = [
            ('Salario mensual', f'{salario} / mes'),
            ('Jornada', jornada),
            ('Tipo de contrato', oferta.get_tipo_contrato_display()),
            ('Dirección del puesto', oferta.direccion),
            ('Fecha de publicación',
             timezone.localtime(oferta.fecha_creacion).strftime('%d/%m/%Y')),
            ('Cierre de postulaciones',
             timezone.localtime(oferta.fecha_cierre).strftime('%d/%m/%Y')),
        ]
        ancho_disponible = pagina[0] - documento.leftMargin - documento.rightMargin
        separacion_tarjetas = 0.2 * cm
        ancho_tarjeta = (ancho_disponible - 2 * separacion_tarjetas) / 3

        def tarjeta_dato(etiqueta, valor):
            tarjeta = Table(
                [[parrafo(etiqueta.upper(), etiqueta_estilo)],
                 [parrafo(valor, valor_tarjeta_estilo)]],
                colWidths=[ancho_tarjeta],
            )
            tarjeta.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F5F8FC')),
                ('BOX', (0, 0), (-1, -1), 0.6, colors.HexColor('#DCE5F0')),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LEFTPADDING', (0, 0), (-1, -1), 10),
                ('RIGHTPADDING', (0, 0), (-1, -1), 10),
                ('TOPPADDING', (0, 0), (-1, 0), 9),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 3),
                ('TOPPADDING', (0, 1), (-1, 1), 0),
                ('BOTTOMPADDING', (0, 1), (-1, 1), 9),
            ]))
            return tarjeta

        tarjetas_datos = [tarjeta_dato(etiqueta, valor)
                          for etiqueta, valor in datos_oferta]
        ancho_columnas = [
            ancho_tarjeta, separacion_tarjetas,
            ancho_tarjeta, separacion_tarjetas,
            ancho_tarjeta,
        ]
        bloque_datos = []
        for inicio in range(0, len(tarjetas_datos), 3):
            fila_tarjetas = []
            for tarjeta in tarjetas_datos[inicio:inicio + 3]:
                if fila_tarjetas:
                    fila_tarjetas.append('')
                fila_tarjetas.append(tarjeta)
            fila = Table([fila_tarjetas], colWidths=ancho_columnas, hAlign='LEFT')
            fila.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP')]))
            bloque_datos.append(fila)
            if inicio + 3 < len(tarjetas_datos):
                bloque_datos.append(Spacer(1, separacion_tarjetas))
        contenido = [
            parrafo('Reporte de oferta y postulaciones', titulo_estilo),
            parrafo(oferta.nombre, oferta_estilo),
            parrafo(
                f'{len(postulaciones)} '
                f'{"postulación" if len(postulaciones) == 1 else "postulaciones"}',
                subtitulo_estilo,
            ),
            Spacer(1, 8),
            parrafo('Resumen de la oferta', seccion_estilo),
        ]
        contenido.extend(bloque_datos)
        contenido.extend([
            Spacer(1, 6),
            parrafo('Descripción', seccion_estilo),
            parrafo_multilinea(oferta.descripcion, detalle_estilo),
            Spacer(1, 4),
            parrafo('Requisitos', seccion_estilo),
            parrafo_multilinea(oferta.requisitos, detalle_estilo),
            Spacer(1, 8),
            parrafo('Postulados', seccion_estilo),
        ])
        if postulaciones:
            filas = [[
                parrafo('Aspirante', encabezado_estilo),
                parrafo('Documento', encabezado_estilo),
                parrafo('Contacto', encabezado_estilo),
                parrafo('Estado', encabezado_estilo),
                parrafo('Fecha de postulación', encabezado_estilo),
                parrafo('Hoja de vida', encabezado_estilo),
            ]]
            for postulacion in postulaciones:
                usuario = postulacion.usuario
                hoja_vida = getattr(usuario, 'hoja_vida', None)
                contacto = Paragraph(
                    f'{escape(usuario.email)}<br/>Tel. {escape(str(usuario.telefono))}',
                    celda_estilo,
                )
                filas.append([
                    parrafo(usuario.get_full_name(), celda_estilo),
                    parrafo(
                        f'{usuario.get_tipo_documento_display()} {usuario.numero_documento}',
                        celda_estilo,
                    ),
                    contacto,
                    parrafo(postulacion.get_estado_display(), celda_estilo),
                    parrafo(
                        timezone.localtime(postulacion.fecha_postulacion).strftime('%d/%m/%Y'),
                        celda_estilo,
                    ),
                    parrafo('Sí' if hoja_vida else 'No', celda_estilo),
                ])
            tabla_postulados = Table(
                filas,
                colWidths=[4.2 * cm, 3.3 * cm, 8.6 * cm, 3.6 * cm, 4.1 * cm, 2.5 * cm],
                repeatRows=1,
                hAlign='LEFT',
            )
            tabla_postulados.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0D1F3C')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1),
                 [colors.white, colors.HexColor('#F2F5FA')]),
                ('GRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#DCE3EE')),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('LEFTPADDING', (0, 0), (-1, -1), 6),
                ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ]))
            contenido.append(tabla_postulados)
        else:
            contenido.append(parrafo('Esta oferta todavía no tiene postulados.', detalle_estilo))

        documento.build(contenido)
        respuesta = HttpResponse(buffer.getvalue(), content_type='application/pdf')
        respuesta['Content-Disposition'] = (
            f'inline; filename="reporte_oferta_{oferta.pk}_postulados.pdf"'
        )
        return respuesta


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