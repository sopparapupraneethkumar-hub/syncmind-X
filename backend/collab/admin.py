from django.contrib import admin

from .models import AuthToken, ConflictEvent, Document, DocumentMember, DocumentVersion

admin.site.register(Document)
admin.site.register(DocumentMember)
admin.site.register(DocumentVersion)
admin.site.register(ConflictEvent)
admin.site.register(AuthToken)
