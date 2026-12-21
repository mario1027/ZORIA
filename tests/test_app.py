"""La aplicación arranca y sirve todas sus páginas, sin hardware conectado."""
import json
import os
import subprocess
import sys

import pytest


@pytest.fixture(scope="module")
def client():
    from zoria.app import app

    return app.server.test_client()


@pytest.mark.parametrize(
    "path", ["/", "/calibration", "/simulator", "/config", "/documentacion", "/about"]
)
def test_page_is_served(client, path):
    assert client.get(path).status_code == 200


def test_layout_and_callbacks_are_registered(client):
    assert client.get("/_dash-layout").status_code == 200
    assert len(json.loads(client.get("/_dash-dependencies").data)) > 20


@pytest.mark.parametrize("asset", ["css/zz-theme-fixes.css", "js/i18n_client.js", "logo.png"])
def test_assets_are_served(client, asset):
    assert client.get(f"/assets/{asset}").status_code == 200


def test_production_defaults(monkeypatch):
    from zoria.app import get_app_config

    for name in ("ZORIA_DEBUG", "ZORIA_HOST", "PORT", "SECRET_KEY", "FLASK_SECRET_KEY"):
        monkeypatch.delenv(name, raising=False)
    config = get_app_config()
    assert config["debug"] is False
    assert config["host"] == "localhost"
    assert config["port"] == 8050
    assert config["secret_key"] != get_app_config()["secret_key"]


def test_secret_key_from_environment(monkeypatch):
    from zoria.app import get_app_config

    monkeypatch.setenv("SECRET_KEY", "from-env")
    assert get_app_config()["secret_key"] == "from-env"


def _callback_ids(seed):
    code = (
        "import json; from zoria.app import app; "
        "r = app.server.test_client().get('/_dash-dependencies'); "
        "print('IDS' + json.dumps(sorted(c['output'] for c in json.loads(r.data))))"
    )
    out = subprocess.run(
        [sys.executable, "-c", code],
        env={**os.environ, "PYTHONHASHSEED": seed},
        capture_output=True, text=True, check=True,
    ).stdout
    return json.loads(out.split("IDS", 1)[1])


def test_callback_ids_survive_a_restart():
    """Si cambian, las pestañas abiertas provocan KeyError al reiniciar ZORIA."""
    assert _callback_ids("1") == _callback_ids("2")


def test_outdated_browser_tab_does_not_raise(client):
    client.get("/_dash-dependencies")
    body = {
        "output": "old-id.data",
        "outputs": {"id": "old-id", "property": "data"},
        "inputs": [], "state": [], "changedPropIds": [],
    }
    assert client.post("/_dash-update-component", json=body).status_code == 204
