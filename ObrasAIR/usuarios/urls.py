from django.contrib.auth import views as auth_views
from django.contrib.auth.views import LogoutView
from django.urls import path, reverse_lazy

from .views import (
    AdminIndexView,
    AspiranteEliminarCuentaView,
    AspiranteIndexView,
    AspiranteOfertasView,
    AspirantePerfilView,
    AspiranteVincularEmpresaView,
    ComprobarNitView,
    EliminarCuentaView,
    EmpresaDetalleView,
    EmpresaEliminarView,
    EmpresaGestionView,
    EmpresaIndexView,
    EmpresaPerfilView,
    EmpresaEliminarCuentaView,
    EmpresasAdminView,
    HojaVidaEliminarView,
    HojaVidaSubirView,
    HojaVidaVerView,
    IndexView,
    InicioSesionView,
    PerfilAdminView,
    PostularView,
    RegistroView,
    SolicitudResponderView,
    UsuarioEstadoView,
    UsuarioRolView,
    UsuariosAdminView,
    UsuariosPdfView,
)
from .forms import CambiarContrasenaForm, RecuperarContrasenaForm

urlpatterns = [
    path('', IndexView, name='inicio'),
    path('iniciar-sesion/', InicioSesionView.as_view(), name='login'),
    path('cerrar-sesion/', LogoutView.as_view(), name='logout'),
    path(
        'recuperar-contrasena/',
        auth_views.PasswordResetView.as_view(
            form_class=RecuperarContrasenaForm,
            template_name='usuarios/password_reset_form.html',
            email_template_name='usuarios/password_reset_email.txt',
            subject_template_name='usuarios/password_reset_subject.txt',
            success_url=reverse_lazy('password_reset_done'),
        ),
        name='password_reset',
    ),
    path(
        'recuperar-contrasena/enviado/',
        auth_views.PasswordResetDoneView.as_view(
            template_name='usuarios/password_reset_done.html',
        ),
        name='password_reset_done',
    ),
    path(
        'recuperar-contrasena/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            form_class=CambiarContrasenaForm,
            template_name='usuarios/password_reset_confirm.html',
            success_url=reverse_lazy('password_reset_complete'),
        ),
        name='password_reset_confirm',
    ),
    path(
        'recuperar-contrasena/completado/',
        auth_views.PasswordResetCompleteView.as_view(
            template_name='usuarios/password_reset_complete.html',
        ),
        name='password_reset_complete',
    ),
    path('registro/', RegistroView.as_view(), name='registro'),
    path('registro/comprobar-nit/', ComprobarNitView.as_view(), name='comprobar_nit'),
    path('ofertas/<int:pk>/postular/', PostularView.as_view(), name='postular'),

    path('panel/', AdminIndexView.as_view(), name='admin_index'),
    path('panel/perfil/', PerfilAdminView.as_view(), name='admin_perfil'),
    path('panel/perfil/eliminar/', EliminarCuentaView.as_view(), name='admin_eliminar_cuenta'),

    path('panel/empresas/', EmpresasAdminView.as_view(), name='admin_empresas'),
    path('panel/empresas/<int:pk>/', EmpresaDetalleView.as_view(), name='admin_empresa_detalle'),
    path('panel/empresas/<int:pk>/eliminar/', EmpresaEliminarView.as_view(), name='admin_empresa_eliminar'),

    path('panel/usuarios/', UsuariosAdminView.as_view(), name='admin_usuarios'),
    path('panel/usuarios/pdf/', UsuariosPdfView.as_view(), name='admin_usuarios_pdf'),
    path('panel/usuarios/<int:pk>/estado/', UsuarioEstadoView.as_view(), name='admin_usuario_estado'),
    path('panel/usuarios/<int:pk>/rol/', UsuarioRolView.as_view(), name='admin_usuario_rol'),

    path('aspirante/', AspiranteIndexView.as_view(), name='aspirante_index'),
    path('aspirante/ofertas/', AspiranteOfertasView.as_view(), name='aspirante_ofertas'),
    path('aspirante/vincular-empresa/', AspiranteVincularEmpresaView.as_view(), name='aspirante_vincular_empresa'),
    path('aspirante/perfil/', AspirantePerfilView.as_view(), name='aspirante_perfil'),
    path('aspirante/perfil/eliminar/', AspiranteEliminarCuentaView.as_view(), name='aspirante_eliminar_cuenta'),
    path('aspirante/hoja-de-vida/', HojaVidaVerView.as_view(), name='aspirante_hoja_vida_ver'),
    path('aspirante/hoja-de-vida/subir/', HojaVidaSubirView.as_view(), name='aspirante_hoja_vida_subir'),
    path('aspirante/hoja-de-vida/eliminar/', HojaVidaEliminarView.as_view(), name='aspirante_hoja_vida_eliminar'),

    path('empresa/', EmpresaIndexView.as_view(), name='empresa_index'),
    path('empresa/gestion/', EmpresaGestionView.as_view(), name='empresa_gestion'),
    path('empresa/perfil/', EmpresaPerfilView.as_view(), name='empresa_perfil'),
    path('empresa/perfil/eliminar/', EmpresaEliminarCuentaView.as_view(), name='empresa_eliminar_cuenta'),
    path('empresa/solicitudes/<int:pk>/responder/', SolicitudResponderView.as_view(),
         name='empresa_solicitud_responder'),
]