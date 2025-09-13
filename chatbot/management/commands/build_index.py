import os
import requests
from django.core.management.base import BaseCommand, CommandError
from django.utils.text import slugify
from products.models import Product, Category
from chatbot.models import ChatDocument


def embed_texts(texts, token: str, model: str = 'sentence-transformers/all-MiniLM-L6-v2'):
    resp = requests.post(
        f'https://api-inference.huggingface.co/pipeline/feature-extraction/{model}',
        headers={'Authorization': f'Bearer {token}', 'Accept': 'application/json'},
        json={'inputs': texts, 'options': {'wait_for_model': True}},
        timeout=40,
    )
    resp.raise_for_status()
    data = resp.json()
    # Ensure shape is [N][D]
    if data and isinstance(data[0][0], list):
        return [row[0] for row in data]
    return data


class Command(BaseCommand):
    help = 'Build chatbot retrieval index from products and categories (Hugging Face embeddings).'

    def handle(self, *args, **options):
        token = os.getenv('HUGGINGFACE_API_TOKEN')
        if not token:
            raise CommandError('HUGGINGFACE_API_TOKEN not set in environment/.env')

        docs = []
        for p in Product.objects.filter(is_active=True).select_related('category'):
            text = (
                f"Title: {p.title}\nCategory: {p.category.name}\nPrice: ${p.price:.2f}\nDescription: {p.description}"
            )
            docs.append(('PRODUCT', str(p.id), p.title, slugify(p.title), text))
        for c in Category.objects.all():
            text = f"Category: {c.name}. Explore items in this category on /products/?category={c.slug}."
            docs.append(('CATEGORY', str(c.id), c.name, c.slug, text))

        if not docs:
            self.stdout.write('No documents to index.')
            return

        texts = [d[4] for d in docs]
        embs = embed_texts(texts, token)

        ChatDocument.objects.all().delete()
        for (source_type, source_id, title, s, text), emb in zip(docs, embs):
            ChatDocument.objects.create(
                source_type=source_type,
                source_id=source_id,
                title=title,
                slug=s,
                text=text,
                embedding=emb,
            )

        self.stdout.write(self.style.SUCCESS(f'Indexed documents: {len(docs)}'))


