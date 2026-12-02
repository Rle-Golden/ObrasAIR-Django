from django.urls import path

from .views import AspirantePostulacionesView, PostulacionReactivarView, PostulacionRetirarView

urlpatterns = [
    path('aspirante/postulaciones/', AspirantePostulacionesView.as_view(), name='aspirante_postulaciones'),
    path('aspirante/postulaciones/<int:pk>/retirar/', PostulacionRetirarView.as_view(), name='aspirante_postulacion_retirar'),
    path('aspirante/postulaciones/<int:pk>/volver/', PostulacionReactivarView.as_view(), name='aspirante_postulacion_reactivar'),
]