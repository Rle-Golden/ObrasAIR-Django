from django.urls import path

from .views import (
    AspirantePostulacionesView,
    EmpresaHojaVidaView,
    EmpresaOfertaPostuladosPdfView,
    EmpresaOfertasPdfView,
    EmpresaPostulacionEstadoView,
    EmpresaPostulacionesPdfView,
    EmpresaPostulacionesView,
    PostulacionReactivarView,
    PostulacionRetirarView,
)

urlpatterns = [
    path('aspirante/postulaciones/', AspirantePostulacionesView.as_view(), name='aspirante_postulaciones'),
    path('aspirante/postulaciones/<int:pk>/retirar/', PostulacionRetirarView.as_view(), name='aspirante_postulacion_retirar'),
    path('aspirante/postulaciones/<int:pk>/volver/', PostulacionReactivarView.as_view(), name='aspirante_postulacion_reactivar'),
    path('empresa/postulaciones/', EmpresaPostulacionesView.as_view(), name='empresa_postulaciones'),
    path('empresa/postulaciones/reporte.pdf', EmpresaPostulacionesPdfView.as_view(),
         name='empresa_postulaciones_pdf'),
    path('empresa/postulaciones/ofertas.pdf', EmpresaOfertasPdfView.as_view(),
         name='empresa_ofertas_pdf'),
    path('empresa/postulaciones/oferta/<int:pk>/reporte.pdf',
         EmpresaOfertaPostuladosPdfView.as_view(), name='empresa_oferta_postulados_pdf'),
    path('empresa/postulaciones/<int:pk>/hoja-de-vida/', EmpresaHojaVidaView.as_view(),
         name='empresa_hoja_vida'),
    path('empresa/postulaciones/<int:pk>/estado/', EmpresaPostulacionEstadoView.as_view(),
         name='empresa_postulacion_estado'),
]