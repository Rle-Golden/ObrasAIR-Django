from types import SimpleNamespace

from django.core.paginator import Paginator
from django.core.exceptions import ValidationError
from django.forms import Select
from django.template.loader import get_template
from django.test import RequestFactory, SimpleTestCase
from django.urls import resolve, reverse
from django.utils import timezone

from .forms import OfertaEmpleoForm
from .models import OfertaEmpleo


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
