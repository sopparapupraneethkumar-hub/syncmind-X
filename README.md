# SyncMind X

SyncMind X is a real-time collaborative editor that synchronizes document edits and explains edit conflicts instead of silently hiding them.

## Project Title

**SyncMind X - Real-Time Collaborative Editor with Conflict Intelligence**

## Project Idea

This project is a real-time collaborative system where multiple users can work on the same document simultaneously. The system not only synchronizes changes instantly but also detects and explains conflicts that occur when users edit the same content at the same time.

## Problem Statement

In existing tools like Google Docs, multiple users can edit a document together, but when conflicts happen, they are resolved automatically without explaining the reason. This makes it difficult to understand what changes occurred and why.

## Proposed Solution

SyncMind X solves this problem by building a collaborative editing platform that:

- Enables real-time multi-user editing
- Detects concurrent editing conflicts
- Resolves conflicts using structured logic
- Provides clear explanations of conflicts: who edited, where it happened, and why it was considered a conflict
- Protects collaborative sessions with user authentication, document ownership, and share codes

## Key Features

- Authentication with registration, login, hashed passwords, and bearer tokens
- Real-time collaboration using WebSockets
- Conflict detection and structured resolution engine
- Conflict reasoning system with who, where, and why explanations
- Version history with restore and draft undo support
- Multi-user session management with share-code based document joining
- React editor interface with authenticated session identity and live sync status
- PostgreSQL-backed document, version, conflict, user, token, and membership records

## Technologies Used

- Frontend: React
- Backend: Django
- Database: PostgreSQL
- Real-time communication: WebSockets with Django Channels
- Authentication: Django `User` model with secure password hashing and project bearer tokens

## Expected Outcome

This system improves collaboration by making conflict handling transparent and understandable. It is useful in document editing, code collaboration, academic writing, and team-based systems where users need to understand not only the final result but also the reason behind conflict resolution.

## In One Line

A real-time collaborative editor that not only resolves conflicts but also explains them for better understanding and debugging.

## Project Structure

```text
syncmind-x/
  backend/
    collab/              Django app for auth, documents, versions, conflicts, and sockets
    syncmind/            Django project settings, ASGI, WSGI, URLs
    manage.py
    requirements.txt
  frontend/
    src/                 React app and styling
    package.json
  docker-compose.yml     PostgreSQL service for local development
  .env.example
```

## How Conflict Intelligence Works

Every edit sent by the client includes the authenticated user and the document version the user edited from. The server compares that `base_version` with the current stored version:

- If versions match, the edit is applied as a normal patch.
- If versions differ, SyncMind X treats it as a concurrent edit conflict.
- The server still applies a structured last-writer merge so collaboration remains live.
- A `ConflictEvent` is saved with author, affected character range, incoming text, server text, and a plain-language explanation.
- All connected users receive the resolved document and conflict explanation over WebSocket.

## Authentication Flow

- A user registers or logs in from the React app.
- Django stores the user with built-in password hashing.
- The backend issues a bearer token.
- React stores that token locally and sends it in the `Authorization` header for REST calls.
- WebSocket connections pass the token in the query string.
- Documents are visible only to their owner and users who joined with the document share code.

## Local Setup

1. Start PostgreSQL:

```bash
docker compose up -d
```

2. Create backend environment:

```bash
cd backend
copy ..\.env.example .env
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

3. Start frontend in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

4. Open the app:

```text
http://localhost:5173
```

To test conflicts, register two users in two browser windows, create a document with one user, join it with the other user using the share code, edit the same text from the same base version, and click `Sync edit` in both windows.

## API Overview

- `POST /api/auth/register/` creates a user and returns a bearer token.
- `POST /api/auth/login/` logs in and returns a bearer token.
- `GET /api/auth/me/` returns the active user.
- `GET /api/documents/` lists documents available to the authenticated user.
- `POST /api/documents/` creates a user-owned document.
- `POST /api/documents/join/` joins a document by share code.
- `GET /api/documents/<id>/` returns a document with recent versions and conflicts.
- `ws://127.0.0.1:8000/ws/documents/<id>/?token=<token>` streams document snapshots, edits, and conflict explanations.

## Notes

The included channel layer is in-memory for simple local development. For production, replace it with Redis-backed Channels configuration, add token expiry, and move secrets out of local environment files.
