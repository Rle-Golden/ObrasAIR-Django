import base64
import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError
from urllib.parse import parse_qs

from django.core import mail
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.contrib.messages.storage.fallback import FallbackStorage
from django.core.mail import EmailMessage
from django.test import RequestFactory
from django.test import SimpleTestCase, TestCase, override_settings
from django.template.loader import render_to_string
from django.urls import reverse

from .email_backends import GmailAPIEmailBackend, GmailAPIError
from .forms import CambiarContrasenaForm, RecuperarContrasenaForm, RegistroForm
from .models import Usuario
from .views import EmpresaGestionView, SoloAspiranteMixin, SoloRepresentanteMixin

class GmailAPIEmailBackendTests(SimpleTestCase):
    class Respuesta:
        def __init__(self, contenido):
            self.contenido = contenido

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return self.contenido

    @override_settings(
        GMAIL_API_CLIENT_ID='cliente-prueba',
        GMAIL_API_CLIENT_SECRET='secreto-prueba',
        GMAIL_API_REFRESH_TOKEN='refresh-prueba',
        GMAIL_API_TIMEOUT=20,
    )
    def test_envia_correo_usando_oauth_y_gmail_api(self):
        respuestas = [
            self.Respuesta(b'{"access_token":"token-prueba"}'),
            self.Respuesta(b'{"id":"mensaje-prueba"}'),
        ]
        mensaje = EmailMessage(
            'Restablecer acceso',
            'Abre el enlace para cambiar tu contraseña.',
            'ObrasAIR <obrasair3@gmail.com>',
            ['aspirante@example.com'],
        )

        with patch('usuarios.email_backends.urlopen', side_effect=respuestas) as solicitar:
            enviados = GmailAPIEmailBackend().send_messages([mensaje])

        self.assertEqual(enviados, 1)
        self.assertEqual(
            solicitar.call_count,
            2,
        )
        solicitud_token = solicitar.call_args_list[0].args[0]
        solicitud_correo = solicitar.call_args_list[1].args[0]
        self.assertEqual(
            solicitud_token.full_url,
            'https://oauth2.googleapis.com/token',
        )
        self.assertEqual(
            parse_qs(solicitud_token.data.decode()),
            {
                'client_id': ['cliente-prueba'],
                'client_secret': ['secreto-prueba'],
                'refresh_token': ['refresh-prueba'],
                'grant_type': ['refresh_token'],
            },
        )
        self.assertEqual(
            solicitud_correo.full_url,
            'https://gmail.googleapis.com/gmail/v1/users/me/messages/send',
        )
        self.assertEqual(
            solicitud_correo.get_header('Authorization'),
            'Bearer token-prueba',
        )
        raw = json.loads(solicitud_correo.data.decode())['raw']
        correo_mime = base64.urlsafe_b64decode(
            raw + '=' * (-len(raw) % 4)
        )
        self.assertIn(b'From: ObrasAIR <obrasair3@gmail.com>', correo_mime)
        self.assertIn(b'To: aspirante@example.com', correo_mime)
        self.assertIn(b'Subject: Restablecer acceso', correo_mime)
        self.assertIn(
            'cambiar tu contraseña'.encode('utf-8'),
            correo_mime,
        )

    @override_settings(
        GMAIL_API_CLIENT_ID='',
        GMAIL_API_CLIENT_SECRET='',
        GMAIL_API_REFRESH_TOKEN='',
    )
    def test_falla_explicitamente_si_no_hay_credenciales(self):
        mensaje = EmailMessage(
            'Restablecer acceso',
            'Contenido',
            'ObrasAIR <obrasair3@gmail.com>',
            ['aspirante@example.com'],
        )

        with self.assertRaises(ImproperlyConfigured):
            GmailAPIEmailBackend().send_messages([mensaje])

    @override_settings(
        GMAIL_API_CLIENT_ID='cliente-prueba',
        GMAIL_API_CLIENT_SECRET='secreto-prueba',
        GMAIL_API_REFRESH_TOKEN='refresh-prueba',
        GMAIL_API_TIMEOUT=20,
    )
    def test_expone_los_errores_de_autorizacion_de_google(self):
        error = HTTPError(
            'https://oauth2.googleapis.com/token',
            401,
            'Forbidden',
            None,
            None,
        )
        mensaje = EmailMessage(
            'Restablecer acceso',
            'Contenido',
            'ObrasAIR <obrasair3@gmail.com>',
            ['aspirante@example.com'],
        )

        with patch('usuarios.email_backends.urlopen', side_effect=error):
            with self.assertRaisesRegex(GmailAPIError, 'HTTP 401'):
                GmailAPIEmailBackend().send_messages([mensaje])


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    DEFAULT_FROM_EMAIL='ObrasAIR <obrasair3@gmail.com>',
)
class RecuperacionContrasenaTests(TestCase):
    def setUp(self):
        self.email = 'aspirante@example.com'
        Usuario.objects.create_user(
            email=self.email,
            password='Clave-segura-123!',
            tipo_documento=Usuario.TipoDocumento.CC,
            numero_documento=123456789,
            primer_nombre='Ana',
            primer_apellido='Prueba',
            telefono=3005550101,
            direccion='Calle 10 # 20-30',
        )

    def test_envia_enlace_de_un_solo_uso_al_correo_registrado(self):
        form = RecuperarContrasenaForm(data={'email': self.email})
        self.assertTrue(form.is_valid())

        form.save(
            domain_override='obrasair.test',
            use_https=True,
            email_template_name='usuarios/password_reset_email.txt',
            subject_template_name='usuarios/password_reset_subject.txt',
        )

        self.assertEqual(len(mail.outbox), 1)
        correo = mail.outbox[0]
        self.assertEqual(correo.to, [self.email])
        self.assertEqual(correo.from_email, 'ObrasAIR <obrasair3@gmail.com>')
        self.assertIn('https://obrasair.test/recuperar-contrasena/', correo.body)

    def test_no_envia_correo_si_la_cuenta_no_existe(self):
        form = RecuperarContrasenaForm(data={'email': 'inexistente@example.com'})
        self.assertTrue(form.is_valid())

        form.save(
            domain_override='obrasair.test',
            email_template_name='usuarios/password_reset_email.txt',
            subject_template_name='usuarios/password_reset_subject.txt',
        )

        self.assertEqual(mail.outbox, [])


class ValidacionRegistroTests(SimpleTestCase):
    def setUp(self):
        self.form = RegistroForm()

    def _validar_clave_registro(self, password, email='ana@example.com'):
        data = {
            'rol': 'Aspirante',
            'tipo_documento': 'CC',
            'numero_documento': '12345678',
            'primer_nombre': 'Ana',
            'segundo_nombre': '',
            'primer_apellido': 'Lopez',
            'segundo_apellido': '',
            'email': email,
            'telefono': '3123456789',
            'direccion': 'Calle 10 # 3-40',
            'password': password,
            'confirmar_password': password,
        }
        with patch('usuarios.forms.Usuario.objects.filter') as buscar_usuario:
            buscar_usuario.return_value.exists.return_value = False
            form = RegistroForm(data=data)
            es_valido = form.is_valid()
        return es_valido, form

    def test_registro_rechaza_clave_sin_composicion_fuerte(self):
        es_valido, form = self._validar_clave_registro('ClaveLarga12345')

        self.assertFalse(es_valido)
        self.assertIn('password', form.errors)

    def test_registro_acepta_clave_fuerte(self):
        es_valido, form = self._validar_clave_registro('Roble-Azul-49!Luna')

        self.assertTrue(es_valido, form.errors)

    def test_registro_rechaza_clave_similar_al_correo(self):
        es_valido, form = self._validar_clave_registro('ana@example.com-123!Aa')

        self.assertFalse(es_valido)
        self.assertIn('password', form.errors)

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


class CambiarContrasenaFormTests(SimpleTestCase):
    @override_settings(LANGUAGE_CODE='es-co')
    def test_ayuda_de_validacion_de_contrasena_esta_en_espanol(self):
        form = CambiarContrasenaForm(user=None)
        texto_ayuda = str(form.fields['new_password1'].help_text)

        self.assertIn('contraseña', texto_ayuda.lower())
        self.assertNotIn('your password', texto_ayuda.lower())

    def test_requisitos_y_medidor_aparecen_debajo_de_confirmar_contrasena(self):
        form = CambiarContrasenaForm(user=None)
        html = render_to_string(
            'usuarios/password_reset_confirm.html',
            {'validlink': True, 'form': form},
        )

        confirmar = html.index('id="id_new_password2"')
        medidor = html.index('class="password-security"')
        self.assertLess(confirmar, medidor)
        self.assertIn('role="progressbar"', html)
        self.assertIn('data-strength-percentage', html)
        self.assertEqual(html.count('data-password-rule='), 5)
        self.assertIn('data-rule-summary', html)
        self.assertNotIn('password-strength-status', html)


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
