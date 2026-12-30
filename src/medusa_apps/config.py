"""
Configuration shared by the MEDUSA apps.

The apps run either inside medusa-server, which passes them its own config
file, or on their own (see cli.py). Either way they reach the MEDUSA server only
over HTTP, at `server_url`.
"""

import os
from pathlib import Path
from urllib.parse import urlparse

import yaml

HOME_ENV_VAR = "MEDUSA_APPS_HOME"

# Schema file name in the data folder -> where the package keeps it.
_PACKAGES = Path(__file__).parent.parent
_PACKAGED_SCHEMAS = {
    "graph_editor.json": _PACKAGES / "medusa_graph_editor" / "schema.json",
    "yaml_editor.yaml": _PACKAGES / "medusa_yaml_editor" / "schema.yaml",
}


def eln_dialog():
    """HTML of the ELN dialog, which both editors put in their page."""
    return (Path(__file__).parent / "eln_dialog.html").read_text(encoding="utf-8")


def load_config(config_path):
    """Read the config file, filling in defaults. A missing file gives the defaults."""
    config = {"device_name": "Device", "home_url": "/"}
    if config_path and Path(config_path).exists():
        with open(config_path, "r") as f:
            config.update(yaml.safe_load(f) or {})
    # device_url is the old name of server_url. The pages still read it.
    config["server_url"] = config["device_url"] = config.get("server_url") or config.get("device_url")
    return config


def server_base_url(config_path):
    """scheme://host:port of the MEDUSA server, or None if not configured. Any path is ignored."""
    server_url = load_config(config_path)["server_url"]
    if not server_url:
        return None
    parsed = urlparse(server_url)
    return f"{parsed.scheme}://{parsed.netloc}"


def data_folder(config_path):
    """Folder for files the apps save (`apps_home`, then $MEDUSA_APPS_HOME), or None if not set."""
    folder = load_config(config_path).get("apps_home") or os.environ.get(HOME_ENV_VAR)
    return Path(folder).expanduser() if folder else None


def schema_save_path(config_path, name):
    """Where edits to a schema are saved: the data folder, or inside the package if there is none."""
    folder = data_folder(config_path)
    return folder / "schemas" / name if folder else _PACKAGED_SCHEMAS[name]


def schema_path(config_path, name):
    """The schema in use: the saved one, then one edited inside the package, then the default."""
    packaged = _PACKAGED_SCHEMAS[name]
    default = packaged.with_name(f"schema.default{packaged.suffix}")
    candidates = [schema_save_path(config_path, name), packaged, default]
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError(f"No {name} schema found. Looked for: {', '.join(map(str, candidates))}")


def save_schema(config_path, name, content):
    path = schema_save_path(config_path, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
