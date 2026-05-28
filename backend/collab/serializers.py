from .models import ConflictEvent, Document, DocumentVersion


def document_payload(document: Document) -> dict:
    return {
        "id": document.id,
        "title": document.title,
        "content": document.content,
        "version": document.version,
        "session_code": document.session_code,
        "owner": document.owner.username if document.owner else "System",
        "updated_at": document.updated_at.isoformat(),
    }


def version_payload(version: DocumentVersion) -> dict:
    return {
        "version": version.version,
        "content": version.content,
        "author": version.author,
        "reason": version.reason,
        "created_at": version.created_at.isoformat(),
    }


def conflict_payload(conflict: ConflictEvent) -> dict:
    return {
        "id": conflict.id,
        "author": conflict.author,
        "location": conflict.location,
        "base_version": conflict.base_version,
        "resolved_version": conflict.resolved_version,
        "incoming_text": conflict.incoming_text,
        "server_text": conflict.server_text,
        "explanation": conflict.explanation,
        "created_at": conflict.created_at.isoformat(),
    }
