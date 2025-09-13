from django.contrib import admin
from .models import ChatDocument


@admin.register(ChatDocument)
class ChatDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "source_type", "updated_at")
    search_fields = ("title", "text")

# Register your models here.
