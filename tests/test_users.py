import pytest

import app as app_module


def test_find_user_by_password_matches(app_env):
    user = app_module.find_user_by_password("alicepw")

    assert user is not None
    assert user["name"] == "alice"


def test_find_user_by_password_wrong_password_returns_none(app_env):
    assert app_module.find_user_by_password("wrong-password") is None


def test_find_user_by_name_matches(app_env):
    user = app_module.find_user_by_name("bob")

    assert user is not None
    assert user["daily_limit"] == 5


def test_find_user_by_name_unknown_returns_none(app_env):
    assert app_module.find_user_by_name("nobody") is None


def test_load_users_missing_file_raises_friendly_error(tmp_path, monkeypatch):
    missing_path = tmp_path / "does-not-exist.json"
    monkeypatch.setattr(app_module, "USERS_PATH", str(missing_path))

    with pytest.raises(FileNotFoundError, match="users.json not found"):
        app_module.load_users()


def test_print_startup_info_exits_when_users_file_missing(tmp_path, monkeypatch, capsys):
    missing_path = tmp_path / "does-not-exist.json"
    monkeypatch.setattr(app_module, "USERS_PATH", str(missing_path))

    with pytest.raises(SystemExit):
        app_module.print_startup_info()
