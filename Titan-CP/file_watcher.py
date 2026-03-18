"""
Titan-CP — File Watcher
Monitors workspace/{problem_id}/solution.cpp using watchdog.
On save, pushes file contents into a shared queue.
"""

import os
import queue
import threading

code_update_queue: queue.Queue = queue.Queue()

_observer = None


def _get_handler(filepath: str):
    try:
        from watchdog.events import FileSystemEventHandler
    except ImportError:
        return None

    class _Handler(FileSystemEventHandler):
        def on_modified(self, event):
            if not event.is_directory and os.path.normpath(event.src_path) == os.path.normpath(filepath):
                try:
                    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                        code = f.read()
                    code_update_queue.put({"file": filepath, "code": code})
                except Exception:
                    pass

    return _Handler()


def start_watching(filepath: str):
    """Start watching a single file for changes."""
    global _observer

    try:
        from watchdog.observers import Observer
    except ImportError:
        print("[Watcher] watchdog not available.")
        return

    stop_watching()

    handler = _get_handler(filepath)
    if handler is None:
        return

    directory = os.path.dirname(filepath)
    os.makedirs(directory, exist_ok=True)

    _observer = Observer()
    _observer.schedule(handler, path=directory, recursive=False)
    _observer.daemon = True
    _observer.start()
    print(f"[Watcher] Watching: {filepath}")


def stop_watching():
    global _observer
    if _observer and _observer.is_alive():
        _observer.stop()
        _observer.join()
        _observer = None
