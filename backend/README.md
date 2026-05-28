# Backend

The backend is a Django and Django Channels application.

Core files:

- `collab/models.py`: `Document`, `DocumentVersion`, and `ConflictEvent`
- `collab/conflicts.py`: patch application, conflict detection, and explanations
- `collab/consumers.py`: WebSocket lifecycle and edit broadcasting
- `collab/views.py`: document REST endpoints

Run from this folder after installing requirements:

```bash
python manage.py migrate
python manage.py runserver
```
