# SyncMind X - PPT Ready Report

## Project Title

**SyncMind X - Real-Time Collaborative Editor with Conflict Intelligence**

## One-Line Summary

SyncMind X is a real-time collaborative editor that not only synchronizes changes between multiple users but also detects, records, and explains editing conflicts.

## Problem Statement

Existing collaborative tools such as Google Docs allow many users to edit the same document at the same time. However, when two users edit the same content concurrently, the system usually resolves the conflict silently. Users can see the final result, but they do not clearly understand who changed what, where the conflict happened, or why a particular version was accepted.

## Proposed Solution

SyncMind X solves this limitation by adding **Conflict Intelligence** to real-time collaboration. The system allows multiple users to edit the same document through WebSockets, tracks document versions, detects stale-version edits, and creates a readable explanation whenever a conflict occurs.

## Key Features

- Secure user registration and login
- User-owned documents
- Share-code based collaboration rooms
- Real-time synchronization using WebSockets
- Live participant presence
- Version history with restore support
- Conflict detection using document version comparison
- Conflict reasoning with who, where, and why explanation
- Activity stream for room joins, sync events, and conflicts
- PostgreSQL storage for users, documents, versions, and conflict records

## Unique Feature

The unique feature of SyncMind X is its **Conflict Intelligence Engine**. Instead of silently resolving conflicts, it explains:

- **Who** made the conflicting edit
- **Where** the conflict occurred in the document
- **Why** the conflict happened
- **What incoming text** was submitted
- **What server text** already existed
- **Which document version** was involved

## How It Competes With Google Docs

Google Docs is excellent for live collaboration, but it does not focus on explaining conflict decisions to users. SyncMind X is different because it makes conflict resolution transparent. It is designed not only for writing documents but also for debugging collaboration problems in academic work, code collaboration, legal review, and team-based editing.

## System Architecture

Frontend:
React application with authentication screens, dashboard, editor, conflict panel, live participants, activity stream, and version history.

Backend:
Django application with REST APIs, authentication, document management, conflict logic, and WebSocket consumers.

Database:
PostgreSQL stores users, tokens, documents, document members, versions, and conflict events.

Real-Time Layer:
Django Channels handles WebSocket connections for live document synchronization and room presence.

## Workflow

1. User registers or logs in.
2. User creates a document.
3. The system generates a secure share code.
4. Another user joins using the share code.
5. Both users edit the same document.
6. Edits are sent through WebSocket.
7. Backend checks the edit base version.
8. If the edit is stale, a conflict is recorded.
9. The conflict explanation is broadcast to connected users.
10. The document version history is updated.

## Technologies Used

- Frontend: React
- Backend: Django
- Database: PostgreSQL
- Real-time communication: WebSockets using Django Channels
- Authentication: Django User model with password hashing and bearer tokens

## Expected Outcome

SyncMind X improves collaborative editing by making conflict handling understandable and transparent. It helps users trust the system because they can see not only the final document state but also the reasoning behind conflict resolution.

## Demonstration Plan

1. Login as User 1.
2. Create a document.
3. Copy the share code.
4. Login as User 2 in another browser.
5. Join the same document using the share code.
6. Show live participants.
7. Make edits and click Sync Edit.
8. Show version history.
9. Edit the same sentence from two users.
10. Show conflict intelligence and activity stream.

