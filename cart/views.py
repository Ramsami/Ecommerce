from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from products.models import Product
from .models import Cart, CartItem


@login_required
def cart_view(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    return render(request, 'cart/view.html', {'cart': cart})


@login_required
def add_to_cart(request, slug: str):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    cart, _ = Cart.objects.get_or_create(user=request.user)
    item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    if not created:
        item.quantity += 1
        item.save()
    messages.success(request, f'Added {product.title} to cart.')
    next_url = request.GET.get('next')
    return redirect(next_url or 'cart:view')


@login_required
def remove_from_cart(request, slug: str):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    cart, _ = Cart.objects.get_or_create(user=request.user)
    CartItem.objects.filter(cart=cart, product=product).delete()
    messages.info(request, f'Removed {product.title} from cart.')
    return redirect('cart:view')

# Create your views here.
