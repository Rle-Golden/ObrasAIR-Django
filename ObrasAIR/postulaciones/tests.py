from datetime import timedelta

from django.http import Http404
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from oferta_empleo.models import Empresa, OfertaEmpleo, RepresentanteEmpresa
from usuarios.models import Rol, Usuario
from .models import Postulacion
from .views import EmpresaOfertaPostuladosPdfView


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
