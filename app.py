"""
Receipt Task Printer
---------------------
A tiny local webservice that lets you type a task into a webpage and
print it out nicely on a receipt printer using ESC/POS commands.

"""

import json
import os
import secrets
from datetime import datetime
from functools import wraps

from flask import Flask, g, jsonify, redirect, render_template, request, session, url_for

app = Flask(__name__)

# Session signing key. Regenerated each restart, which just means everyone
# gets logged out when you restart the server - not a problem for this app.
app.secret_key = secrets.token_hex(32)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USERS_PATH = os.path.join(BASE_DIR, "users.json")
USAGE_PATH = os.path.join(BASE_DIR, "usage.json")

# How many characters fit on one line of your receipt paper.
# 58mm paper (small rolls)  -> ~32 characters
# 80mm paper (larger rolls) -> ~48 characters
CHARS_PER_LINE = 48


def load_users():
    """Each entry: {"name": ..., "password": ..., "daily_limit": ...}.
    Edit users.json to add/remove people or change their limits - no
    restart-proofing needed, this file is re-read on every login.

    users.json is gitignored on purpose (it holds real passwords). If
    you've just cloned this repo, copy users.example.json to users.json
    and fill in real passwords first.
    """
    if not os.path.exists(USERS_PATH):
        raise FileNotFoundError(
            "users.json not found. Copy users.example.json to users.json "
            "and set real passwords before running the app."
        )
    with open(USERS_PATH) as f:
        return json.load(f)


def find_user_by_password(password):
    for user in load_users():
        if secrets.compare_digest(password, user["password"]):
            return user
    return None


def find_user_by_name(name):
    for user in load_users():
        if user["name"] == name:
            return user
    return None


def _today():
    return datetime.now().strftime("%Y-%m-%d")


def load_usage():
    if not os.path.exists(USAGE_PATH):
        return {}
    with open(USAGE_PATH) as f:
        return json.load(f)


def save_usage(usage):
    with open(USAGE_PATH, "w") as f:
        json.dump(usage, f, indent=2)


def get_usage_count(name):
    usage = load_usage()
    entry = usage.get(name)
    if not entry or entry.get("date") != _today():
        return 0
    return entry["count"]


def increment_usage(name):
    """Returns the new count after incrementing."""
    usage = load_usage()
    entry = usage.get(name)
    if not entry or entry.get("date") != _today():
        entry = {"date": _today(), "count": 0}
    entry["count"] += 1
    usage[name] = entry
    save_usage(usage)
    return entry["count"]


VISITOR_COOKIE = "visitor_id"


def get_visitor_id():
    """Stable per-browser ID, kept in a long-lived cookie (survives server
    restarts, unlike the session cookie). Generated on first visit."""
    if "visitor_id" not in g:
        g.visitor_id = request.cookies.get(VISITOR_COOKIE) or secrets.token_hex(4)
    return g.visitor_id


@app.after_request
def set_visitor_cookie(response):
    # Only set the cookie when we actually assigned a new ID this request,
    # so the expiry date isn't constantly refreshed into the far future.
    if "visitor_id" in g and request.cookies.get(VISITOR_COOKIE) != g.visitor_id:
        response.set_cookie(VISITOR_COOKIE, g.visitor_id, max_age=10 * 365 * 24 * 3600)
    return response


def summarize_user_agent(ua):
    """Turn a raw User-Agent string into a short human label like
    'iPhone / Safari' or 'Windows / Chrome'. Browsers don't expose device
    names, so this is the closest available description of the device."""
    ua_l = ua.lower()
    if "iphone" in ua_l:
        device = "iPhone"
    elif "ipad" in ua_l:
        device = "iPad"
    elif "android" in ua_l:
        device = "Android"
        if "mobile" not in ua_l:
            device = "Android tablet"
    elif "windows" in ua_l:
        device = "Windows"
    elif "mac os" in ua_l or "macintosh" in ua_l:
        device = "Mac"
    elif "linux" in ua_l:
        device = "Linux"
    else:
        device = "Unknown device"

    if "edg" in ua_l:
        browser = "Edge"
    elif "chrome" in ua_l and "safari" in ua_l:
        browser = "Chrome"
    elif "safari" in ua_l:
        browser = "Safari"
    elif "firefox" in ua_l:
        browser = "Firefox"
    else:
        browser = "Unknown browser"

    return f"{device} / {browser}"


def record_visitor(visitor_id):
    """Remember each unique visitor in usage.json, keyed by ID, with a
    short device description, IP, and visit counter - so you can count
    distinct people and recognize repeat visitors."""
    usage = load_usage()
    visitors = usage.setdefault("_visitors", {})
    # Migrate the old list-of-IDs format if present.
    if isinstance(visitors, list):
        visitors = {vid: {} for vid in visitors}
        usage["_visitors"] = visitors
    now = datetime.now().isoformat(timespec="seconds")
    entry = visitors.setdefault(visitor_id, {
        "first_seen": now,
        "visits": 0,
    })
    entry["last_seen"] = now
    entry["visits"] = entry.get("visits", 0) + 1
    ua = request.headers.get("User-Agent", "")
    if ua:
        label = summarize_user_agent(ua)
        # Don't clobber a known device with an unrecognizable UA later on.
        if label != "Unknown device / Unknown browser" or "device" not in entry:
            entry["device"] = label
        entry["user_agent"] = ua
    # Behind Tailscale Funnel, remote_addr is the relay's IP; the real
    # client IP is the first entry of X-Forwarded-For.
    forwarded = request.headers.get("X-Forwarded-For", "")
    ip = forwarded.split(",")[0].strip() if forwarded else request.remote_addr
    if ip:
        entry["ip"] = ip
    save_usage(usage)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        name = session.get("username")
        if not name or not find_user_by_name(name):
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def get_printer_names():
    """Return the list of printer names installed on this Windows machine."""
    import win32print

    printers = win32print.EnumPrinters(
        win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
    )
    # Each entry is a tuple; index 2 is the printer name
    return sorted(p[2] for p in printers)


def build_receipt_lines(template_type, data, sender_name=None):
    template_type = (template_type or "task").strip().lower()
    title = (data.get("title") or "").strip()
    notes = (data.get("notes") or "").strip()
    priority = (data.get("priority") or "").strip()
    due_date = (data.get("due_date") or "").strip()
    sender_name = (sender_name or "").strip()
    #print("sender_name:", repr(sender_name))

    if template_type == "grocery":
        lines = ["GROCERY LIST", "=" * CHARS_PER_LINE]
        lines.append(title or "Weekly groceries")
        lines.append("")
        items = [item.strip() for item in (data.get("items") or "").splitlines() if item.strip()]
        if not items:
            items = ["(add items)"]
        for item in items:
            lines.append(item)
        if notes:
            lines.append("")
            lines.append("Notes:")
            lines.extend(notes.splitlines())
        return lines

    if template_type == "message":
        lines = ["MESSAGE", "=" * CHARS_PER_LINE]
        message = (data.get("message") or "").strip() or "No message entered."
        for paragraph in message.splitlines():
            if paragraph.strip():
                lines.append(paragraph.strip())
        return lines

    if template_type == "recipe":
        lines = ["RECIPE CARD", "=" * CHARS_PER_LINE]
        lines.append(title or "Recipe")
        servings = (data.get("servings") or "").strip()
        if servings:
            lines.append(f"Servings: {servings}")
        lines.append("")
        ingredients = [item.strip() for item in (data.get("ingredients") or "").splitlines() if item.strip()]
        lines.append("Ingredients")
        if ingredients:
            for item in ingredients:
                lines.append(item)
        else:
            lines.append("Add ingredients")
        lines.append("")
        steps = [step.strip() for step in (data.get("steps") or "").splitlines() if step.strip()]
        lines.append("Steps")
        if steps:
            for idx, step in enumerate(steps, start=1):
                lines.append(f"{idx}. {step}")
        else:
            lines.append("Add steps")
        if notes:
            lines.append("")
            lines.append("Notes:")
            lines.extend(notes.splitlines())
        return lines

    if template_type == "chore":
        lines = ["CHORE LIST", "=" * CHARS_PER_LINE]
        lines.append(title or "Chores")
        lines.append("")
        items = [item.strip() for item in (data.get("items") or "").splitlines() if item.strip()]
        if not items:
            items = ["(add chore)"]
        for item in items:
            lines.append(f"[ ] {item}")
        if notes:
            lines.append("")
            lines.append("Notes:")
            lines.extend(notes.splitlines())
        return lines

    lines = ["TASK", "=" * CHARS_PER_LINE]
    lines.append(title or "Untitled task")
    lines.append("")
    if priority:
        lines.append(f"Priority: {priority}")
    if due_date:
        lines.append(f"Due: {due_date}")
    if priority or due_date:
        lines.append("")
    if notes:
        lines.append("Notes:")
        lines.extend(notes.splitlines())
    return lines


def print_task(printer_name, template_type, data, sender_name=None, visitor_id=None,
               device_label=None):
    """Send a nicely formatted receipt template to the given printer."""
    from escpos.printer import Win32Raw

    p = Win32Raw(printer_name)
    lines = build_receipt_lines(template_type, data, sender_name=sender_name)

    p.set(align="center", bold=True, width=2, height=2)
    p.textln(lines[0])
    p.set(align="center", bold=False, width=1, height=1)
    p.textln(datetime.now().strftime("%a %b %d, %Y  %I:%M %p"))
    if visitor_id:
        id_line = f"ID: {visitor_id}"
        if device_label:
            id_line += f"  ({device_label})"
        p.textln(id_line)
    p.textln("-" * CHARS_PER_LINE)

    p.set(align="left", bold=False, width=1, height=1)
    for line in lines[1:]:
        p.textln(line)

    p.textln("-" * CHARS_PER_LINE)
    p.set(align="left", bold=False, width=1, height=1)
    p.textln(f"From: {sender_name or 'Unknown'}")
    p.text("\n\n")
    p.cut()
    p.close()


@app.route("/login", methods=["GET", "POST"])
def login():
    record_visitor(get_visitor_id())
    error = None
    if request.method == "POST":
        submitted = request.form.get("password", "")
        user = find_user_by_password(submitted)
        if user:
            session["username"] = user["name"]
            session.permanent = True
            next_url = request.args.get("next") or url_for("index")
            return redirect(next_url)
        error = "Wrong password."
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def index():
    user = find_user_by_name(session["username"])
    used = get_usage_count(user["name"])
    remaining = max(0, user["daily_limit"] - used)
    return render_template(
        "index.html",
        username=user["name"],
        remaining=remaining,
        daily_limit=user["daily_limit"],
    )


@app.route("/api/printers")
@login_required
def api_printers():
    try:
        return jsonify({"printers": get_printer_names()})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/print", methods=["POST"])
@login_required
def print_route():
    data = request.get_json(force=True)

    printer_name = (data.get("printer") or "").strip()
    template_type = (data.get("template_type") or "task").strip().lower()
    title = (data.get("title") or "").strip()
    sender_name = (data.get("sender_name") or "").strip()

    if not printer_name:
        return jsonify({"error": "No printer selected."}), 400
    if template_type != "message" and not title:
        return jsonify({"error": "A title is required."}), 400

    if template_type == "grocery":
        if not (data.get("items") or "").strip():
            return jsonify({"error": "At least one grocery item is required."}), 400
    elif template_type == "message":
        message = (data.get("message") or "").strip()
        if not message:
            return jsonify({"error": "A message is required."}), 400
        if len(message) > 800:
            return jsonify({"error": "Message must be 800 characters or fewer."}), 400
        lines = [line for line in message.splitlines() if line.strip()]
        if len(lines) > 40:
            return jsonify({"error": "Message must be 40 lines or fewer."}), 400
    elif template_type == "recipe":
        if not (data.get("ingredients") or "").strip():
            return jsonify({"error": "Ingredients are required."}), 400
        if not (data.get("steps") or "").strip():
            return jsonify({"error": "Recipe steps are required."}), 400
    elif template_type == "chore":
        if not (data.get("items") or "").strip():
            return jsonify({"error": "At least one chore is required."}), 400

    user = find_user_by_name(session["username"])
    used = get_usage_count(user["name"])
    if used >= user["daily_limit"]:
        return jsonify({
            "error": f"Daily print limit reached ({user['daily_limit']}/day). Try again tomorrow."
        }), 429

    if sender_name and sender_name != user["name"]:
        resolved_sender_name = f"{sender_name} ({user['name']})"
    else:
        resolved_sender_name = user["name"]
    visitor_id = get_visitor_id()
    device_label = summarize_user_agent(request.headers.get("User-Agent", ""))

    try:
        print_task(printer_name, template_type, data, sender_name=resolved_sender_name,
                   visitor_id=visitor_id, device_label=device_label)
    except Exception as e:
        return jsonify({"error": f"Printing failed: {e}"}), 500

    record_visitor(visitor_id)
    new_count = increment_usage(user["name"])
    remaining = max(0, user["daily_limit"] - new_count)
    return jsonify({"ok": True, "remaining": remaining})


def print_startup_info():
    """Load users.json and print the name/password/limit list to the
    terminal, for easy copy-paste sharing. Called from app.py (dev server)
    and serve.py (Waitress) before the server starts accepting requests.
    Exits the process if users.json is missing.
    """
    try:
        users = load_users()
    except FileNotFoundError as e:
        print(f"\n*** {e} ***\n")
        raise SystemExit(1)

    print(f"Loaded {len(users)} user(s) from users.json:")
    for u in users:
        print(f"  {u['name']:<10} limit={u['daily_limit']}/day  password={u['password']}")
    print()


if __name__ == "__main__":
    print_startup_info()

    # host="0.0.0.0" makes this reachable from other devices on your WiFi,
    # not just from this computer.
    #
    # debug=False on purpose: Flask's debug mode includes an interactive
    # in-browser console that can run arbitrary code on this machine if it
    # ever hits an error page. That's fine on localhost-only, but not once
    # the app is reachable by other devices on your network.
    #
    # Note: this built-in Flask server is fine for local-only testing, but
    # prints a "do not use in production" warning. Since this app is meant
    # to be reachable outside the machine (Tailscale Funnel), run it via
    # `python serve.py` (Waitress) instead for anything other than quick
    # local testing.
    app.run(debug=False, host="0.0.0.0", port=5000)
