import os
from pathlib import Path
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.utils.text import slugify
from products.models import Category, Product
from django.conf import settings


class Command(BaseCommand):
    help = 'Import images from media/import/<category> folders and create products.'

    def add_arguments(self, parser):
        parser.add_argument('--base', type=str, default=str(Path(settings.MEDIA_ROOT) / 'import'), help='Base import directory')
        parser.add_argument('--price', type=int, default=4999, help='Default price (cents) if none specified')

    def handle(self, *args, **options):
        base_dir = Path(options['base'])
        if not base_dir.exists():
            raise CommandError(f"Base import directory not found: {base_dir}")

        created = 0
        for category_dir in base_dir.iterdir():
            if not category_dir.is_dir():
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
                    price_cents=options['price'],
                    inventory=100,
                    is_active=True,
                )
                with open(img_path, 'rb') as f:
                    product.image.save(img_path.name, File(f), save=True)
                product.save()
                created += 1

        self.stdout.write(self.style.SUCCESS(f"Imported products: {created}"))


