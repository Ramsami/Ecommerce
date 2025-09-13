from django.urls import path
from . import views

app_name = 'pages'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('features/', views.features_view, name='features'),
    path('about/', views.about_view, name='about'),
    path('contact/', views.contact_view, name='contact'),
]


