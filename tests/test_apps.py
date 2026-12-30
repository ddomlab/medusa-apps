"""The apps on their own, against a stand-in for medusa-server on another port."""

import json
import sys
import threading

import pytest
import yaml
from flask import Flask, jsonify, request
from werkzeug.serving import make_server

from medusa_apps import cli, config


@pytest.fixture
def schemas(tmp_path, monkeypatch):
    """Packaged default schemas; the real ones are not in the repository."""
    packaged = {}
    for name, text in (("graph_editor.json", '{"Pump": {}}'), ("yaml_editor.yaml", "actions: {}\n")):
        folder = tmp_path / "package" / name.split(".")[0]
        folder.mkdir(parents=True)
        packaged[name] = folder / f"schema.{name.split('.')[1]}"
        packaged[name].with_name(f"schema.default.{name.split('.')[1]}").write_text(text)
    monkeypatch.setattr(config, "_PACKAGED_SCHEMAS", packaged)
    return packaged


@pytest.fixture
def medusa_server():
    """Records what the apps ask the server for."""
    app = Flask("medusa-server")
    app.requests = []

    @app.route("/<path:path>", methods=["GET", "PUT", "POST", "DELETE"])
    def anything(path):
        app.requests.append((request.method, f"/{path}", request.get_json(silent=True)))
        return jsonify({"files": ["a.json"]})

    http = make_server("127.0.0.1", 0, app, threaded=True)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    app.url = f"http://127.0.0.1:{http.server_port}"
    yield app
    http.shutdown()


@pytest.fixture
def home(tmp_path, monkeypatch, medusa_server):
    folder = tmp_path / "apps-data"
    folder.mkdir()
    (folder / "config.yml").write_text(
        yaml.safe_dump({"server_url": medusa_server.url, "home_url": "http://home/"})
    )
    monkeypatch.setenv("MEDUSA_APPS_HOME", str(folder))
    return folder


@pytest.fixture
def client(home, schemas):
    return cli.create_app().test_client()


@pytest.mark.parametrize("path", ["/graph/", "/program/", "/live/"])
def test_pages_link_to_the_server(client, path):
    page = client.get(path)
    assert page.status_code == 200
    assert 'href="http://home/"' in page.text


def test_requests_reach_the_server(client, medusa_server):
    assert client.get("/files/list/graphs").json == {"files": ["a.json"]}
    client.post("/files/save", json={"filepath": "graphs/a.json", "content": {"x": 1}})
    client.post("/live/api/start", json={"graph_override": "a.json"})
    assert medusa_server.requests == [
        ("GET", "/api/files/graphs", None),
        ("PUT", "/api/files/graphs/a.json", {"x": 1}),
        ("POST", "/control/start", {"live_session": True, "graph_override": "a.json"}),
    ]


def test_eln_requests_reach_the_server(client, medusa_server):
    assert client.get("/eln/experiments?q=x").json == {"files": ["a.json"]}
    client.post("/eln/experiments/7/import?want=graph")
    client.post("/eln/experiments/7/uploads", json={"files": []})
    assert medusa_server.requests == [
        ("GET", "/eln/experiments", None),
        ("POST", "/eln/experiments/7/import", None),
        ("POST", "/eln/experiments/7/uploads", {"files": []}),
    ]
    assert client.post("/eln/experiments/7/delete").status_code == 404


@pytest.mark.parametrize("path", ["/graph/", "/program/"])
def test_editors_have_the_eln_dialog(client, path):
    page = client.get(path).text
    assert 'id="eln-btn"' in page and 'id="eln-modal"' in page


@pytest.mark.parametrize(
    "page, name, content",
    [("graph", "graph_editor.json", '{"Valve": {}}'), ("program", "yaml_editor.yaml", "actions: {new: 1}\n")],
)
def test_schema_edits_go_to_the_data_folder(client, home, schemas, page, name, content):
    assert client.put(f"/{page}/api/schema", json={"content": content}).status_code == 200
    saved = home / "schemas" / name
    assert saved.read_text() == content
    assert client.get(f"/{page}/api/schema").json == {"content": content, "path": str(saved)}
    assert not schemas[name].exists()


def test_live_control_uses_the_edited_schema(client):
    client.put("/program/api/schema", json={"content": "actions: {my_new_action: 1}\n"})
    assert "my_new_action" in client.get("/live/").text


def test_without_a_data_folder_edits_stay_in_the_package(tmp_path, monkeypatch, schemas):
    monkeypatch.delenv("MEDUSA_APPS_HOME", raising=False)
    client = cli.create_app(tmp_path / "none.yml").test_client()
    client.put("/graph/api/schema", json={"content": '{"Valve": {}}'})
    assert json.loads(schemas["graph_editor.json"].read_text()) == {"Valve": {}}
    # An edit made there before the data folder existed is still used until saved again.
    monkeypatch.setenv("MEDUSA_APPS_HOME", str(tmp_path / "new"))
    assert client.get("/graph/api/device-definitions").json == {"Valve": {}}


@pytest.mark.parametrize("key", ["server_url", "device_url"])
def test_server_address(tmp_path, key):
    path = tmp_path / "config.yml"
    path.write_text(f"{key}: http://lab:5000//graph\n")
    assert config.server_base_url(path) == "http://lab:5000"
    assert config.load_config(path)["device_url"] == "http://lab:5000//graph"


def test_command_needs_a_server_address(tmp_path, monkeypatch, capsys):
    path = tmp_path / "config.yml"
    path.write_text("device_name: x\n")
    monkeypatch.setattr(sys, "argv", ["medusa-apps", "--config", str(path)])
    with pytest.raises(SystemExit):
        cli.main()
    assert "server_url is not set" in capsys.readouterr().err
