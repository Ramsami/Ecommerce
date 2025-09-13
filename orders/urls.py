from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('checkout/', views.checkout_view, name='checkout'),
    path('success/', views.success_view, name='success'),
    path('cancel/', views.cancel_view, name='cancel'),
    path('dummy/', views.dummy_checkout_view, name='dummy_checkout'),
    path('dummy/<int:order_id>/pay/', views.dummy_pay_view, name='dummy_pay'),
]


