"""Tool functions for the Personal Knowledge & Task Agent.

These functions are exposed to the LLM as callable tools and are also used
directly by unit tests.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

NOTES_DIR = Path("data/notes")
TODOS_FILE = Path("data/todos.json")


def _load_todos() -> list[dict[str, Any]]:
    """Load todos from disk, returning an empty list if the file is missing or invalid."""
    if not TODOS_FILE.exists():
        return []
    try:
        data = json.loads(TODOS_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    if not isinstance(data, list):
        return []
    return data


def _save_todos(todos: list[dict[str, Any]]) -> None:
    """Persist todos to disk as formatted JSON."""
    TODOS_FILE.parent.mkdir(parents=True, exist_ok=True)
    TODOS_FILE.write_text(json.dumps(todos, indent=2) + "\n", encoding="utf-8")


def search_notes(query: str) -> str:
    """Search local markdown notes for chunks relevant to a query.

    Performs simple keyword-overlap retrieval over markdown files in NOTES_DIR.
    Files are split into paragraph chunks, scored by case-insensitive keyword
    overlap, and the top 3 matching chunks are returned with source filenames.

    Args:
        query: The user's search query.

    Returns:
        A formatted string containing the top matching chunks, or a clear
        message when no matches are found.
    """
    if not NOTES_DIR.exists():
        return "No matching notes were found."

    query_terms = [term for term in re.findall(r"\w+", query.lower()) if term]
    if not query_terms:
        return "No matching notes were found."

    scored: list[tuple[int, int, str, str]] = []
    for note_path in sorted(NOTES_DIR.glob("*.md")):
        try:
            text = note_path.read_text(encoding="utf-8")
        except OSError:
            continue
        chunks = [chunk.strip() for chunk in re.split(r"\n\s*\n", text) if chunk.strip()]
        for index, chunk in enumerate(chunks):
            chunk_lower = chunk.lower()
            score = sum(1 for term in query_terms if term in chunk_lower)
            if score > 0:
                # Negative index as a tiebreaker keeps earlier chunks stable after reverse sort.
                scored.append((score, -index, note_path.name, chunk))

    if not scored:
        return "No matching notes were found."

    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    top_matches = scored[:3]
    results = []
    for score, _index, filename, chunk in top_matches:
        results.append(f"Source: {filename} (score: {score})\n{chunk}")
    return "\n\n---\n\n".join(results)


def add_todo(task: str, due_date: str = "") -> str:
    """Add a new todo item to persistent storage.

    Args:
        task: Description of the task to add.
        due_date: Optional due date string.

    Returns:
        A confirmation message including the new task ID.
    """
    todos = _load_todos()
    next_id = max((int(todo.get("id", 0)) for todo in todos), default=0) + 1
    todo = {
        "id": next_id,
        "task": task,
        "due_date": due_date,
        "completed": False,
    }
    todos.append(todo)
    _save_todos(todos)
    return f"Added todo #{next_id}: {task}"


def list_todos(include_completed: bool = False) -> str:
    """List todos from persistent storage.

    Args:
        include_completed: Whether to include completed todos.

    Returns:
        A formatted string of todos, or "No todos found." if none match.
    """
    todos = _load_todos()
    if not include_completed:
        todos = [todo for todo in todos if not todo.get("completed", False)]

    if not todos:
        return "No todos found."

    lines: list[str] = []
    for todo in todos:
        status = "x" if todo.get("completed", False) else " "
        due_date = str(todo.get("due_date", "")).strip()
        due_part = f" (due: {due_date})" if due_date else ""
        lines.append(
            f"- [{status}] #{todo.get('id')}: {todo.get('task', '')}{due_part}"
        )
    return "\n".join(lines)


def complete_todo(todo_id: int) -> str:
    """Mark a todo as completed by ID.

    Args:
        todo_id: The integer ID of the todo to complete.

    Returns:
        A confirmation message, or an error message if the ID was not found.
    """
    todos = _load_todos()
    for todo in todos:
        if int(todo.get("id", -1)) == int(todo_id):
            if todo.get("completed", False):
                return f"Todo #{todo_id} is already completed."
            todo["completed"] = True
            _save_todos(todos)
            return f"Completed todo #{todo_id}: {todo.get('task', '')}"
    return f"Error: todo with ID {todo_id} was not found."


TOOL_FUNCTIONS = {
    "search_notes": search_notes,
    "add_todo": add_todo,
    "list_todos": list_todos,
    "complete_todo": complete_todo,
}
