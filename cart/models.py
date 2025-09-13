from django.db import models
from django.contrib.auth import get_user_model
from products.models import Product

User = get_user_model()


class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='carts')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Cart #{self.id} for {self.user}"

    @property
    def total_cents(self) -> int:
        return sum(item.subtotal_cents for item in self.items.all())

    @property
    def total(self) -> float:
        return self.total_cents / 100.0


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        unique_together = ('cart', 'product')

    def __str__(self) -> str:
        return f"{self.product.title} x {self.quantity}"

    @property
    def subtotal_cents(self) -> int:
        return self.product.price_cents * self.quantity

    @property
    def subtotal(self) -> float:
        return self.subtotal_cents / 100.0

# Create your models here.
