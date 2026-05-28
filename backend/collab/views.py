import json

from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt

from .models import AuthToken, Document, DocumentMember
from .serializers import conflict_payload, document_payload, version_payload


def auth_user(request):
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    token = AuthToken.objects.select_related("user").filter(key=header.removeprefix("Bearer ").strip()).first()
    return token.user if token else None


def auth_payload(user, token):
    return {
        "token": token.key,
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
        },
    }


def accessible_documents(user):
    owned = Document.objects.filter(owner=user)
    shared = Document.objects.filter(members__user=user)
    return (owned | shared).distinct().order_by("-updated_at")


def get_accessible_document(user, document_id):
    return accessible_documents(user).get(id=document_id)


@csrf_exempt
@require_http_methods(["POST"])
def register(request):
    data = json.loads(request.body or "{}")
    username = data.get("username", "").strip()
    password = data.get("password", "")
    email = data.get("email", "").strip()

    if len(username) < 3 or len(password) < 6:
        return JsonResponse({"error": "Username must be 3+ characters and password must be 6+ characters."}, status=400)
    if User.objects.filter(username=username).exists():
        return JsonResponse({"error": "Username already exists."}, status=400)

    user = User.objects.create_user(username=username, password=password, email=email)
    token = AuthToken.issue(user)
    return JsonResponse(auth_payload(user, token), status=201)


@csrf_exempt
@require_http_methods(["POST"])
def login(request):
    data = json.loads(request.body or "{}")
    user = authenticate(username=data.get("username", ""), password=data.get("password", ""))
    if not user:
        return JsonResponse({"error": "Invalid username or password."}, status=401)
    token = AuthToken.issue(user)
    return JsonResponse(auth_payload(user, token))


@require_http_methods(["GET"])
def me(request):
    user = auth_user(request)
    if not user:
        return JsonResponse({"error": "Authentication required."}, status=401)
    return JsonResponse({"user": {"id": user.id, "username": user.username, "email": user.email}})


@csrf_exempt
def documents(request):
    user = auth_user(request)
    if not user:
        return JsonResponse({"error": "Authentication required."}, status=401)

    if request.method == "GET":
        docs = [document_payload(doc) for doc in accessible_documents(user)]
        return JsonResponse({"documents": docs})

    if request.method == "POST":
        data = json.loads(request.body or "{}")
        document = Document.objects.create(
            owner=user,
            title=data.get("title", "Untitled SyncMind Document"),
            content=data.get("content", ""),
        )
        return JsonResponse(document_payload(document), status=201)

    return JsonResponse({"error": "Method not allowed"}, status=405)


def document_detail(request, document_id):
    user = auth_user(request)
    if not user:
        return JsonResponse({"error": "Authentication required."}, status=401)
    try:
        document = get_accessible_document(user, document_id)
    except Document.DoesNotExist:
        return JsonResponse({"error": "Document not found or access denied."}, status=404)
    return JsonResponse(
        {
            "document": document_payload(document),
            "versions": [version_payload(item) for item in document.versions.all()[:20]],
            "conflicts": [conflict_payload(item) for item in document.conflicts.all()[:20]],
        }
    )


@csrf_exempt
@require_http_methods(["POST"])
def join_document(request):
    user = auth_user(request)
    if not user:
        return JsonResponse({"error": "Authentication required."}, status=401)

    data = json.loads(request.body or "{}")
    code = data.get("session_code", "").strip().upper()
    document = Document.objects.filter(session_code=code).first()
    if not document:
        return JsonResponse({"error": "No document found for that share code."}, status=404)

    if document.owner_id != user.id:
        DocumentMember.objects.get_or_create(document=document, user=user)
    return JsonResponse(document_payload(document))
