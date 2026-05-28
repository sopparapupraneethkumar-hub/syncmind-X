import secrets

from django.contrib.auth.models import User
from django.db import models


class Document(models.Model):
    owner = models.ForeignKey(User, related_name="documents", null=True, blank=True, on_delete=models.SET_NULL)
    title = models.CharField(max_length=160)
    content = models.TextField(blank=True)
    version = models.PositiveIntegerField(default=0)
    session_code = models.CharField(max_length=16, unique=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.session_code:
            self.session_code = secrets.token_hex(4).upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} v{self.version}"


class DocumentMember(models.Model):
    document = models.ForeignKey(Document, related_name="members", on_delete=models.CASCADE)
    user = models.ForeignKey(User, related_name="shared_documents", on_delete=models.CASCADE)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("document", "user")


class DocumentVersion(models.Model):
    document = models.ForeignKey(Document, related_name="versions", on_delete=models.CASCADE)
    version = models.PositiveIntegerField()
    content = models.TextField()
    author = models.CharField(max_length=80)
    reason = models.CharField(max_length=240)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-version"]
        unique_together = ("document", "version")


class ConflictEvent(models.Model):
    document = models.ForeignKey(Document, related_name="conflicts", on_delete=models.CASCADE)
    base_version = models.PositiveIntegerField()
    resolved_version = models.PositiveIntegerField()
    author = models.CharField(max_length=80)
    location = models.CharField(max_length=160)
    incoming_text = models.TextField(blank=True)
    server_text = models.TextField(blank=True)
    explanation = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class AuthToken(models.Model):
    user = models.ForeignKey(User, related_name="auth_tokens", on_delete=models.CASCADE)
    key = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @classmethod
    def issue(cls, user):
        return cls.objects.create(user=user, key=secrets.token_urlsafe(32))
