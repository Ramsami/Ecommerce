from django.shortcuts import render


def home_view(request):
    return render(request, 'pages/home.html')


def features_view(request):
    return render(request, 'pages/features.html')


def about_view(request):
    return render(request, 'pages/about.html')


def contact_view(request):
    return render(request, 'pages/contact.html')

# Create your views here.
