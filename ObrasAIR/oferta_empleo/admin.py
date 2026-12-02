from django.contrib import admin
from .models import Empresa, RepresentanteEmpresa, OfertaEmpleo, SolicitudVinculo

admin.site.register(Empresa)
admin.site.register(RepresentanteEmpresa)
admin.site.register(OfertaEmpleo)
admin.site.register(SolicitudVinculo)