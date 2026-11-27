from django.shortcuts import render

def IndexView(request):
    return render(request, 'usuarios/index.html') #FALTA CREAR EL HTML
