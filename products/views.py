from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Product, Category
from .utils import auto_import_if_needed, backfill_missing_images


def product_list(request):
    # Auto-import any new images under media/import/* once they change
    try:
        created = auto_import_if_needed()
        if created:
            backfill_missing_images()
    except Exception:
        pass
    qs = Product.objects.filter(is_active=True)
    q = request.GET.get('q')
    cat = request.GET.get('category')
    sort = request.GET.get('sort')

    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
    if cat:
        qs = qs.filter(category__slug=cat)
    if sort == 'price_asc':
        qs = qs.order_by('price_cents')
    elif sort == 'price_desc':
        qs = qs.order_by('-price_cents')
    else:
        qs = qs.order_by('title')

    paginator = Paginator(qs, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    categories = Category.objects.all()
    return render(request, 'products/list.html', {'products': page_obj, 'page_obj': page_obj, 'categories': categories, 'current_category': cat, 'q': q, 'sort': sort})


def product_detail(request, slug: str):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    return render(request, 'products/detail.html', {'product': product})

# Create your views here.
