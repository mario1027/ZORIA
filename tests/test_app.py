"""La aplicación arranca y sirve todas sus páginas, sin hardware conectado."""
import json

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
