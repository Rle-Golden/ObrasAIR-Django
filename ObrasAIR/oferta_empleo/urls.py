from django.urls import path

from .views import AdminOfertaEliminarView, AdminOfertasView

urlpatterns = [
    path('panel/ofertas/', AdminOfertasView.as_view(), name='admin_ofertas'),
    path('panel/ofertas/<int:pk>/eliminar/', AdminOfertaEliminarView.as_view(), name='admin_oferta_eliminar'),
]