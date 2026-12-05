from datetime import datetime, time, timedelta
import re

from django.http import Http404
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from oferta_empleo.models import Empresa, OfertaEmpleo, RepresentanteEmpresa
from usuarios.models import Rol, Usuario
from .models import Postulacion
from .views import EmpresaOfertaPostuladosPdfView, EmpresaPostulacionesView


class EmpresaOfertaPostuladosPdfTests(TestCase):
    def setUp(self):
        rol_empresa, _ = Rol.objects.get_or_create(tipo_rol=Rol.Tipo.EMPRESA)
        rol_aspirante, _ = Rol.objects.get_or_create(tipo_rol=Rol.Tipo.ASPIRANTE)
        self.representante = self.crear_usuario(
            'representante@example.com', 1000000001, rol_empresa, 'Rosa', 'Prueba')
        self.empresa = Empresa.objects.create(
            nit=9000000001,
            nombre_comercial='Constructora de prueba',
            razon_social='Constructora de prueba S.A.S.',
            departamento='Cundinamarca',
            ciudad='Bogotá',
            telefono=6015550101,
            email='empresa@example.com',
            direccion='Calle 10 # 20-30',
        )
        RepresentanteEmpresa.objects.create(
            usuario=self.representante,
            empresa=self.empresa,
            cargo='Representante legal',
        )
        self.oferta = OfertaEmpleo.objects.create(
            empresa=self.empresa,
            nombre='Maestro de obra',
            descripcion='Coordinar las actividades de construcción.',
            requisitos='Experiencia en obras civiles.',
            jornada=OfertaEmpleo.Jornada.COMPLETO,
            tipo_contrato=OfertaEmpleo.Contrato.OBRA,
            salario=3500000,
            direccion='Calle 30 # 15-10',
            fecha_cierre=timezone.now() + timedelta(days=30),
        )
        aspirante = self.crear_usuario(
            'aspirante@example.com', 1000000002, rol_aspirante, 'Ana', 'Aspirante')
        Postulacion.objects.create(usuario=aspirante, oferta=self.oferta)
        self.request_factory = RequestFactory()

    def crear_usuario(self, email, documento, rol, nombre, apellido):
        return Usuario.objects.create_user(
            email=email,
            password='Prueba-segura-123!',
            rol=rol,
            tipo_documento=Usuario.TipoDocumento.CC,
            numero_documento=documento,
            primer_nombre=nombre,
            primer_apellido=apellido,
            telefono=3005550101,
            direccion='Carrera 10 # 20-30',
        )

    def assert_pdf_a4_vertical(self, respuesta):
        media_box = re.search(
            rb'/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]',
            respuesta.content,
        )
        self.assertIsNotNone(media_box)
        ancho, alto = (float(valor) for valor in media_box.groups())
        self.assertAlmostEqual(ancho, 595.2756, places=2)
        self.assertAlmostEqual(alto, 841.8898, places=2)

    def test_representante_puede_generar_pdf_de_su_oferta(self):
        self.client.force_login(self.representante)

        respuesta = self.client.get(reverse(
            'empresa_oferta_postulados_pdf',
            kwargs={'pk': self.oferta.pk},
        ))

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta['Content-Type'], 'application/pdf')
        self.assertIn(f'reporte_oferta_{self.oferta.pk}_postulados.pdf',
                      respuesta['Content-Disposition'])
        self.assertTrue(respuesta.content.startswith(b'%PDF'))
        self.assertIn(b'/Subtype /Image', respuesta.content)
        self.assert_pdf_a4_vertical(respuesta)

        respuesta_postulaciones = self.client.get(reverse('empresa_postulaciones_pdf'))

        self.assertEqual(respuesta_postulaciones.status_code, 200)
        self.assertEqual(respuesta_postulaciones['Content-Type'], 'application/pdf')
        self.assertTrue(respuesta_postulaciones.content.startswith(b'%PDF'))
        self.assertIn(b'/Subtype /Image', respuesta_postulaciones.content)
        self.assert_pdf_a4_vertical(respuesta_postulaciones)

        respuesta_ofertas = self.client.get(reverse('empresa_ofertas_pdf'))

        self.assertEqual(respuesta_ofertas.status_code, 200)
        self.assertEqual(respuesta_ofertas['Content-Type'], 'application/pdf')
        self.assertIn(b'/Subtype /Image', respuesta_ofertas.content)
        self.assert_pdf_a4_vertical(respuesta_ofertas)

        Postulacion.objects.filter(oferta=self.oferta).delete()
        respuesta_sin_postulados = self.client.get(reverse(
            'empresa_oferta_postulados_pdf',
            kwargs={'pk': self.oferta.pk},
        ))

        self.assertEqual(respuesta_sin_postulados.status_code, 200)
        self.assert_pdf_a4_vertical(respuesta_sin_postulados)

    def test_representante_no_puede_generar_reporte_de_empresa_ajena(self):
        rol_empresa = Rol.objects.get(tipo_rol=Rol.Tipo.EMPRESA)
        otro_representante = self.crear_usuario(
            'otro@example.com', 1000000003, rol_empresa, 'Luis', 'Ajeno')
        request = self.request_factory.get(reverse(
            'empresa_oferta_postulados_pdf',
            kwargs={'pk': self.oferta.pk},
        ))
        request.user = otro_representante

        with self.assertRaises(Http404):
            EmpresaOfertaPostuladosPdfView.as_view()(request, pk=self.oferta.pk)

    def test_empresa_filtra_postulaciones_por_rango_de_fechas_inclusivo(self):
        hoy = timezone.localdate()
        desde = hoy - timedelta(days=5)
        original = Postulacion.objects.get(oferta=self.oferta)
        aspirante = self.crear_usuario(
            'otro-aspirante@example.com', 1000000004,
            Rol.objects.get(tipo_rol=Rol.Tipo.ASPIRANTE), 'Eva', 'Aspirante')
        limite = Postulacion.objects.create(usuario=aspirante, oferta=self.oferta)
        posterior_aspirante = self.crear_usuario(
            'posterior@example.com', 1000000005,
            Rol.objects.get(tipo_rol=Rol.Tipo.ASPIRANTE), 'Leo', 'Posterior')
        posterior = Postulacion.objects.create(
            usuario=posterior_aspirante, oferta=self.oferta)

        Postulacion.objects.filter(pk=original.pk).update(
            fecha_postulacion=timezone.make_aware(datetime.combine(
                hoy - timedelta(days=10), time.min)))
        Postulacion.objects.filter(pk=limite.pk).update(
            fecha_postulacion=timezone.make_aware(datetime.combine(desde, time.min)))
        Postulacion.objects.filter(pk=posterior.pk).update(
            fecha_postulacion=timezone.make_aware(datetime.combine(hoy, time.min)))

        request = self.request_factory.get(reverse('empresa_postulaciones'), {
            'desde': desde.isoformat(),
            'hasta': desde.isoformat(),
        })
        request.user = self.representante
        respuesta = EmpresaPostulacionesView.as_view()(request)

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context_data['total'], 1)
        self.assertEqual(respuesta.context_data['f']['desde'], desde.isoformat())
        self.assertEqual(respuesta.context_data['f']['hasta'], desde.isoformat())
