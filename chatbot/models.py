from django.db import models


class ChatDocument(models.Model):
    class SourceType(models.TextChoices):
        PRODUCT = 'PRODUCT', 'Product'
        CATEGORY = 'CATEGORY', 'Category'
        PAGE = 'PAGE', 'Page'

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, db_index=True)
    text = models.TextField()
    embedding = models.JSONField(null=True, blank=True)
    source_type = models.CharField(max_length=20, choices=SourceType.choices)
    source_id = models.CharField(max_length=100, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.title

# Create your models here.
