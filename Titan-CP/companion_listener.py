"""
Titan-CP — Competitive Companion Listener
Flask server on localhost:10043 that receives problem data from the
Competitive Companion browser extension.
"""

import threading
import json
import queue

# Use a global queue so the UI can read incoming problems
incoming_queue: queue.Queue = queue.Queue()

_server_thread = None
_running = False


def _create_app():
    try:
        from flask import Flask, request, jsonify
    except ImportError:
        return None

    app = Flask(__name__)
    app.logger.disabled = True

    import logging
    log = logging.getLogger("werkzeug")
    log.setLevel(logging.ERROR)

    @app.route("/", methods=["POST"])
    def receive_problem():
        try:
            data = request.get_json(force=True)
            if data:
                incoming_queue.put(data)
            return jsonify({"status": "ok"}), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 400

    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({"status": "running"}), 200

    return app


def start_listener(port: int = 10043):
    """Start the Flask listener in a daemon thread."""
    global _server_thread, _running

    if _running:
        return

    app = _create_app()
    if app is None:
        print("[Companion] Flask not available — listener not started.")
        return

    def _run():
        global _running
        _running = True
        try:
            app.run(host="127.0.0.1", port=port, threaded=True, use_reloader=False)
        except Exception as e:
            print(f"[Companion] Server error: {e}")
        finally:
            _running = False

    _server_thread = threading.Thread(target=_run, daemon=True)
    _server_thread.start()
    print(f"[Companion] Listening on http://127.0.0.1:{port}")


def is_running() -> bool:
    return _running


def parse_companion_data(data: dict) -> dict:
    """
    Convert raw Competitive Companion JSON to Titan-CP problem format.
    Returns: {name, url, platform, problem_id, test_cases}
    """
    url = data.get("url", "")
    name = data.get("name", "Unknown")
    tests = data.get("tests", [])

    # Detect platform
    if "codeforces.com" in url:
        platform = "codeforces"
    elif "atcoder.jp" in url:
        platform = "atcoder"
    elif "leetcode.com" in url:
        platform = "leetcode"
    else:
        platform = "other"

    # Build a problem_id
    problem_id = ""
    if platform == "codeforces":
        parts = url.rstrip("/").split("/")
        if "problem" in parts:
            idx = parts.index("problem")
            contest_id = parts[idx - 1]
            index = parts[idx + 1]
            problem_id = f"{contest_id}{index.upper()}"
    if not problem_id:
        # Fallback: slugify name
        problem_id = name.replace(" ", "_").replace(".", "").upper()[:20]

    return {
        "name": name,
        "url": url,
        "platform": platform,
        "problem_id": problem_id,
        "test_cases": json.dumps(tests),
    }
