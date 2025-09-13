from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.contrib import messages
from django.views.decorators.http import require_POST
import stripe
from cart.models import Cart, CartItem
from .models import Order, OrderItem


@login_required
def checkout_view(request):
    cart = Cart.objects.filter(user=request.user).first()
    if not cart or cart.items.count() == 0:
        messages.info(request, 'Your cart is empty.')
        return redirect('cart:view')

    if not settings.STRIPE_SECRET_KEY or not settings.STRIPE_PUBLIC_KEY:
        messages.info(request, 'Using dummy checkout (Stripe keys missing).')
        return redirect('orders:dummy_checkout')
    stripe.api_key = settings.STRIPE_SECRET_KEY

    line_items = []
    for item in cart.items.select_related('product'):
        line_items.append({
            'price_data': {
                'currency': 'usd',
                'product_data': {
                    'name': item.product.title,
                },
                'unit_amount': item.product.price_cents,
            },
            'quantity': item.quantity,
        })

    try:
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=line_items,
            mode='payment',
            success_url=request.build_absolute_uri('/orders/success/'),
            cancel_url=request.build_absolute_uri('/orders/cancel/'),
        )

        order = Order.objects.create(
            user=request.user,
            status=Order.Status.PENDING,
            total_cents=cart.total_cents,
            payment_intent_id=getattr(session, 'payment_intent', '')
        )
        for item in cart.items.select_related('product'):
            OrderItem.objects.create(order=order, product=item.product, quantity=item.quantity, price_cents=item.product.price_cents)

        return redirect(session.url)
    except Exception:
        messages.info(request, 'Stripe unavailable. Using dummy checkout.')
        return redirect('orders:dummy_checkout')


@login_required
def success_view(request):
    # Clear cart
    cart = Cart.objects.filter(user=request.user).first()
    if cart:
        cart.items.all().delete()
    messages.success(request, 'Payment successful. Thank you for your purchase!')
    return render(request, 'orders/success.html')


@login_required
def cancel_view(request):
    messages.warning(request, 'Payment canceled.')
    return render(request, 'orders/cancel.html')


@login_required
def dummy_checkout_view(request):
    cart = Cart.objects.filter(user=request.user).first()
    if not cart or cart.items.count() == 0:
        messages.info(request, 'Your cart is empty.')
        return redirect('cart:view')

    order = Order.objects.create(
        user=request.user,
        status=Order.Status.PENDING,
        total_cents=cart.total_cents,
    )
    for item in cart.items.select_related('product'):
        OrderItem.objects.create(order=order, product=item.product, quantity=item.quantity, price_cents=item.product.price_cents)

    return render(request, 'orders/dummy_checkout.html', {'order': order, 'total': order.total_cents / 100.0})


@login_required
@require_POST
def dummy_pay_view(request, order_id: int):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    order.status = Order.Status.PAID
    order.save()
    cart = Cart.objects.filter(user=request.user).first()
    if cart:
        cart.items.all().delete()
    messages.success(request, 'Payment successful (dummy).')
    return redirect('orders:success')

# Create your views here.
