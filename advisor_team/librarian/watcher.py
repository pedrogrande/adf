"""
File watcher for the Librarian knowledge base.

Watches /Users/peteargent/knowledge for .md and .pdf file events
and enqueues them for ingestion processing.

Does NOT call agents directly — queue only.
"""

import os
import re
from pathlib import Path
from typing import Optional

import psycopg
from psycopg import sql
from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

# ── Configuration ──────────────────────────────────────────────────────────────

WATCH_ROOT = os.getenv("LIBRARIAN_WATCH_ROOT", "/Users/peteargent/knowledge")
DB_URL = os.getenv("ADVISOR_DB_URL", "postgresql+psycopg://ai:ai@localhost:5532/ai")

# Convert the URL format for psycopg (not sqlalchemy)
DB_URL_PSYCOPG = DB_URL.replace("postgresql+psycopg://", "postgresql://")

# Ignored patterns
IGNORED_PATTERNS = [
    r"\.DS_Store$",
    r".*~$",
    r"\.tmp$",
    r"^\.",  # hidden files
]

# Allowed extensions
ALLOWED_EXTENSIONS = {".md", ".pdf"}


# ── Database Connection ───────────────────────────────────────────────────────


def get_connection():
    """Get a database connection."""
    return psycopg.connect(DB_URL_PSYCOPG)


def enqueue_file(file_path: str, event_type: str) -> Optional[str]:
    """
    Insert a row into ingestion_queue.

    Args:
        file_path: Absolute path to the file
        event_type: 'created' or 'modified'

    Returns:
        Queue item ID if successful, None otherwise
    """
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO ingestion_queue (file_path, event_type, status)
                    VALUES (%s, %s, 'pending')
                    RETURNING id
                    """,
                    (file_path, event_type),
                )
                result = cur.fetchone()
                conn.commit()
                return str(result[0]) if result else None
    except Exception as e:
        print(f"[watcher] Error enqueuing {file_path}: {e}")
        return None


# ── Event Handler ───────────────────────────────────────────────────────────────


class KnowledgeFileHandler(FileSystemEventHandler):
    """Handles file system events for the knowledge directory."""

    def __init__(self):
        super().__init__()

    def _should_process(self, path: str) -> bool:
        """Check if the file should be processed."""
        # Check extension
        ext = Path(path).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            return False

        # Check ignored patterns
        filename = Path(path).name
        for pattern in IGNORED_PATTERNS:
            if re.search(pattern, filename):
                return False

        # Ignore directories
        if Path(path).is_dir():
            return False

        return True

    def on_created(self, event: FileSystemEvent):
        """Handle file creation events."""
        if event.is_directory:
            return

        if not self._should_process(event.src_path):
            return

        print(f"[watcher] File created: {event.src_path}")
        enqueue_file(event.src_path, "created")

    def on_modified(self, event: FileSystemEvent):
        """Handle file modification events."""
        if event.is_directory:
            return

        if not self._should_process(event.src_path):
            return

        print(f"[watcher] File modified: {event.src_path}")
        enqueue_file(event.src_path, "modified")


# ── Main Entry Point ────────────────────────────────────────────────────────────


def run_watcher():
    """Start the file watcher service."""
    print(f"[watcher] Starting file watcher for: {WATCH_ROOT}")

    if not Path(WATCH_ROOT).exists():
        print(f"[watcher] ERROR: Watch directory does not exist: {WATCH_ROOT}")
        return

    event_handler = KnowledgeFileHandler()
    observer = Observer()
    observer.schedule(event_handler, WATCH_ROOT, recursive=True)
    observer.start()

    print("[watcher] Watching for .md and .pdf file changes...")
    print("[watcher] Press Ctrl+C to stop")

    try:
        observer.join()
    except KeyboardInterrupt:
        print("\n[watcher] Stopping...")
        observer.stop()
    observer.join()


if __name__ == "__main__":
    run_watcher()
