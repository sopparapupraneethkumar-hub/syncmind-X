from dataclasses import dataclass


@dataclass
class EditPatch:
    author: str
    base_version: int
    start: int
    end: int
    text: str


def clamp_range(start: int, end: int, content: str) -> tuple[int, int]:
    safe_start = max(0, min(start, len(content)))
    safe_end = max(safe_start, min(end, len(content)))
    return safe_start, safe_end


def apply_patch(content: str, patch: EditPatch) -> str:
    start, end = clamp_range(patch.start, patch.end, content)
    return content[:start] + patch.text + content[end:]


def detect_conflict(current_version: int, content: str, patch: EditPatch) -> dict:
    if patch.base_version == current_version:
        return {"has_conflict": False, "location": "No overlap", "server_text": ""}

    start, end = clamp_range(patch.start, patch.end, content)
    server_text = content[start:end]
    location = f"characters {start}-{end}"
    has_overlap = bool(server_text or patch.text)

    return {
        "has_conflict": has_overlap,
        "location": location,
        "server_text": server_text,
    }


def explain_conflict(author: str, base_version: int, current_version: int, location: str) -> str:
    return (
        f"{author} edited {location} from version {base_version}, but the document "
        f"was already at version {current_version}. SyncMind X applied a last-writer "
        "merge to keep the session live and recorded this event for review."
    )
