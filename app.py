"""
Receipt Task Printer
---------------------
A tiny local webservice that lets you type a task into a webpage and
print it out nicely on a receipt printer using ESC/POS commands.

Run with:  python app.py
Then open: http://localhost:5000
"""

from datetime import datetime

from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

# How many characters fit on one line of your receipt paper.
# 58mm paper (small rolls)  -> ~32 characters
# 80mm paper (larger rolls) -> ~48 characters
CHARS_PER_LINE = 32


def get_printer_names():
    """Return the list of printer names installed on this Windows machine."""
    import win32print

    printers = win32print.EnumPrinters(
        win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
    )
    # Each entry is a tuple; index 2 is the printer name
    return sorted(p[2] for p in printers)


def print_task(printer_name, title, notes, priority, due_date):
    """Send a nicely formatted task to the given printer."""
    from escpos.printer import Win32Raw

    p = Win32Raw(printer_name)
    line = "-" * CHARS_PER_LINE

    # Header
    p.set(align="center", bold=True, width=2, height=2)
    p.textln("TO DO")
    p.set(align="center", bold=False, width=1, height=1)
    p.textln(datetime.now().strftime("%a %b %d, %Y  %I:%M %p"))
    p.textln(line)

    # Title
    p.set(align="left", bold=True, width=1, height=2)
    p.textln(title)
    p.set(bold=False, width=1, height=1)

    # Meta info
    if priority:
        p.textln(f"Priority: {priority}")
    if due_date:
        p.textln(f"Due: {due_date}")

    # Notes
    if notes:
        p.textln(line)
        p.set(align="left", bold=False, width=1, height=1)
        for paragraph in notes.splitlines():
            p.textln(paragraph)

    p.textln(line)
    p.set(align="left", width=2, height=2)
    p.textln("[ ]  Done")

    p.text("\n\n")
    p.cut()
    p.close()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/printers")
def api_printers():
    try:
        return jsonify({"printers": get_printer_names()})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/print", methods=["POST"])
def print_route():
    data = request.get_json(force=True)

    printer_name = (data.get("printer") or "").strip()
    title = (data.get("title") or "").strip()
    notes = (data.get("notes") or "").strip()
    priority = (data.get("priority") or "").strip()
    due_date = (data.get("due_date") or "").strip()

    if not printer_name:
        return jsonify({"error": "No printer selected."}), 400
    if not title:
        return jsonify({"error": "Task title is required."}), 400

    try:
        print_task(printer_name, title, notes, priority, due_date)
    except Exception as e:
        return jsonify({"error": f"Printing failed: {e}"}), 500

    return jsonify({"ok": True})


if __name__ == "__main__":
    # host="0.0.0.0" makes this reachable from other devices on your WiFi,
    # not just from this computer.
    #
    # debug=False on purpose: Flask's debug mode includes an interactive
    # in-browser console that can run arbitrary code on this machine if it
    # ever hits an error page. That's fine on localhost-only, but not once
    # the app is reachable by other devices on your network.
    app.run(debug=False, host="0.0.0.0", port=5000)
