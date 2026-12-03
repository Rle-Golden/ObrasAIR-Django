import base64
import json
from email.message import EmailMessage as MIMEEmailMessage
from email.policy import SMTP
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail.backends.base import BaseEmailBackend


class GmailAPIError(Exception):
    pass


class GmailAPIEmailBackend(BaseEmailBackend):
    token_url = 'https://oauth2.googleapis.com/token'
    send_url = 'https://gmail.googleapis.com/gmail/v1/users/me/messages/send'

    def send_messages(self, email_messages):
        email_messages = list(email_messages)
        if not email_messages:
            return 0

        try:
            access_token = self._obtener_token()
        except GmailAPIError:
            if self.fail_silently:
                return 0
            raise

        enviados = 0
        for email_message in email_messages:
            try:
                mensaje = self._crear_mensaje(email_message)
                raw = base64.urlsafe_b64encode(
                    mensaje.as_bytes()
                ).decode('ascii').rstrip('=')
                datos = json.dumps({'raw': raw}).encode('utf-8')
                solicitud = Request(
                    self.send_url,
                    data=datos,
                    headers={
                        'Authorization': f'Bearer {access_token}',
                        'Content-Type': 'application/json',
                    },
                    method='POST',
                )
                self._solicitar_json(solicitud)
                enviados += 1
            except GmailAPIError:
                if not self.fail_silently:
                    raise

        return enviados

    @staticmethod
    def _crear_mensaje(email_message):
        if email_message.attachments:
            raise GmailAPIError(
                'Este backend de Gmail no admite archivos adjuntos.'
            )
        if not email_message.to:
            raise GmailAPIError('El correo no tiene destinatarios.')

        mensaje = MIMEEmailMessage(policy=SMTP)
        mensaje['From'] = email_message.from_email or settings.DEFAULT_FROM_EMAIL
        mensaje['To'] = ', '.join(email_message.to)
        if email_message.cc:
            mensaje['Cc'] = ', '.join(email_message.cc)
        if email_message.bcc:
            mensaje['Bcc'] = ', '.join(email_message.bcc)
        if email_message.reply_to:
            mensaje['Reply-To'] = ', '.join(email_message.reply_to)
        if email_message.subject:
            mensaje['Subject'] = email_message.subject
        for nombre, valor in email_message.extra_headers.items():
            mensaje[nombre] = valor

        mensaje.set_content(email_message.body or '', charset='utf-8')
        for contenido, tipo_mime in getattr(email_message, 'alternatives', ()):
            tipo_principal, subtipo = tipo_mime.split('/', 1)
            if tipo_principal != 'text':
                raise GmailAPIError(
                    'Gmail solo admite alternativas de correo de texto.'
                )
            mensaje.add_alternative(
                contenido,
                subtype=subtipo,
                charset='utf-8',
            )
        return mensaje

    @staticmethod
    def _obtener_credenciales():
        nombres = (
            'GMAIL_API_CLIENT_ID',
            'GMAIL_API_CLIENT_SECRET',
            'GMAIL_API_REFRESH_TOKEN',
        )
        credenciales = {
            nombre: getattr(settings, nombre, '')
            for nombre in nombres
        }
        faltantes = [
            nombre for nombre, valor in credenciales.items() if not valor
        ]
        if faltantes:
            raise ImproperlyConfigured(
                'Configura estas variables de entorno para Gmail API: '
                + ', '.join(faltantes)
            )
        return credenciales

    @classmethod
    def _obtener_token(cls):
        credenciales = cls._obtener_credenciales()
        datos = urlencode(
            {
                'client_id': credenciales['GMAIL_API_CLIENT_ID'],
                'client_secret': credenciales['GMAIL_API_CLIENT_SECRET'],
                'refresh_token': credenciales['GMAIL_API_REFRESH_TOKEN'],
                'grant_type': 'refresh_token',
            }
        ).encode('ascii')
        solicitud = Request(
            cls.token_url,
            data=datos,
            headers={'Content-Type': 'application/x-www-form-urlencoded'},
            method='POST',
        )
        respuesta = cls._solicitar_json(solicitud)
        access_token = respuesta.get('access_token')
        if not access_token:
            raise GmailAPIError(
                'Google no devolvió un token de acceso válido.'
            )
        return access_token

    @staticmethod
    def _solicitar_json(solicitud):
        try:
            with urlopen(
                solicitud,
                timeout=settings.GMAIL_API_TIMEOUT,
            ) as respuesta:
                contenido = respuesta.read()
        except HTTPError as error:
            raise GmailAPIError(
                f'Google respondió HTTP {error.code} al procesar el correo.'
            ) from error
        except URLError as error:
            raise GmailAPIError(
                f'No se pudo conectar con Google ({error.reason}).'
            ) from error

        try:
            resultado = json.loads(contenido.decode('utf-8'))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise GmailAPIError(
                'Google devolvió una respuesta inválida.'
            ) from error
        if not isinstance(resultado, dict):
            raise GmailAPIError('Google devolvió una respuesta inválida.')
        return resultado
