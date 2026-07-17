"""
Run the Receipt Task Printer with Waitress instead of Flask's dev server.

Use this (not `python app.py`) any time the app is reachable outside this
machine - which, given Tailscale Funnel is in use, is always. Waitress is
a pure-Python production WSGI server with no extra system dependencies,
which makes it a good fit for Windows.

Usage:
    python serve.py
"""

from waitress import serve

from app import app, print_startup_info

if __name__ == "__main__":
    print_startup_info()

    print("Serving with Waitress on http://0.0.0.0:5000 (production mode)")
    print("Press Ctrl+C to stop.\n")

    serve(app, host="0.0.0.0", port=5000)
