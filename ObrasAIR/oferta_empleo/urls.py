from django.urls import path

from .views import (
    AdminOfertaEliminarView,
    AdminOfertasView,
    EmpresaOfertaCrearView,
    EmpresaOfertaEditarView,
    EmpresaOfertaEliminarView,
    EmpresaOfertaEstadoView,
    EmpresaOfertasView,
)

urlpatterns = [
    path('panel/ofertas/', AdminOfertasView.as_view(), name='admin_ofertas'),
    path('panel/ofertas/<int:pk>/eliminar/', AdminOfertaEliminarView.as_view(), name='admin_oferta_eliminar'),
    path('empresa/ofertas/', EmpresaOfertasView.as_view(), name='empresa_ofertas'),
    path('empresa/ofertas/crear/', EmpresaOfertaCrearView.as_view(), name='empresa_oferta_crear'),
    path('empresa/ofertas/<int:pk>/editar/', EmpresaOfertaEditarView.as_view(), name='empresa_oferta_editar'),
    path('empresa/ofertas/<int:pk>/estado/', EmpresaOfertaEstadoView.as_view(), name='empresa_oferta_estado'),
    path('empresa/ofertas/<int:pk>/eliminar/', EmpresaOfertaEliminarView.as_view(),
         name='empresa_oferta_eliminar'),
]