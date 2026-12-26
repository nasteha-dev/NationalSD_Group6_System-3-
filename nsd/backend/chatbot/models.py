from django.conf import settings
from django.db import models


class ChatSession(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chat_sessions")
    title = models.CharField(max_length=120, default="New conversation")
    context = models.JSONField(default=dict, blank=True, help_text="Remembered filters, e.g. last region asked about")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "nsd_chat_sessions"
        ordering = ["-updated_at"]


class ChatMessage(models.Model):
    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=10, choices=[("user", "User"), ("assistant", "Assistant")])
    content = models.TextField()
    data = models.JSONField(default=dict, blank=True, help_text="Figures / tables returned with the answer")
    tools_used = models.JSONField(default=list, blank=True)
    engine = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "nsd_chat_messages"
        ordering = ["created_at", "id"]
