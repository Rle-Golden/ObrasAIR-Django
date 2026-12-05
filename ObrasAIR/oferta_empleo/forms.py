"""Formulario para publicar y editar ofertas de empleo (panel de empresa)."""
from datetime import datetime, time

from django import forms
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from .models import OfertaEmpleo


CARGOS_CONSTRUCCION = (
    ('', 'Selecciona un cargo'),
    ('Apoyo y labores básicas', (
        ('Ayudante de obra', 'Ayudante de obra'),
        ('Auxiliar de construcción', 'Auxiliar de construcción'),
        ('Obrero de construcción', 'Obrero de construcción'),
        ('Auxiliar de cargue y descargue', 'Auxiliar de cargue y descargue'),
        ('Auxiliar de almacén de obra', 'Auxiliar de almacén de obra'),
        ('Auxiliar de logística de obra', 'Auxiliar de logística de obra'),
        ('Señalero de obra', 'Señalero de obra'),
        ('Personal de aseo de obra', 'Personal de aseo de obra'),
        ('Vigilante de obra', 'Vigilante de obra'),
    )),
    ('Oficiales y maestros de obra', (
        ('Oficial de construcción', 'Oficial de construcción'),
        ('Maestro de obra', 'Maestro de obra'),
        ('Maestro general de obra', 'Maestro general de obra'),
        ('Albañil o mampostero', 'Albañil o mampostero'),
        ('Oficial de mampostería', 'Oficial de mampostería'),
        ('Carpintero de obra', 'Carpintero de obra'),
        ('Encofrador o formaletero', 'Encofrador o formaletero'),
        ('Armador de acero o fierrero', 'Armador de acero o fierrero'),
        ('Concretista o fundidor', 'Concretista o fundidor'),
        ('Soldador de estructuras', 'Soldador de estructuras'),
        ('Instalador de drywall', 'Instalador de drywall'),
        ('Estucador', 'Estucador'),
        ('Pintor de obra', 'Pintor de obra'),
        ('Enchape y cerámica', 'Enchape y cerámica'),
        ('Instalador de pisos', 'Instalador de pisos'),
        ('Impermeabilizador', 'Impermeabilizador'),
        ('Techador', 'Techador'),
        ('Electricista de obra', 'Electricista de obra'),
        ('Plomero o instalador hidrosanitario', 'Plomero o instalador hidrosanitario'),
        ('Instalador de gas', 'Instalador de gas'),
        ('Instalador de redes contra incendios', 'Instalador de redes contra incendios'),
        ('Instalador de ventanería y aluminio', 'Instalador de ventanería y aluminio'),
        ('Oficial de acabados', 'Oficial de acabados'),
    )),
    ('Operadores de maquinaria y equipos', (
        ('Operador de retroexcavadora', 'Operador de retroexcavadora'),
        ('Operador de excavadora', 'Operador de excavadora'),
        ('Operador de minicargador', 'Operador de minicargador'),
        ('Operador de bulldozer', 'Operador de bulldozer'),
        ('Operador de motoniveladora', 'Operador de motoniveladora'),
        ('Operador de vibrocompactador', 'Operador de vibrocompactador'),
        ('Operador de grúa torre', 'Operador de grúa torre'),
        ('Operador de grúa móvil', 'Operador de grúa móvil'),
        ('Operador de montacargas', 'Operador de montacargas'),
        ('Operador de bomba de concreto', 'Operador de bomba de concreto'),
        ('Operador de mixer', 'Operador de mixer'),
        ('Operador de planta de concreto', 'Operador de planta de concreto'),
        ('Conductor de volqueta', 'Conductor de volqueta'),
        ('Rigger o aparejador', 'Rigger o aparejador'),
        ('Operador de equipo de perforación', 'Operador de equipo de perforación'),
        ('Operador de equipo de pilotaje', 'Operador de equipo de pilotaje'),
    )),
    ('Técnicos, inspección y coordinación', (
        ('Auxiliar de topografía', 'Auxiliar de topografía'),
        ('Cadenero de topografía', 'Cadenero de topografía'),
        ('Topógrafo', 'Topógrafo'),
        ('Dibujante técnico de construcción', 'Dibujante técnico de construcción'),
        ('Modelador BIM', 'Modelador BIM'),
        ('Coordinador BIM', 'Coordinador BIM'),
        ('Técnico en construcción', 'Técnico en construcción'),
        ('Técnico electricista', 'Técnico electricista'),
        ('Técnico hidrosanitario', 'Técnico hidrosanitario'),
        ('Técnico de climatización HVAC', 'Técnico de climatización HVAC'),
        ('Técnico de redes de gas', 'Técnico de redes de gas'),
        ('Laboratorista de suelos', 'Laboratorista de suelos'),
        ('Laboratorista de concretos', 'Laboratorista de concretos'),
        ('Inspector de obra', 'Inspector de obra'),
        ('Inspector de calidad', 'Inspector de calidad'),
        ('Inspector de seguridad y salud en el trabajo', 'Inspector de seguridad y salud en el trabajo'),
        ('Inspector ambiental', 'Inspector ambiental'),
        ('Auxiliar de costos y presupuestos', 'Auxiliar de costos y presupuestos'),
        ('Programador de obra', 'Programador de obra'),
        ('Almacenista de obra', 'Almacenista de obra'),
        ('Supervisor de obra', 'Supervisor de obra'),
        ('Coordinador de seguridad y salud en el trabajo', 'Coordinador de seguridad y salud en el trabajo'),
    )),
    ('Profesionales y especialistas', (
        ('Residente de obra', 'Residente de obra'),
        ('Residente de obra civil', 'Residente de obra civil'),
        ('Residente de estructuras', 'Residente de estructuras'),
        ('Residente de acabados', 'Residente de acabados'),
        ('Residente eléctrico', 'Residente eléctrico'),
        ('Residente hidrosanitario', 'Residente hidrosanitario'),
        ('Residente mecánico o HVAC', 'Residente mecánico o HVAC'),
        ('Residente de vías y transporte', 'Residente de vías y transporte'),
        ('Ingeniero civil', 'Ingeniero civil'),
        ('Ingeniero estructural o calculista', 'Ingeniero estructural o calculista'),
        ('Ingeniero geotécnico', 'Ingeniero geotécnico'),
        ('Ingeniero hidráulico', 'Ingeniero hidráulico'),
        ('Ingeniero eléctrico', 'Ingeniero eléctrico'),
        ('Ingeniero mecánico', 'Ingeniero mecánico'),
        ('Ingeniero de vías y transporte', 'Ingeniero de vías y transporte'),
        ('Arquitecto', 'Arquitecto'),
        ('Arquitecto residente', 'Arquitecto residente'),
        ('Profesional de seguridad y salud en el trabajo', 'Profesional de seguridad y salud en el trabajo'),
        ('Profesional ambiental', 'Profesional ambiental'),
        ('Profesional de calidad', 'Profesional de calidad'),
        ('Especialista en costos y presupuestos', 'Especialista en costos y presupuestos'),
        ('Especialista en programación y control de obra', 'Especialista en programación y control de obra'),
        ('Interventor de obra', 'Interventor de obra'),
        ('Director de interventoría', 'Director de interventoría'),
        ('Director de obra', 'Director de obra'),
        ('Coordinador de obra', 'Coordinador de obra'),
        ('Gerente de proyecto de construcción', 'Gerente de proyecto de construcción'),
    )),
)


class OfertaEmpleoForm(forms.ModelForm):
    """Publicar y editar ofertas. La empresa y `activa` los pone la vista, no el cliente."""

    completos = ('nombre', 'descripcion', 'requisitos', 'direccion')

    nombre = forms.ChoiceField(
        label='Nombre de la oferta',
        choices=CARGOS_CONSTRUCCION,
    )

    # El navegador envía solo la fecha; se convierte a fin de día si el modelo guarda fecha y hora.
    fecha_cierre = forms.DateField(
        label='Fecha de cierre',
        widget=forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
    )

    class Meta:
        model = OfertaEmpleo
        fields = ['nombre', 'descripcion', 'requisitos', 'jornada', 'tiempo_horas',
                  'tipo_contrato', 'salario', 'direccion', 'fecha_cierre']
        labels = {
            'nombre': 'Nombre de la oferta',
            'descripcion': 'Descripción',
            'requisitos': 'Requisitos',
            'jornada': 'Jornada',
            'tiempo_horas': 'Número de horas',
            'tipo_contrato': 'Tipo de contrato',
            'salario': 'Salario mensual (COP)',
            'direccion': 'Dirección del puesto',
        }
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 4, 'maxlength': 400}),
            'requisitos': forms.Textarea(attrs={'rows': 3, 'maxlength': 200}),
            'tiempo_horas': forms.NumberInput(attrs={'min': 1}),
            'salario': forms.NumberInput(attrs={'min': 500000, 'step': 1}),
            'direccion': forms.TextInput(attrs={'maxlength': 125}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['tiempo_horas'].required = False
        self.fields['descripcion'].help_text = 'Máximo 400 caracteres.'
        self.fields['requisitos'].help_text = 'Máximo 200 caracteres.'
        if self.instance.pk:
            cargos_disponibles = {
                cargo
                for _, grupo in CARGOS_CONSTRUCCION
                if isinstance(grupo, (list, tuple))
                for cargo, _ in grupo
            }
            if self.instance.nombre not in cargos_disponibles:
                self.fields['nombre'].choices = [
                    CARGOS_CONSTRUCCION[0],
                    ('Cargo existente', ((self.instance.nombre, self.instance.nombre),)),
                    *CARGOS_CONSTRUCCION[1:],
                ]
        if self.instance.pk and self._fecha_y_hora():
            self.initial['fecha_cierre'] = timezone.localtime(self.instance.fecha_cierre).date()

    @staticmethod
    def _fecha_y_hora():
        return isinstance(OfertaEmpleo._meta.get_field('fecha_cierre'), models.DateTimeField)

    @property
    def jornada_actual(self):
        """Valor de la jornada (enviado o guardado): la plantilla oculta las horas si no es 'horas'."""
        return self['jornada'].value()

    def clean_salario(self):
        salario = self.cleaned_data['salario']
        if salario is None or salario < 500000:
            raise ValidationError('El salario mínimo es de $500.000 COP.')
        return salario

    def clean_fecha_cierre(self):
        fecha = self.cleaned_data['fecha_cierre']
        # Al editar, una fecha ya pasada solo se rechaza si el usuario la cambió.
        if (not self.instance.pk or 'fecha_cierre' in self.changed_data) and fecha < timezone.localdate():
            raise ValidationError('La fecha de cierre no puede ser anterior a hoy.')
        if self._fecha_y_hora():
            return timezone.make_aware(datetime.combine(fecha, time(23, 59, 59)))
        return fecha

    def clean(self):
        datos = super().clean()
        if datos.get('jornada') == 'horas':
            if not datos.get('tiempo_horas'):
                self.add_error('tiempo_horas', 'Indica cuántas horas.')
        else:
            datos['tiempo_horas'] = None  # solo tiene sentido con jornada por horas
        return datos