from pathlib import Path
from django.conf import settings
from django.utils.text import slugify
from django.core.files import File
from .models import Category, Product
import os
import time


SENTINEL_NAME = '.last_import_sync'


def _latest_mtime_in_tree(base_dir: Path) -> float:
    latest = 0.0
    if not base_dir.exists():
        return latest
    for root, _, files in os.walk(base_dir):
        for fname in files:
            if fname.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp')):
                try:
                    m = os.path.getmtime(os.path.join(root, fname))
                    if m > latest:
                        latest = m
                except OSError:
                    continue
    return latest


def auto_import_if_needed(base_subdir: str = 'import', default_price_cents: int = 4999) -> int:
    base_dir = Path(settings.MEDIA_ROOT) / base_subdir
    if not base_dir.exists():
        return 0

    sentinel = base_dir / SENTINEL_NAME
    latest_mtime = _latest_mtime_in_tree(base_dir)
    sentinel_time = sentinel.stat().st_mtime if sentinel.exists() else 0.0

    if latest_mtime <= sentinel_time:
        return 0

    created = 0
    for category_dir in base_dir.iterdir():
        if not category_dir.is_dir() or category_dir.name.startswith('.'):
            continue
        category_name = category_dir.name
        category_slug = slugify(category_name)
        category, _ = Category.objects.get_or_create(name=category_name, defaults={'slug': category_slug})

        for img_path in category_dir.iterdir():
            if not img_path.is_file():
                continue
            if img_path.suffix.lower() not in {'.jpg', '.jpeg', '.png', '.gif', '.webp'}:
                continue
            title = img_path.stem.replace('-', ' ').replace('_', ' ').title()
            slug = slugify(f"{category_slug}-{img_path.stem}")
            if Product.objects.filter(slug=slug).exists():
                continue
            product = Product(
                category=category,
                title=title,
                slug=slug,
                description=f"Imported {category_name} product: {title}",
                price_cents=default_price_cents,
                inventory=100,
                is_active=True,
            )
            with open(img_path, 'rb') as f:
                product.image.save(img_path.name, File(f), save=True)
            product.save()
            created += 1

    # touch sentinel to latest mtime
    try:
        with open(sentinel, 'w') as f:
            f.write(str(time.time()))
        os.utime(sentinel, (latest_mtime, latest_mtime))
    except OSError:
        pass

    return created


def _iter_images_under(base_dir: Path):
    for root, _, files in os.walk(base_dir):
        for fname in files:
            if fname.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp')):
                yield Path(root) / fname


def backfill_missing_images(base_subdir: str = 'import') -> int:
    """Assign an image from import directories to products without images."""
    base_dir = Path(settings.MEDIA_ROOT) / base_subdir
    if not base_dir.exists():
        return 0

    assigned = 0
    products = Product.objects.filter(image__isnull=True) | Product.objects.filter(image='')
    for product in products:
        # Try matching category folder first
        candidates = []
        if product.category:
            cat_dir = base_dir / product.category.slug
            if cat_dir.exists():
                candidates.extend(list(cat_dir.iterdir()))
        # Fallback to any image in tree
        if not candidates:
            candidates = list(_iter_images_under(base_dir))
        # Pick first valid image
        for img_path in candidates:
            try:
                if img_path.suffix.lower() not in {'.jpg', '.jpeg', '.png', '.gif', '.webp'}:
                    continue
                with open(img_path, 'rb') as f:
                    product.image.save(img_path.name, File(f), save=True)
                assigned += 1
                break
            except OSError:
                continue

    return assigned


