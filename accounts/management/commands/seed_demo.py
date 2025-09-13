from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from products.models import Category, Product


class Command(BaseCommand):
    help = 'Seed demo data: admin user and sample products.'

    def handle(self, *args, **options):
        User = get_user_model()
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@example.com', 'adminpass')
            self.stdout.write(self.style.SUCCESS('Created admin user (admin/adminpass)'))
        else:
            self.stdout.write('Admin user already exists')

        cat, _ = Category.objects.get_or_create(name='Gadgets', defaults={'slug': 'gadgets'})
        products = [
            ('Wireless Earbuds', 'wireless-earbuds', 'Comfortable earbuds with long battery life', 4999, 50),
            ('Smartwatch Pro', 'smartwatch-pro', 'Track fitness and notifications', 12999, 30),
            ('Portable Charger', 'portable-charger', '10,000mAh fast charging power bank', 2999, 100),
        ]
        for title, slug, desc, cents, inv in products:
            Product.objects.get_or_create(
                slug=slug,
                defaults={
                    'category': cat,
                    'title': title,
                    'description': desc,
                    'price_cents': cents,
                    'inventory': inv,
                    'is_active': True,
                }
            )
        self.stdout.write(self.style.SUCCESS('Seeded demo products'))


