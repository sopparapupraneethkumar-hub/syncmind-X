import json

from asgiref.sync import sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.db import models, transaction
from urllib.parse import parse_qs

from .conflicts import EditPatch, apply_patch, detect_conflict, explain_conflict
from .models import AuthToken, ConflictEvent, Document, DocumentVersion
from .serializers import conflict_payload, document_payload, version_payload


class EditorConsumer(AsyncWebsocketConsumer):
    room_presence = {}

    async def connect(self):
        self.document_id = self.scope["url_route"]["kwargs"]["document_id"]
        self.user = await self.get_user_from_token()
        if not self.user:
            await self.close(code=4401)
            return
        has_access = await self.can_access_document()
        if not has_access:
            await self.close(code=4403)
            return
        self.group_name = f"document_{self.document_id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        users = self.add_presence()
        document = await self.get_document_payload()
        await self.send_json({"type": "snapshot", "document": document, "users": users})
        await self.channel_layer.group_send(
            self.group_name,
            {
                "type": "presence_update",
                "payload": {
                    "type": "presence",
                    "users": users,
                    "message": f"{self.user.username} joined the room",
                },
            },
        )

    async def disconnect(self, close_code):
        users = self.remove_presence()
        if hasattr(self, "group_name"):
            await self.channel_layer.group_send(
                self.group_name,
                {
                    "type": "presence_update",
                    "payload": {
                        "type": "presence",
                        "users": users,
                        "message": f"{getattr(self.user, 'username', 'A user')} left the room",
                    },
                },
            )
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        data = json.loads(text_data or "{}")
        if data.get("type") != "edit":
            return

        result = await self.persist_edit(
            EditPatch(
                author=data.get("author", "Anonymous"),
                base_version=int(data.get("base_version", 0)),
                start=int(data.get("start", 0)),
                end=int(data.get("end", 0)),
                text=data.get("text", ""),
            )
        )
        await self.channel_layer.group_send(
            self.group_name,
            {
                "type": "broadcast_edit",
                "payload": result,
            },
        )

    async def broadcast_edit(self, event):
        await self.send_json(event["payload"])

    async def presence_update(self, event):
        await self.send_json(event["payload"])

    async def send_json(self, payload):
        await self.send(text_data=json.dumps(payload))

    def add_presence(self):
        room = self.room_presence.setdefault(self.document_id, {})
        room[self.channel_name] = self.user.username
        return sorted(set(room.values()))

    def remove_presence(self):
        room = self.room_presence.setdefault(self.document_id, {})
        room.pop(getattr(self, "channel_name", ""), None)
        return sorted(set(room.values()))

    @sync_to_async
    def get_document_payload(self):
        document = Document.objects.select_related("owner").get(id=self.document_id)
        return document_payload(document)

    @sync_to_async
    def get_user_from_token(self):
        query = parse_qs(self.scope.get("query_string", b"").decode())
        key = (query.get("token") or [""])[0]
        token = AuthToken.objects.select_related("user").filter(key=key).first()
        return token.user if token else None

    @sync_to_async
    def can_access_document(self):
        return Document.objects.filter(id=self.document_id).filter(
            models.Q(owner=self.user) | models.Q(members__user=self.user)
        ).exists()

    @sync_to_async
    def persist_edit(self, patch: EditPatch):
        with transaction.atomic():
            document = Document.objects.select_for_update().get(id=self.document_id)
            current_version = document.version
            conflict = detect_conflict(current_version, document.content, patch)

            document.content = apply_patch(document.content, patch)
            document.version += 1
            document.save(update_fields=["content", "version", "updated_at"])

            version = DocumentVersion.objects.create(
                document=document,
                version=document.version,
                content=document.content,
                author=patch.author,
                reason="WebSocket edit applied",
            )

            conflict_data = None
            if conflict["has_conflict"]:
                explanation = explain_conflict(
                    patch.author,
                    patch.base_version,
                    current_version,
                    conflict["location"],
                )
                conflict_event = ConflictEvent.objects.create(
                    document=document,
                    base_version=patch.base_version,
                    resolved_version=document.version,
                    author=patch.author,
                    location=conflict["location"],
                    incoming_text=patch.text,
                    server_text=conflict["server_text"],
                    explanation=explanation,
                )
                conflict_data = conflict_payload(conflict_event)

            return {
                "type": "document_updated",
                "document": document_payload(document),
                "version": version_payload(version),
                "conflict": conflict_data,
            }
