from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.core.exceptions import ValidationError
from django.contrib.messages.storage.fallback import FallbackStorage
from django.test import SimpleTestCase
from django.test import RequestFactory
from django.urls import reverse

from .forms import RegistroForm
from .views import EmpresaGestionView, SoloAspiranteMixin, SoloRepresentanteMixin


class ValidacionRegistroTests(SimpleTestCase):
    def setUp(self):
        self.form = RegistroForm()

    def test_campos_numericos_rechazan_letras(self):
        valores = {
            'numero_documento': '1234a6',
            'nit': '1234a6',
            'telefono': '31234567a9',
            'telefono_empresa': '31234567a9',
        }
        for nombre, valor in valores.items():
            with self.subTest(campo=nombre):
                with self.assertRaises(ValidationError):
                    self.form.fields[nombre].clean(valor)

    def test_telefono_empresa_admite_fijos_compuestos_solo_por_digitos(self):
        self.assertEqual(self.form.fields['telefono_empresa'].clean('6015551234'), '6015551234')
        with self.assertRaises(ValidationError):
            self.form.fields['telefono_empresa'].clean('601-555-1234')

    def test_campos_de_solo_letras_rechazan_numeros_y_simbolos(self):
        valores = {
            'primer_nombre': 'Ana3',
            'segundo_apellido': 'Pérez!',
            'ciudad': 'Cali2',
            'cargo': 'Gerente@',
        }
        for nombre, valor in valores.items():
            with self.subTest(campo=nombre):
                with self.assertRaises(ValidationError):
                    self.form.fields[nombre].clean(valor)

    def test_nombres_empresariales_permiten_puntuacion_legal_y_rechazan_markup(self):
        for nombre in ('nombre_comercial', 'razon_social'):
            with self.subTest(campo=nombre):
                self.assertEqual(
                    self.form.fields[nombre].clean('Construcciones & Obras S.A.S.'),
                    'Construcciones & Obras S.A.S.',
                )
                with self.assertRaises(ValidationError):
                    self.form.fields[nombre].clean('<script>alert(1)</script>')

    def test_email_y_direccion_tienen_formato_validado(self):
        for nombre in ('email', 'email_empresa'):
            with self.subTest(campo=nombre):
                self.assertEqual(
                    self.form.fields[nombre].clean('persona@example.com'),
                    'persona@example.com',
                )
                with self.assertRaises(ValidationError):
                    self.form.fields[nombre].clean('persona@')

        for nombre in ('direccion', 'direccion_empresa'):
            with self.subTest(campo=nombre):
                self.assertEqual(
                    self.form.fields[nombre].clean('Calle 10 # 3-40, Apto. 2'),
                    'Calle 10 # 3-40, Apto. 2',
                )
                with self.assertRaises(ValidationError):
                    self.form.fields[nombre].clean('!!! <script>')


class PermisosGestionEmpresaTests(SimpleTestCase):
    def test_representante_secundario_puede_consultar_en_solo_lectura(self):
        usuario = object()
        empresa = MagicMock()
        empresa.representantes.filter.return_value.select_related.return_value = ['representante']
        empresa.ofertas.count.return_value = 2
        empresa.ofertas.filter.return_value.count.return_value = 1
        campo = SimpleNamespace(disabled=False)
        formulario = SimpleNamespace(fields={'nombre_comercial': campo})
        request = SimpleNamespace(user=usuario)

        with (
            patch('usuarios.views.vinculo_activo', return_value=SimpleNamespace(empresa=empresa)),
            patch('usuarios.views.es_representante_principal', return_value=False),
            patch('usuarios.views.EmpresaForm', return_value=formulario),
            patch('usuarios.views.Postulacion.objects.filter') as filtrar_postulaciones,
        ):
            filtrar_postulaciones.return_value.count.return_value = 0
            contexto = EmpresaGestionView()._contexto(request)

        self.assertIs(contexto['empresa'], empresa)
        self.assertFalse(contexto['puede_editar'])
        self.assertTrue(campo.disabled)
        self.assertEqual(contexto['representantes'], ['representante'])

    def test_representante_secundario_no_puede_enviar_cambios(self):
        request = RequestFactory().post('/empresa/gestion/', data={'nombre_comercial': 'Otro nombre'})
        request.user = object()
        request.session = {}
        request._messages = FallbackStorage(request)
        vinculo = SimpleNamespace(empresa=SimpleNamespace(pk=7))

        with (
            patch('usuarios.views.vinculo_activo', return_value=vinculo),
            patch('usuarios.views.es_representante_principal', return_value=False),
            patch('usuarios.views.EmpresaForm') as formulario,
        ):
            response = EmpresaGestionView().post(request)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('empresa_gestion'))
        formulario.assert_not_called()

    def test_aspirante_aprobado_llega_al_panel_de_empresa(self):
        usuario = SimpleNamespace(
            is_authenticated=True,
            rol=SimpleNamespace(tipo_rol='Representante de empresa'),
        )
        vista = SoloAspiranteMixin()
        vista.request = SimpleNamespace(user=usuario)

        respuesta = vista.handle_no_permission()

        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta.url, reverse('empresa_index'))

    def test_solicitud_pendiente_redirige_al_panel_de_aspirante(self):
        usuario = SimpleNamespace(
            is_authenticated=True,
            rol=SimpleNamespace(tipo_rol='Aspirante'),
        )
        vista = SoloRepresentanteMixin()
        vista.request = SimpleNamespace(user=usuario)

        respuesta = vista.handle_no_permission()

        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta.url, reverse('aspirante_index'))
