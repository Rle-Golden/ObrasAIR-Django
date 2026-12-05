import csv
from datetime import timedelta
from io import StringIO
from types import SimpleNamespace

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.paginator import Paginator
from django.core.exceptions import ValidationError
from django.forms import Select
from django.template.loader import get_template
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.urls import resolve, reverse
from django.utils import timezone

from .forms import OfertaEmpleoForm
from .models import Empresa, OfertaEmpleo, RepresentanteEmpresa
from .views import EmpresaOfertasCargaMasivaView
from usuarios.models import Rol, Usuario


class ValidacionSalarioOfertaTests(SimpleTestCase):
    def formulario_con_salario(self, salario):
        return OfertaEmpleoForm(data={
            'nombre': 'Ayudante de obra',
            'descripcion': 'Apoyar las actividades del frente de obra.',
            'requisitos': 'Experiencia basica y disponibilidad presencial.',
            'jornada': 'completo',
            'tiempo_horas': '',
            'tipo_contrato': 'fijo',
            'salario': salario,
            'direccion': 'Calle 10 # 3-40',
            'fecha_cierre': (timezone.localdate() + timedelta(days=1)).isoformat(),
        })

    def test_rechaza_salario_inferior_a_500000(self):
        formulario = self.formulario_con_salario(499999)

        self.assertFalse(formulario.is_valid())
        self.assertIn('salario', formulario.errors)

    def test_acepta_salario_minimo_de_500000(self):
        formulario = self.formulario_con_salario(500000)

        self.assertTrue(formulario.is_valid(), formulario.errors)


class OfertasEmpresaRutasTests(SimpleTestCase):
    def test_nombre_de_oferta_es_un_selector_de_cargos_agrupados(self):
        campo = OfertaEmpleoForm().fields['nombre']
        cargos = {
            cargo
            for _, grupo in campo.choices
            if isinstance(grupo, (list, tuple))
            for cargo, _ in grupo
        }

        self.assertIsInstance(campo.widget, Select)
        self.assertIn('Ayudante de obra', cargos)
        self.assertIn('Maestro de obra', cargos)
        self.assertIn('Ingeniero geotécnico', cargos)
        self.assertIn('Gerente de proyecto de construcción', cargos)
        limite = OfertaEmpleo._meta.get_field('nombre').max_length
        self.assertLessEqual(max(map(len, cargos)), limite)
        with self.assertRaises(ValidationError):
            campo.clean('Cargo no listado')

    def test_editar_oferta_con_cargo_legacy_conserva_su_opcion(self):
        oferta = OfertaEmpleo(nombre='Cargo existente', fecha_cierre=timezone.now())
        oferta.pk = 7

        formulario = OfertaEmpleoForm(instance=oferta)
        cargos = {
            cargo
            for _, grupo in formulario.fields['nombre'].choices
            if isinstance(grupo, (list, tuple))
            for cargo, _ in grupo
        }

        self.assertIn('Cargo existente', cargos)
        self.assertEqual(formulario['nombre'].value(), 'Cargo existente')

    def test_enlaces_del_panel_y_acciones_de_ofertas_tienen_ruta(self):
        rutas = (
            ('empresa_index', (), '/empresa/'),
            ('empresa_ofertas', (), '/empresa/ofertas/'),
            ('empresa_postulaciones', (), '/empresa/postulaciones/'),
            ('empresa_gestion', (), '/empresa/gestion/'),
            ('empresa_perfil', (), '/empresa/perfil/'),
            ('logout', (), '/cerrar-sesion/'),
            ('empresa_oferta_crear', (), '/empresa/ofertas/crear/'),
            ('empresa_ofertas_carga_masiva', (), '/empresa/ofertas/carga-masiva/'),
            ('empresa_ofertas_csv_ejemplo', (), '/empresa/ofertas/ejemplo-csv/'),
            ('empresa_oferta_editar', (7,), '/empresa/ofertas/7/editar/'),
            ('empresa_oferta_estado', (7,), '/empresa/ofertas/7/estado/'),
            ('empresa_oferta_eliminar', (7,), '/empresa/ofertas/7/eliminar/'),
        )

        for nombre, args, ruta_esperada in rutas:
            with self.subTest(nombre=nombre):
                self.assertEqual(reverse(nombre, args=args), ruta_esperada)

    def test_pagina_de_ofertas_renderiza_su_menu_y_formulario(self):
        request = RequestFactory().get('/empresa/ofertas/?vista=mias')
        request.resolver_match = resolve('/empresa/ofertas/')
        contexto = {
            'request': request,
            'empresa': SimpleNamespace(nombre_comercial='ObrasAIR', activa=True),
            'mias': True,
            'pagina': Paginator([], 6).get_page(1),
            'total': 0,
            'total_mias': 0,
            'f': {'q': '', 'estado': '', 'jornada': '', 'contrato': '', 'salario': '', 'orden': ''},
            'hay_filtros': False,
            'jornadas': (),
            'contratos': (),
            'ahora': None,
            'puede_publicar': True,
            'form': OfertaEmpleoForm(),
            'form_action': reverse('empresa_oferta_crear'),
            'titulo_modal': 'Publicar oferta',
            'abrir_modal': False,
            'solicitudes_pendientes': 0,
        }

        html = get_template('oferta_empleo/empresa/ofertas.html').render(contexto)

        self.assertIn('href="/empresa/ofertas/"', html)
        self.assertIn('href="/empresa/postulaciones/"', html)
        self.assertIn('action="/empresa/ofertas/crear/"', html)
        self.assertIn("formOferta.action = '/empresa/ofertas/crear/';", html)
        self.assertIn('Carga masiva', html)
        self.assertIn('name="archivo_csv"', html)
        self.assertIn('Ejemplo de archivo', html)


class CargaMasivaOfertasTests(TestCase):
    def setUp(self):
        rol, _ = Rol.objects.get_or_create(tipo_rol=Rol.Tipo.EMPRESA)
        self.usuario = Usuario.objects.create_user(
            email='representante-csv@example.com',
            password='Prueba-segura-123!',
            rol=rol,
            tipo_documento=Usuario.TipoDocumento.CC,
            numero_documento=9000000091,
            primer_nombre='Rosa',
            primer_apellido='Prueba',
            telefono=3005550191,
            direccion='Calle 10 # 20-30',
        )
        self.empresa = Empresa.objects.create(
            nit=9000000091,
            nombre_comercial='Constructora CSV',
            razon_social='Constructora CSV S.A.S.',
            departamento='Cundinamarca',
            ciudad='Bogotá',
            telefono=6015550191,
            email='empresa-csv@example.com',
            direccion='Calle 10 # 20-30',
        )
        RepresentanteEmpresa.objects.create(
            usuario=self.usuario,
            empresa=self.empresa,
            cargo='Representante legal',
        )
        self.client.force_login(self.usuario)
        self.fecha_cierre = (timezone.localdate() + timedelta(days=30)).isoformat()

    def fila_oferta(self, **cambios):
        fila = {
            'nombre': 'Ayudante de obra',
            'descripcion': 'Apoyar las actividades del frente de obra.',
            'requisitos': 'Experiencia básica y disponibilidad presencial.',
            'jornada': 'completo',
            'tiempo_horas': '',
            'tipo_contrato': 'fijo',
            'salario': '1500000',
            'direccion': 'Carrera 10 # 20-30',
            'fecha_cierre': self.fecha_cierre,
        }
        fila.update(cambios)
        return [fila[campo] for campo in OfertaEmpleoForm.Meta.fields]

    def archivo_csv(self, filas):
        contenido = StringIO()
        escritor = csv.writer(contenido)
        escritor.writerow(OfertaEmpleoForm.Meta.fields)
        escritor.writerows(filas)
        return SimpleUploadedFile(
            'ofertas.csv',
            contenido.getvalue().encode('utf-8'),
            content_type='text/csv',
        )

    def test_descarga_ejemplo_csv_con_todas_las_columnas_del_formulario(self):
        respuesta = self.client.get(reverse('empresa_ofertas_csv_ejemplo'))

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta['Content-Type'], 'text/csv; charset=utf-8')
        self.assertIn('attachment; filename="ejemplo_ofertas.csv"',
                      respuesta['Content-Disposition'])
        lineas = list(csv.reader(StringIO(respuesta.content.decode('utf-8-sig'))))
        self.assertEqual(lineas, [OfertaEmpleoForm.Meta.fields])
        self.assertEqual(OfertaEmpleo.objects.filter(empresa=self.empresa).count(), 0)

    def test_subir_el_archivo_ejemplo_no_publica_ofertas_de_muestra(self):
        descarga = self.client.get(reverse('empresa_ofertas_csv_ejemplo'))
        archivo = SimpleUploadedFile(
            'ejemplo_ofertas.csv',
            descarga.content,
            content_type='text/csv',
        )
        request = RequestFactory().post(
            reverse('empresa_ofertas_carga_masiva'),
            {'archivo_csv': archivo},
        )
        request.user = self.usuario

        respuesta = EmpresaOfertasCargaMasivaView.as_view()(request)

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(OfertaEmpleo.objects.filter(empresa=self.empresa).count(), 0)
        self.assertIn(b'no contiene filas', respuesta.content)

    def test_carga_masiva_crea_todas_las_ofertas_validas_para_su_empresa(self):
        archivo = self.archivo_csv([
            self.fila_oferta(),
            self.fila_oferta(
                nombre='Operador de retroexcavadora',
                jornada='horas',
                tiempo_horas='8',
                tipo_contrato='obra',
            ),
        ])

        respuesta = self.client.post(
            reverse('empresa_ofertas_carga_masiva'),
            {'archivo_csv': archivo},
        )

        self.assertEqual(respuesta.status_code, 302)
        ofertas = OfertaEmpleo.objects.filter(empresa=self.empresa)
        self.assertEqual(ofertas.count(), 2)
        self.assertTrue(all(oferta.activa for oferta in ofertas))

    def test_una_fila_invalida_cancela_toda_la_carga(self):
        archivo = self.archivo_csv([
            self.fila_oferta(),
            self.fila_oferta(salario='400000'),
        ])

        request = RequestFactory().post(
            reverse('empresa_ofertas_carga_masiva'),
            {'archivo_csv': archivo},
        )
        request.user = self.usuario
        respuesta = EmpresaOfertasCargaMasivaView.as_view()(request)

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(OfertaEmpleo.objects.filter(empresa=self.empresa).count(), 0)
        self.assertIn(b'data-abrir="1"', respuesta.content)
        self.assertIn('Fila 3'.encode(), respuesta.content)
