import re

from django import forms
from django.contrib.auth.forms import PasswordResetForm, SetPasswordForm
from django.contrib.auth.password_validation import validate_password
from django.core.validators import RegexValidator
from django.db import transaction

from oferta_empleo.models import Empresa, RepresentanteEmpresa, SolicitudVinculo
from .models import Rol, Usuario

LETRAS = RegexValidator(
    r'^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?: +[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)*$',
    'Usa solo letras y espacios, sin números ni símbolos.',
)
NUMEROS = RegexValidator(r'^[0-9]{5,12}$', 'Ingresa entre 5 y 12 dígitos, sin letras ni símbolos.')
CELULAR = RegexValidator(r'^3[0-9]{9}$', 'Ingresa 10 dígitos y comienza por 3.')
TELEFONO_EMPRESA = RegexValidator(
    r'^[0-9]{7,10}$',
    'Ingresa entre 7 y 10 dígitos, sin letras ni símbolos.',
)
NOMBRE_EMPRESA = RegexValidator(
    r"^[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ][A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ &.,'()/-]*$",
    'Usa letras, números y puntuación común de nombres empresariales.',
)
DIRECCION = RegexValidator(
    r'^(?=.*[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ])[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ #.,/-]+$',
    'Usa letras, números y caracteres comunes de una dirección (#, punto, coma, / o -).',
)

PATRON_LETRAS = '[A-Za-zÁÉÍÓÚÜÑáéíóúüñ ]+'
PATRON_NOMBRE_EMPRESA = "[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ &.,'()/-]+"
PATRON_DIRECCION = '[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ #.,/-]+'
NUM = {'inputmode': 'numeric', 'data-solo-digitos': 'true'}

DEPARTAMENTOS = [
    'Amazonas', 'Antioquia', 'Arauca', 'Atlántico', 'Bogotá D.C.', 'Bolívar', 'Boyacá', 'Caldas',
    'Caquetá', 'Casanare', 'Cauca', 'Cesar', 'Chocó', 'Córdoba', 'Cundinamarca', 'Guainía',
    'Guaviare', 'Huila', 'La Guajira', 'Magdalena', 'Meta', 'Nariño', 'Norte de Santander',
    'Putumayo', 'Quindío', 'Risaralda', 'San Andrés y Providencia', 'Santander', 'Sucre',
    'Tolima', 'Valle del Cauca', 'Vaupés', 'Vichada',
]


class RegistroForm(forms.Form):
    # Solo se puede registrar un aspirante o un representante de empresa
    rol = forms.ChoiceField(
        choices=[('Aspirante', 'Aspirante'), ('Representante de empresa', 'Empresa')],
        widget=forms.HiddenInput, initial='Aspirante')

    # Datos personales
    tipo_documento = forms.ChoiceField(label='Tipo de documento', choices=Usuario.TipoDocumento.choices)
    numero_documento = forms.CharField(
        label='Número de documento', min_length=5, max_length=12, validators=[NUMEROS],
        widget=forms.TextInput(attrs={**NUM, 'pattern': '[0-9]{5,12}'}),
    )
    primer_nombre = forms.CharField(
        label='Primer nombre', max_length=20, validators=[LETRAS],
        widget=forms.TextInput(attrs={'pattern': PATRON_LETRAS, 'data-solo-letras': 'true'}),
    )
    segundo_nombre = forms.CharField(
        label='Segundo nombre', max_length=20, required=False, validators=[LETRAS],
        widget=forms.TextInput(attrs={'pattern': PATRON_LETRAS, 'data-solo-letras': 'true'}),
    )
    primer_apellido = forms.CharField(
        label='Primer apellido', max_length=20, validators=[LETRAS],
        widget=forms.TextInput(attrs={'pattern': PATRON_LETRAS, 'data-solo-letras': 'true'}),
    )
    segundo_apellido = forms.CharField(
        label='Segundo apellido', max_length=20, required=False, validators=[LETRAS],
        widget=forms.TextInput(attrs={'pattern': PATRON_LETRAS, 'data-solo-letras': 'true'}),
    )
    email = forms.EmailField(label='Correo electrónico', max_length=120,
                             widget=forms.EmailInput(attrs={
                                 'placeholder': 'nombre@gmail.com',
                                 'autocomplete': 'email',
                             }))
    telefono = forms.CharField(
        label='Teléfono', min_length=10, max_length=10, validators=[CELULAR],
        widget=forms.TextInput(attrs={**NUM, 'pattern': '3[0-9]{9}'}),
    )
    direccion = forms.CharField(
        label='Dirección', min_length=5, max_length=120, validators=[DIRECCION],
        widget=forms.TextInput(attrs={
            'pattern': PATRON_DIRECCION,
            'data-direccion': 'true',
        }),
    )
    password = forms.CharField(
        label='Contraseña',
        help_text=(
            'Mínimo 12 caracteres, con mayúscula, minúscula, número y símbolo. '
            'Evita claves comunes o datos personales.'
        ),
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'new-password',
            'minlength': '12',
        }),
    )
    confirmar_password = forms.CharField(
        label='Confirmar contraseña',
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'new-password',
            'minlength': '12',
        }),
    )

    # Datos de la empresa (obligatorios solo si el rol es empresa)
    nombre_comercial = forms.CharField(
        label='Nombre comercial', min_length=2, max_length=50, required=False,
        validators=[NOMBRE_EMPRESA],
        widget=forms.TextInput(attrs={
            'pattern': PATRON_NOMBRE_EMPRESA,
            'data-nombre-empresa': 'true',
        }),
    )
    nit = forms.CharField(
        label='NIT de la empresa', min_length=5, max_length=12, required=False,
        validators=[NUMEROS],
        widget=forms.TextInput(attrs={**NUM, 'pattern': '[0-9]{5,12}'}),
    )
    razon_social = forms.CharField(
        label='Razón social', min_length=2, max_length=150, required=False,
        validators=[NOMBRE_EMPRESA],
        widget=forms.TextInput(attrs={
            'pattern': PATRON_NOMBRE_EMPRESA,
            'data-nombre-empresa': 'true',
        }),
    )
    departamento = forms.ChoiceField(label='Departamento', required=False,
                                     choices=[('', 'Selecciona...')] + [(d, d) for d in DEPARTAMENTOS])
    ciudad = forms.CharField(
        label='Ciudad', min_length=2, max_length=60, required=False, validators=[LETRAS],
        widget=forms.TextInput(attrs={'pattern': PATRON_LETRAS, 'data-solo-letras': 'true'}),
    )
    email_empresa = forms.EmailField(
        label='Correo de la empresa', max_length=120, required=False,
        widget=forms.EmailInput(attrs={'autocomplete': 'email'}),
    )
    telefono_empresa = forms.CharField(
        label='Teléfono de la empresa', min_length=7, max_length=10, required=False,
        validators=[TELEFONO_EMPRESA],
        widget=forms.TextInput(attrs={**NUM, 'pattern': '[0-9]{7,10}'}),
    )
    direccion_empresa = forms.CharField(
        label='Dirección de la empresa', min_length=5, max_length=120, required=False,
        validators=[DIRECCION],
        widget=forms.TextInput(attrs={
            'pattern': PATRON_DIRECCION,
            'data-direccion': 'true',
        }),
    )
    cargo = forms.CharField(
        label='Tu cargo en la empresa', min_length=2, max_length=50, required=False,
        validators=[LETRAS],
        widget=forms.TextInput(attrs={
            'placeholder': 'Ej. Gerente de Talento Humano',
            'pattern': PATRON_LETRAS,
            'data-solo-letras': 'true',
        }),
    )

    NOMBRES_PERSONALES = ['tipo_documento', 'numero_documento', 'primer_nombre', 'segundo_nombre',
                          'primer_apellido', 'segundo_apellido', 'email', 'telefono', 'direccion',
                          'password', 'confirmar_password']
    NOMBRES_EMPRESA_NUEVA = ['nombre_comercial', 'razon_social', 'departamento', 'ciudad',
                             'email_empresa', 'telefono_empresa', 'direccion_empresa']
    completos = {'direccion', 'razon_social', 'direccion_empresa'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.mostrar_empresa_nueva = False
        self.empresa_encontrada = None
        self.solicitud_pendiente = None

    def campos_personales(self):
        return [self[n] for n in self.NOMBRES_PERSONALES]

    def campos_empresa_nueva(self):
        return [self[n] for n in self.NOMBRES_EMPRESA_NUEVA]

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if Usuario.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Ya existe una cuenta con este correo.')
        return email

    def clean_numero_documento(self):
        numero = self.cleaned_data['numero_documento']
        if Usuario.objects.filter(numero_documento=numero).exists():
            raise forms.ValidationError('Este documento ya está registrado.')
        return numero

    def clean(self):
        d = super().clean()
        if d.get('password'):
            if d['password'] != d.get('confirmar_password'):
                self.add_error('confirmar_password', 'Las contraseñas no coinciden.')
            else:
                try:
                    usuario = Usuario(
                        email=d.get('email', ''),
                        primer_nombre=d.get('primer_nombre', ''),
                        segundo_nombre=d.get('segundo_nombre') or '',
                        primer_apellido=d.get('primer_apellido', ''),
                        segundo_apellido=d.get('segundo_apellido') or '',
                    )
                    validate_password(d['password'], user=usuario)
                except forms.ValidationError as e:
                    self.add_error('password', e)

        if d.get('rol') == 'Representante de empresa':
            self._validar_empresa(d)
        return d

    def _validar_empresa(self, d):
        """Valida el NIT: si existe se pide vinculación; si no, se registra la empresa."""
        if 'nit' in self.errors:
            return  # El validador del campo ya explicó el problema.
        nit = d.get('nit')
        if not nit:
            self.add_error('nit', 'Ingresa el NIT de la empresa.')
            return
        if not d.get('cargo'):
            self.add_error('cargo', 'Indica tu cargo en la empresa.')

        empresa = Empresa.objects.filter(nit=int(nit)).first()
        if empresa:
            self.empresa_encontrada = empresa
            if not empresa.activa:
                self.add_error('nit', 'Esta empresa está inactiva. Contacta a un administrador.')
            return

        self.mostrar_empresa_nueva = True
        for nombre in self.NOMBRES_EMPRESA_NUEVA:
            if nombre not in self.errors and not d.get(nombre):
                self.add_error(nombre, 'Este campo es obligatorio para registrar la empresa.')

    @transaction.atomic
    def save(self):
        d = self.cleaned_data
        self.solicitud_pendiente = None

        empresa_existente = None
        if d['rol'] == 'Representante de empresa':
            empresa_existente = Empresa.objects.filter(nit=int(d['nit'])).first()

        # Quien pide vincularse a una empresa existente queda como Aspirante
        # hasta que el representante principal apruebe la solicitud.
        tipo_rol = 'Aspirante' if empresa_existente else d['rol']
        rol, _ = Rol.objects.get_or_create(tipo_rol=tipo_rol)

        usuario = Usuario.objects.create_user(
            email=d['email'], password=d['password'], rol=rol,
            tipo_documento=d['tipo_documento'], numero_documento=int(d['numero_documento']),
            primer_nombre=d['primer_nombre'], segundo_nombre=d['segundo_nombre'] or None,
            primer_apellido=d['primer_apellido'], segundo_apellido=d['segundo_apellido'] or None,
            telefono=int(d['telefono']), direccion=d['direccion'],
        )
        if d['rol'] == 'Representante de empresa':
            if empresa_existente:
                self.solicitud_pendiente = SolicitudVinculo.objects.create(
                    usuario=usuario, empresa=empresa_existente, cargo=d['cargo'])
            else:
                empresa, creada = Empresa.objects.get_or_create(
                    nit=int(d['nit']),
                    defaults={
                        'nombre_comercial': d['nombre_comercial'],
                        'razon_social': d['razon_social'],
                        'departamento': d['departamento'],
                        'ciudad': d['ciudad'],
                        'telefono': int(d['telefono_empresa']),
                        'email': d['email_empresa'],
                        'direccion': d['direccion_empresa'],
                    },
                )
                if creada:
                    RepresentanteEmpresa.objects.create(
                        usuario=usuario, empresa=empresa, cargo=d['cargo'], activo=True)
                else:
                    # Otro registro creó la empresa mientras tanto: se envía solicitud.
                    rol_aspirante, _ = Rol.objects.get_or_create(tipo_rol='Aspirante')
                    usuario.rol = rol_aspirante
                    usuario.save(update_fields=['rol'])
                    self.solicitud_pendiente = SolicitudVinculo.objects.create(
                        usuario=usuario, empresa=empresa, cargo=d['cargo'])
        return usuario


class EmpresaForm(forms.ModelForm):
    """Datos de la empresa que puede editar su representante (el NIT no se toca)."""

    departamento = forms.ChoiceField(
        label='Departamento',
        choices=[('', 'Selecciona...')] + [(d, d) for d in DEPARTAMENTOS],
    )
    completos = {'razon_social', 'direccion'}

    class Meta:
        model = Empresa
        fields = ['nombre_comercial', 'razon_social', 'departamento', 'ciudad',
                  'telefono', 'email', 'direccion']
        labels = {
            'nombre_comercial': 'Nombre comercial',
            'razon_social': 'Razón social',
            'departamento': 'Departamento',
            'ciudad': 'Ciudad',
            'telefono': 'Teléfono',
            'email': 'Correo electrónico',
            'direccion': 'Dirección',
        }
        widgets = {
            'telefono': forms.TextInput(attrs={'inputmode': 'numeric', 'maxlength': 10}),
        }

    def clean_telefono(self):
        telefono = self.cleaned_data['telefono']
        if not re.fullmatch(r'3\d{9}', str(telefono)):
            raise forms.ValidationError('Debe tener 10 dígitos y comenzar por 3.')
        return telefono

class PerfilForm(forms.ModelForm):
    class Meta:
        model = Usuario
        fields = ['primer_nombre', 'segundo_nombre', 'primer_apellido', 'segundo_apellido',
                  'email', 'telefono', 'direccion']
        labels = {'primer_nombre': 'Primer nombre', 'segundo_nombre': 'Segundo nombre',
                  'primer_apellido': 'Primer apellido', 'segundo_apellido': 'Segundo apellido',
                  'email': 'Correo electrónico', 'telefono': 'Teléfono', 'direccion': 'Dirección'}
        widgets = {'telefono': forms.TextInput(attrs={'inputmode': 'numeric', 'maxlength': 10})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nombre in ('primer_nombre', 'segundo_nombre', 'primer_apellido', 'segundo_apellido'):
            self.fields[nombre].validators.append(LETRAS)
        for nombre in ('segundo_nombre', 'segundo_apellido'):
            self.fields[nombre].widget.attrs['placeholder'] = '—'

    def clean_telefono(self):
        telefono = self.cleaned_data['telefono']
        if not re.fullmatch(r'3\d{9}', str(telefono)):
            raise forms.ValidationError('Debe tener 10 dígitos y comenzar por 3.')
        return telefono

class SolicitudVinculoForm(forms.Form):
    """Un aspirante ya registrado pide vincularse a una empresa existente."""

    nit = forms.CharField(label='NIT de la empresa', validators=[NUMEROS],
                          widget=forms.TextInput(attrs={**NUM, 'maxlength': 12}))
    cargo = forms.CharField(label='Tu cargo en la empresa', min_length=2, max_length=50,
                            widget=forms.TextInput(attrs={'placeholder': 'Ej. Gerente de Talento Humano'}))

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.usuario = usuario
        self.empresa = None

    def clean_nit(self):
        nit = self.cleaned_data['nit']
        self.empresa = Empresa.objects.filter(nit=int(nit)).first()
        if not self.empresa:
            raise forms.ValidationError('No existe una empresa con este NIT.')
        if not self.empresa.activa:
            raise forms.ValidationError('Esta empresa está inactiva. Contacta a un administrador.')
        return nit

    def clean(self):
        d = super().clean()
        if not self.empresa or not self.usuario:
            return d
        if SolicitudVinculo.objects.filter(
                usuario=self.usuario, empresa=self.empresa,
                estado=SolicitudVinculo.Estado.PENDIENTE).exists():
            self.add_error('nit', 'Ya tienes una solicitud pendiente para esta empresa.')
        elif RepresentanteEmpresa.objects.filter(
                usuario=self.usuario, empresa=self.empresa, activo=True).exists():
            self.add_error('nit', 'Ya eres representante de esta empresa.')
        return d

    def save(self):
        return SolicitudVinculo.objects.create(
            usuario=self.usuario, empresa=self.empresa, cargo=self.cleaned_data['cargo'])


class HojaVidaForm(forms.Form):
    archivo = forms.FileField(label='Hoja de vida')

    def clean_archivo(self):
        archivo = self.cleaned_data['archivo']
        if not archivo.name.lower().endswith('.pdf'):
            raise forms.ValidationError('El archivo debe ser un PDF.')
        if archivo.size > 5 * 1024 * 1024:
            raise forms.ValidationError('El archivo supera los 5 MB.')
        if archivo.read(5) != b'%PDF-':
            raise forms.ValidationError('El archivo no parece un PDF válido.')
        archivo.seek(0)
        return archivo


class RecuperarContrasenaForm(PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].label = 'Correo electrónico'
        self.fields['email'].widget.attrs.update({
            'placeholder': 'nombre@gmail.com',
            'autocomplete': 'email',
            'autofocus': 'autofocus',
        })


class CambiarContrasenaForm(SetPasswordForm):
    error_messages = {
        'password_mismatch': 'Las contraseñas no coinciden.',
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['new_password1'].label = 'Nueva contraseña'
        self.fields['new_password2'].label = 'Confirmar nueva contraseña'