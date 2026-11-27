from django.contrib import admin
from .models import Empresa, RepresentanteEmpresa, OfertaEmpleo

admin.site.register(Empresa)
admin.site.register(RepresentanteEmpresa)
admin.site.register(OfertaEmpleo)