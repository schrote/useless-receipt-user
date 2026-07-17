import json
from datetime import datetime, timedelta

import app as app_module


def test_get_usage_count_defaults_to_zero_for_unknown_user(app_env):
    assert app_module.get_usage_count("alice") == 0


def test_increment_usage_increments_and_persists(app_env):
    assert app_module.increment_usage("alice") == 1
    assert app_module.increment_usage("alice") == 2

    assert app_module.get_usage_count("alice") == 2


def test_increment_usage_tracks_users_independently(app_env):
    app_module.increment_usage("alice")
    app_module.increment_usage("bob")
    app_module.increment_usage("bob")

    assert app_module.get_usage_count("alice") == 1
    assert app_module.get_usage_count("bob") == 2


def test_usage_resets_on_a_new_day(app_env):
    usage_path = app_env["usage_path"]
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    usage_path.write_text(json.dumps({"alice": {"date": yesterday, "count": 9}}))

    # Stale count from yesterday should read as 0 today...
    assert app_module.get_usage_count("alice") == 0
    # ...and incrementing today should start over at 1, not 10.
    assert app_module.increment_usage("alice") == 1


def test_load_usage_returns_empty_dict_when_file_missing(app_env):
    assert app_module.load_usage() == {}


def test_save_usage_writes_valid_json(app_env):
    app_module.save_usage({"alice": {"date": "2026-01-01", "count": 3}})

    on_disk = json.loads(app_env["usage_path"].read_text())
    assert on_disk == {"alice": {"date": "2026-01-01", "count": 3}}
