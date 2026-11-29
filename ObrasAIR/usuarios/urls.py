from django.urls import path
from django.contrib.auth.views import LogoutView
from usuarios.views import (
    IndexView, InicioSesionView, RegistroView,
    AdminIndexView, PerfilAdminView, EliminarCuentaView,
    PostularView
)

urlpatterns = [
    path('', IndexView, name='inicio'),
    path('iniciar-sesion/', InicioSesionView.as_view(), name='login'),
    path('cerrar-sesion/', LogoutView.as_view(), name='logout'),
    path('registro/', RegistroView.as_view(), name='registro'),
    path('panel/', AdminIndexView.as_view(), name='admin_index'),
    path('panel/perfil/', PerfilAdminView.as_view(), name='admin_perfil'),
    path('panel/perfil/eliminar/', EliminarCuentaView.as_view(), name='admin_eliminar_cuenta'),
    path('ofertas/<int:pk>/postular/', PostularView.as_view(), name='postular'),
]