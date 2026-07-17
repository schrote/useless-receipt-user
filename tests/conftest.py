import json
import os
import sys

import pytest

# Make sure `import app` works regardless of the directory pytest is
# invoked from.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module  # noqa: E402


@pytest.fixture
def users_data():
    return [
        {"name": "alice", "password": "alicepw", "daily_limit": 2},
        {"name": "bob", "password": "bobpw", "daily_limit": 5},
    ]


@pytest.fixture
def app_env(tmp_path, monkeypatch, users_data):
    """Point the app at throwaway users.json / usage.json files for the
    duration of a test, so tests never touch the real files on disk.
    """
    users_path = tmp_path / "users.json"
    usage_path = tmp_path / "usage.json"
    users_path.write_text(json.dumps(users_data))

    monkeypatch.setattr(app_module, "USERS_PATH", str(users_path))
    monkeypatch.setattr(app_module, "USAGE_PATH", str(usage_path))

    return {"users_path": users_path, "usage_path": usage_path}


@pytest.fixture
def client(app_env):
    """A Flask test client wired up to the throwaway users.json/usage.json
    from app_env. Note: does NOT stub out print_task - tests that hit
    /print need to do that themselves (see tests/test_routes.py).
    """
    app_module.app.config.update(TESTING=True)
    with app_module.app.test_client() as test_client:
        yield test_client
