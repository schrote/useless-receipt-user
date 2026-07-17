import app as app_module


def stub_print_task(monkeypatch):
    """Replace app.print_task with a recording stub so tests never try to
    talk to a real (or Windows-only) printer.
    """
    calls = []

    def fake_print_task(printer_name, template_type, data, sender_name=None,
                        visitor_id=None, device_label=None):
        calls.append(
            {
                "printer_name": printer_name,
                "template_type": template_type,
                "data": data,
                "sender_name": sender_name,
                "visitor_id": visitor_id,
                "device_label": device_label,
            }
        )

    monkeypatch.setattr(app_module, "print_task", fake_print_task)
    return calls


def login(client, password="alicepw"):
    return client.post("/login", data={"password": password})


# --- auth -------------------------------------------------------------

def test_index_redirects_to_login_when_not_authenticated(client):
    resp = client.get("/")

    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_login_with_correct_password_sets_session_and_redirects(client):
    resp = login(client)

    assert resp.status_code == 302
    with client.session_transaction() as sess:
        assert sess["username"] == "alice"


def test_login_with_wrong_password_shows_error_and_no_session(client):
    resp = client.post("/login", data={"password": "not-a-real-password"})

    assert resp.status_code == 200
    assert b"Wrong password" in resp.data
    with client.session_transaction() as sess:
        assert "username" not in sess


def test_index_after_login_shows_username(client):
    login(client)
    resp = client.get("/")

    assert resp.status_code == 200
    assert b"alice" in resp.data


def test_logout_clears_session(client):
    login(client)
    client.get("/logout")

    with client.session_transaction() as sess:
        assert "username" not in sess

    resp = client.get("/")
    assert resp.status_code == 302  # back to being logged out


# --- /print validation --------------------------------------------------

def test_print_redirects_when_not_logged_in(client):
    resp = client.post("/print", json={"printer": "Fake", "title": "x"})

    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_print_requires_a_printer(client):
    login(client)
    resp = client.post("/print", json={"title": "Task"})

    assert resp.status_code == 400
    assert "printer" in resp.get_json()["error"].lower()


def test_print_requires_title_for_task_template(client):
    login(client)
    resp = client.post("/print", json={"printer": "Fake"})

    assert resp.status_code == 400
    assert "title" in resp.get_json()["error"].lower()


def test_print_message_does_not_require_a_title(client, monkeypatch):
    calls = stub_print_task(monkeypatch)
    login(client)

    resp = client.post(
        "/print", json={"printer": "Fake", "template_type": "message", "message": "hi"}
    )

    assert resp.status_code == 200
    assert len(calls) == 1


def test_print_message_rejects_messages_over_800_characters(client, monkeypatch):
    calls = stub_print_task(monkeypatch)
    login(client)

    resp = client.post(
        "/print",
        json={"printer": "Fake", "template_type": "message", "message": "a" * 801},
    )

    assert resp.status_code == 400
    assert "800" in resp.get_json()["error"]
    assert len(calls) == 0


def test_print_message_rejects_messages_over_40_lines(client, monkeypatch):
    calls = stub_print_task(monkeypatch)
    login(client)

    resp = client.post(
        "/print",
        json={"printer": "Fake", "template_type": "message", "message": "\n".join(["line"] * 41)},
    )

    assert resp.status_code == 400
    assert "40" in resp.get_json()["error"]
    assert len(calls) == 0


def test_print_grocery_requires_items(client):
    login(client)
    resp = client.post(
        "/print", json={"printer": "Fake", "template_type": "grocery", "title": "List"}
    )

    assert resp.status_code == 400
    assert "item" in resp.get_json()["error"].lower()


def test_print_recipe_requires_ingredients_and_steps(client):
    login(client)
    resp = client.post(
        "/print", json={"printer": "Fake", "template_type": "recipe", "title": "Pasta"}
    )

    assert resp.status_code == 400
    assert "ingredient" in resp.get_json()["error"].lower()


def test_print_chore_requires_items(client):
    login(client)
    resp = client.post(
        "/print", json={"printer": "Fake", "template_type": "chore", "title": "Chores"}
    )

    assert resp.status_code == 400
    assert "chore" in resp.get_json()["error"].lower()


# --- /print success + usage limits --------------------------------------

def test_successful_print_calls_print_task_and_decrements_remaining(client, monkeypatch):
    calls = stub_print_task(monkeypatch)
    login(client)

    resp = client.post("/print", json={"printer": "Fake", "title": "Buy milk"})
    body = resp.get_json()

    assert resp.status_code == 200
    assert body["ok"] is True
    assert body["remaining"] == 1  # alice's daily_limit is 2, one used
    assert len(calls) == 1
    assert calls[0]["printer_name"] == "Fake"
    assert calls[0]["sender_name"] == "alice"
    assert calls[0]["template_type"] == "task"


def test_print_uses_custom_sender_name_when_provided(client, monkeypatch):
    calls = stub_print_task(monkeypatch)
    login(client)

    resp = client.post(
        "/print",
        json={"printer": "Fake", "title": "Buy milk", "sender_name": "Bob"},
    )

    assert resp.status_code == 200
    assert len(calls) == 1
    assert calls[0]["sender_name"] == "Bob"


def test_print_blocked_once_daily_limit_reached(client, monkeypatch):
    stub_print_task(monkeypatch)
    login(client)  # alice, daily_limit = 2

    for _ in range(2):
        resp = client.post("/print", json={"printer": "Fake", "title": "Task"})
        assert resp.status_code == 200

    resp = client.post("/print", json={"printer": "Fake", "title": "Task"})

    assert resp.status_code == 429
    assert "limit" in resp.get_json()["error"].lower()


def test_different_users_have_independent_limits(client, monkeypatch):
    stub_print_task(monkeypatch)

    login(client, password="alicepw")
    client.post("/print", json={"printer": "Fake", "title": "Task"})
    client.post("/print", json={"printer": "Fake", "title": "Task"})
    # alice (limit 2) is now maxed out
    assert client.post("/print", json={"printer": "Fake", "title": "Task"}).status_code == 429

    client.get("/logout")
    login(client, password="bobpw")
    # bob (limit 5) should be unaffected by alice's usage
    resp = client.post("/print", json={"printer": "Fake", "title": "Task"})
    assert resp.status_code == 200
    assert resp.get_json()["remaining"] == 4


def test_print_failure_returns_500_and_does_not_burn_a_usage_credit(client, monkeypatch):
    def failing_print_task(*args, **kwargs):
        raise RuntimeError("printer offline")

    monkeypatch.setattr(app_module, "print_task", failing_print_task)
    login(client)

    resp = client.post("/print", json={"printer": "Fake", "title": "Task"})

    assert resp.status_code == 500
    assert "printer offline" in resp.get_json()["error"]
    assert app_module.get_usage_count("alice") == 0
