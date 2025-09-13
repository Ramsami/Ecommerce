from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.utils.text import slugify
import re
import json
import os
import requests
from products.models import Product, Category
from .models import ChatDocument


@require_POST
@csrf_exempt
def ask_view(request):
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception:
        payload = {}
    question = (payload.get('question') or '').strip()

    if not question:
        return JsonResponse({'answer': 'Please ask a question about our products.'})

    q_lower = question.lower()

    # 1) Greetings intent
    if any(g in q_lower for g in ['hi', 'hello', 'hey']):
        extra = ' I\'m good, thanks for asking!' if 'how are you' in q_lower else ''
        return JsonResponse({'answer': f"Hi!{extra} I can help you explore products, counts by category, and prices. Try: 'how many shirts', or 'watches under $100'."})

    # 2) Count intent (e.g., "how many products", "how many shirts")
    if 'how many' in q_lower or 'count' in q_lower:
        total = Product.objects.filter(is_active=True).count()
        categories = list(Category.objects.all())
        matched_cats = [c for c in categories if c.name.lower() in q_lower]
        # simple synonyms
        syn_map = {
            'shirt': 'shirts', 'shirts': 'shirts',
            'watch': 'watches', 'watches': 'watches',
            'shoe': 'shoes', 'shoes': 'shoes',
        }
        for syn, canon in syn_map.items():
            if syn in q_lower:
                for c in categories:
                    if c.name.lower().startswith(canon):
                        if c not in matched_cats:
                            matched_cats.append(c)
        if matched_cats:
            parts = []
            for c in matched_cats:
                cnt = Product.objects.filter(is_active=True, category=c).count()
                parts.append(f"{c.name}: {cnt}")
            answer = f"Total products: {total}. " + ", ".join(parts)
            return JsonResponse({'answer': answer})
        else:
            # give a breakdown of top categories
            parts = []
            for c in categories[:6]:
                cnt = Product.objects.filter(is_active=True, category=c).count()
                parts.append(f"{c.name}: {cnt}")
            answer = f"Total products: {total}. By category: " + ", ".join(parts)
            return JsonResponse({'answer': answer})

    # 3) Price filter intent (e.g., "shirts under $100")
    m = re.search(r'(under|below|less than)\s*\$?(\d+)', q_lower)
    if m:
        ceiling = int(m.group(2))
        categories = list(Category.objects.all())
        matched_cat = None
        for c in categories:
            if c.name.lower() in q_lower:
                matched_cat = c
                break
        syn_map = {
            'shirt': 'shirts', 'shirts': 'shirts',
            'watch': 'watches', 'watches': 'watches',
            'shoe': 'shoes', 'shoes': 'shoes',
        }
        if not matched_cat:
            for syn, canon in syn_map.items():
                if syn in q_lower:
                    for c in categories:
                        if c.name.lower().startswith(canon):
                            matched_cat = c
                            break
                if matched_cat:
                    break
        qs = Product.objects.filter(is_active=True, price_cents__lte=ceiling * 100)
        if matched_cat:
            qs = qs.filter(category=matched_cat)
        qs = qs.order_by('price_cents')[:8]
        if not qs.exists():
            return JsonResponse({'answer': 'No matching products found for that price filter.'})
        lines = [f"- {p.title} (${p.price:.2f})" for p in qs]
        link = '/products/' + (f"?category={matched_cat.slug}&sort=price_asc" if matched_cat else '?sort=price_asc')
        return JsonResponse({'answer': f"Here are some options under ${ceiling}:\n" + "\n".join(lines) + f"\nMore: {link}"})

    # Retrieval using embeddings if available, fallback to keyword relevance
    tokens = [t for t in slugify(question).split('-') if t]
    context = ''
    hf_token = os.getenv('HUGGINGFACE_API_TOKEN')
    embed_model = os.getenv('HF_EMBED_MODEL', 'sentence-transformers/all-MiniLM-L6-v2')

    def cosine_similarity(a, b):
        try:
            import math
            dot = sum(x*y for x, y in zip(a, b))
            na = math.sqrt(sum(x*x for x in a))
            nb = math.sqrt(sum(y*y for y in b))
            return dot / (na * nb + 1e-8)
        except Exception:
            return 0.0

    top_docs = []
    fallback_products = []
    fallback_docs = []
    if hf_token:
        # Embed the question and compare to stored embeddings
        try:
            resp = requests.post(
                f'https://api-inference.huggingface.co/pipeline/feature-extraction/{embed_model}',
                headers={'Authorization': f'Bearer {hf_token}', 'Accept': 'application/json'},
                json={'inputs': question, 'options': {'wait_for_model': True}},
                timeout=25,
            )
            if resp.ok:
                qemb = resp.json()
                if qemb and isinstance(qemb[0], list):
                    qemb = qemb[0]
                scored = []
                for d in ChatDocument.objects.exclude(embedding=None)[:1000]:
                    try:
                        score = cosine_similarity(qemb, d.embedding)
                        scored.append((score, d))
                    except Exception:
                        continue
                scored.sort(key=lambda x: x[0], reverse=True)
                top_docs = [d for _, d in scored[:6]]
                fallback_docs = top_docs[:]
        except Exception:
            top_docs = []

    if not top_docs:
        # Keyword fallback from products
        products_qs = Product.objects.filter(is_active=True).select_related('category')
        def relevance_score(p):
            hay = (
                set(slugify(p.title).split('-'))
                | set(slugify(p.description).split('-'))
                | set(slugify(p.category.name).split('-'))
            )
            return sum(1 for t in tokens if t in hay)
        fallback_products = sorted(products_qs, key=relevance_score, reverse=True)[:6]
        for p in fallback_products:
            context += f"- Title: {p.title}\n  Category: {p.category.name}\n  Price: ${p.price:.2f}\n  Description: {p.description[:400]}\n\n"
    else:
        for d in top_docs:
            context += f"- {d.title}: {d.text[:500]}\n\n"

    cats = Category.objects.all()
    context = (
        "Site Info: You can browse products at /products/, filter by category, search, and sort by price. "
        "To buy, login/register, add to cart, then checkout. Payments use Stripe in production; a dummy checkout is available in dev. "
        f"Available categories include: {', '.join(c.name for c in cats[:12])}.\n\n"
    ) + context

    # If Hugging Face API token is provided, try an LLM answer
    hf_token = os.getenv('HUGGINGFACE_API_TOKEN')
    hf_model = os.getenv('HUGGINGFACE_MODEL', 'google/flan-t5-base')

    if hf_token:
        prompt = (
            "You are a helpful ecommerce assistant. Answer based ONLY on the provided context.\n"
            "If the answer is not in the context, say you don't know and point the user to /products/.\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {question}\n"
            "Answer:"
        )
        try:
            resp = requests.post(
                f"https://api-inference.huggingface.co/models/{hf_model}",
                headers={
                    'Authorization': f'Bearer {hf_token}',
                    'Accept': 'application/json',
                },
                json={
                    'inputs': prompt,
                    'parameters': {
                        'max_new_tokens': 160,
                        'temperature': 0.2,
                        'return_full_text': False,
                    },
                    'options': { 'wait_for_model': True },
                },
                timeout=25,
            )
            if resp.ok:
                data = resp.json()
                # HF responses can be either list of dicts or dict with generated_text
                if isinstance(data, list) and data:
                    text = data[0].get('generated_text') or data[0].get('summary_text')
                else:
                    text = data.get('generated_text') or ''
                if text and isinstance(text, str):
                    return JsonResponse({'answer': text.strip()})
        except Exception:
            pass

    # Fallback deterministic answer from best match
    if fallback_products:
        p = fallback_products[0]
        answer = f"{p.title} — ${p.price:.2f}. {p.description[:220]}"
    elif fallback_docs:
        d = fallback_docs[0]
        answer = d.text[:240]
    else:
        answer = "I couldn't find that in our catalog. Please browse /products/ and use filters."

    return JsonResponse({'answer': answer})

# Create your views here.
