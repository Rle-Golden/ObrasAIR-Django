from django.urls import path
from usuarios.views import IndexView

urlpatterns = [
    path('', IndexView, name='inicio'),
]