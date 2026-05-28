import secrets

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def fill_session_codes(apps, schema_editor):
    Document = apps.get_model("collab", "Document")
    for document in Document.objects.filter(session_code=""):
        document.session_code = secrets.token_hex(4).upper()
        document.save(update_fields=["session_code"])


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("collab", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="document",
            name="owner",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="documents",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="document",
            name="session_code",
            field=models.CharField(blank=True, default="", max_length=16),
            preserve_default=False,
        ),
        migrations.RunPython(fill_session_codes, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="document",
            name="session_code",
            field=models.CharField(blank=True, max_length=16, unique=True),
        ),
        migrations.CreateModel(
            name="AuthToken",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("key", models.CharField(max_length=64, unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "user",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="auth_tokens", to=settings.AUTH_USER_MODEL),
                ),
            ],
        ),
        migrations.CreateModel(
            name="DocumentMember",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("joined_at", models.DateTimeField(auto_now_add=True)),
                (
                    "document",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="members", to="collab.document"),
                ),
                (
                    "user",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="shared_documents", to=settings.AUTH_USER_MODEL),
                ),
            ],
            options={"unique_together": {("document", "user")}},
        ),
    ]
