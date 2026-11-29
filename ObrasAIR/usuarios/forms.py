from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.validators import RegexValidator
from django.db import transaction

from oferta_empleo.models import Empresa, RepresentanteEmpresa
from .models import Rol, Usuario

import re

from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.validators import RegexValidator
from django.db import transaction

LETRAS = RegexValidator(r'^[A-Za-zÁÉÍÓÚáéíóúÑñÜü\s]+$', 'Solo se permiten letras y espacios.')
NUMEROS = RegexValidator(r'^\d{5,12}$', 'Solo números, entre 5 y 12 dígitos')
CELULAR = RegexValidator(r'^3\d{9}$', 'Debe tener 10 dígitos y comenzar por 3')
NUM = {'inputmode': 'numeric'}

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
    numero_documento = forms.CharField(label='Número de documento', validators=[NUMEROS],
                                       widget=forms.TextInput(attrs=NUM))
    primer_nombre = forms.CharField(label='Primer nombre', max_length=20, validators=[LETRAS])
    segundo_nombre = forms.CharField(label='Segundo nombre', max_length=20, required=False, validators=[LETRAS])
    primer_apellido = forms.CharField(label='Primer apellido', max_length=20, validators=[LETRAS])
    segundo_apellido = forms.CharField(label='Segundo apellido', max_length=20, required=False, validators=[LETRAS])
    email = forms.EmailField(label='Correo electrónico', max_length=120,
                             widget=forms.EmailInput(attrs={'placeholder': 'nombre@gmail.com'}))
    telefono = forms.CharField(label='Teléfono', validators=[CELULAR],
                               widget=forms.TextInput(attrs={**NUM, 'maxlength': 10}))
    direccion = forms.CharField(label='Dirección', min_length=5, max_length=120)
    password = forms.CharField(label='Contraseña', widget=forms.PasswordInput)
    confirmar_password = forms.CharField(label='Confirmar contraseña', widget=forms.PasswordInput)

    # Datos de la empresa (obligatorios solo si el rol es empresa)
    nombre_comercial = forms.CharField(label='Nombre comercial', max_length=50, required=False)
    nit = forms.CharField(label='NIT', required=False, validators=[NUMEROS], widget=forms.TextInput(attrs=NUM))
    razon_social = forms.CharField(label='Razón social', max_length=150, required=False)
    departamento = forms.ChoiceField(label='Departamento', required=False,
                                     choices=[('', 'Selecciona...')] + [(d, d) for d in DEPARTAMENTOS])
    ciudad = forms.CharField(label='Ciudad', max_length=60, required=False)
    email_empresa = forms.EmailField(label='Correo de la empresa', max_length=120, required=False)
    telefono_empresa = forms.CharField(label='Teléfono de la empresa', required=False, validators=[CELULAR],
                                       widget=forms.TextInput(attrs={**NUM, 'maxlength': 10}))
    direccion_empresa = forms.CharField(label='Dirección de la empresa', min_length=5, max_length=120, required=False)
    cargo = forms.CharField(label='Tu cargo en la empresa', min_length=2, max_length=50, required=False,
                            widget=forms.TextInput(attrs={'placeholder': 'Ej. Gerente de Talento Humano'}))

    NOMBRES_PERSONALES = ['tipo_documento', 'numero_documento', 'primer_nombre', 'segundo_nombre',
                          'primer_apellido', 'segundo_apellido', 'email', 'telefono', 'direccion',
                          'password', 'confirmar_password']
    NOMBRES_EMPRESA = ['nombre_comercial', 'nit', 'razon_social', 'departamento', 'ciudad',
                       'email_empresa', 'telefono_empresa', 'direccion_empresa', 'cargo']
    completos = {'direccion', 'razon_social', 'direccion_empresa', 'cargo'}

    def campos_personales(self):
        return [self[n] for n in self.NOMBRES_PERSONALES]

    def campos_empresa(self):
        return [self[n] for n in self.NOMBRES_EMPRESA]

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
                    validate_password(d['password'])
                except forms.ValidationError as e:
                    self.add_error('password', e)

        if d.get('rol') == 'Representante de empresa':
            for nombre in self.NOMBRES_EMPRESA:
                if nombre not in self.errors and not d.get(nombre):
                    self.add_error(nombre, 'Este campo es obligatorio.')
            if d.get('nit') and Empresa.objects.filter(nit=d['nit']).exists():
                self.add_error('nit', 'Esta empresa ya está registrada.')
        return d

    @transaction.atomic
    def save(self):
        d = self.cleaned_data
        rol, _ = Rol.objects.get_or_create(tipo_rol=d['rol'])
        usuario = Usuario.objects.create_user(
            email=d['email'], password=d['password'], rol=rol,
            tipo_documento=d['tipo_documento'], numero_documento=int(d['numero_documento']),
            primer_nombre=d['primer_nombre'], segundo_nombre=d['segundo_nombre'] or None,
            primer_apellido=d['primer_apellido'], segundo_apellido=d['segundo_apellido'] or None,
            telefono=int(d['telefono']), direccion=d['direccion'],
        )
        if d['rol'] == 'Representante de empresa':
            empresa = Empresa.objects.create(
                nit=int(d['nit']), nombre_comercial=d['nombre_comercial'], razon_social=d['razon_social'],
                departamento=d['departamento'], ciudad=d['ciudad'], telefono=int(d['telefono_empresa']),
                email=d['email_empresa'], direccion=d['direccion_empresa'],
            )
            RepresentanteEmpresa.objects.create(usuario=usuario, empresa=empresa, cargo=d['cargo'])
        return usuario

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