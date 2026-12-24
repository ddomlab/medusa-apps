"""
MEDUSA Live Control Blueprint

Provides a Flask Blueprint for composing and sending live commands to a
running experiment. Actions are defined by the yaml editor's schema.yaml
(single source of truth for action types); commands are relayed to the
device's /control/command endpoint, which appends them to the command file
polled by the runner's await_command loop.
"""

from flask import Blueprint, render_template, request, jsonify
import json
from pathlib import Path
from urllib.parse import urlparse
import requests
import yaml


def _load_config(config_path):
    config = {
        "device_url": None,
        "device_name": "Device",
        "home_url": "/",
        # yaml_file passed to /control/start when launching a live-only
        # session (a program that just enters await_command).
        "live_control_yaml": "../config/live_control.yaml",
    }
    if config_path and Path(config_path).exists():
        with open(config_path, "r") as f:
            file_config = yaml.safe_load(f) or {}
            config.update(file_config)
    return config


def _get_device_base_url(config_path):
    """Extract base URL (scheme://host:port) from device_url in config."""
    device_url = _load_config(config_path).get("device_url")
    if not device_url:
        return None
    parsed = urlparse(device_url)
    return f"{parsed.scheme}://{parsed.netloc}"


def _proxy(base_url, method, path, **kwargs):
    """Relay a request to the device /control API, passing status through."""
    try:
        response = requests.request(method, f"{base_url}{path}", timeout=10, **kwargs)
        try:
            return jsonify(response.json()), response.status_code
        except ValueError:
            return jsonify(
                {
                    "error": f"Device returned status {response.status_code}",
                    "response": response.text[:500] if response.text else None,
                }
            ), response.status_code
    except requests.Timeout:
        return jsonify({"error": "Request timed out"}), 504
    except requests.ConnectionError:
        return jsonify({"error": f"Could not connect to device {base_url}"}), 503
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def create_blueprint(config_path=None):
    """
    Create and configure the MEDUSA Live Control blueprint.

    Args:
        config_path: Path to config.yaml file (optional)

    Returns:
        Flask Blueprint
    """

    bp = Blueprint(
        "medusa_live_control",
        __name__,
        template_folder="templates",
        static_folder="static",
        static_url_path="/live-control-static",
    )

    bp.config_path = config_path

    # Action definitions come from the yaml editor's schema — one source of truth.
    _schema_path = Path(__file__).parent.parent / "medusa_yaml_editor" / "schema.yaml"

    def _load_schema_json():
        with open(_schema_path) as f:
            return json.dumps(yaml.safe_load(f))

    @bp.route("/")
    def index():
        """Main live control interface."""
        config = _load_config(bp.config_path)
        return render_template("medusa_live_control.html", schema_json=_load_schema_json(), config=config)

    @bp.route("/api/config")
    def get_config():
        """Return current configuration (for client-side use)."""
        config = _load_config(bp.config_path)
        return jsonify(
            {
                "device_url": config.get("device_url"),
                "device_name": config.get("device_name", "Device"),
                "home_url": config.get("home_url", "/"),
            }
        )

    @bp.route("/api/status")
    def status():
        """Relay the device's experiment status."""
        base_url = _get_device_base_url(bp.config_path)
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        return _proxy(base_url, "GET", "/control/status")

    @bp.route("/api/graph")
    def graph():
        """Relay the vessel node names from the device's in-use machine graph."""
        base_url = _get_device_base_url(bp.config_path)
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        return _proxy(base_url, "GET", "/control/graph")

    @bp.route("/api/graph_files")
    def graph_files():
        """List machine graph files available on the device, for picking a graph_override."""
        base_url = _get_device_base_url(bp.config_path)
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        return _proxy(base_url, "GET", "/api/files/graphs", params={"pattern": "*.json"})

    @bp.route("/api/start", methods=["POST"])
    def start():
        """Launch the live-only session (a program that just enters await_command)."""
        base_url = _get_device_base_url(bp.config_path)
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        data = request.get_json(silent=True) or {}
        config = _load_config(bp.config_path)
        payload = {
            "yaml_file": config.get("live_control_yaml", "../config/live_control.yaml"),
            "graph_override": data.get("graph_override", ""),
        }
        return _proxy(base_url, "POST", "/control/start", json=payload)

    @bp.route("/api/command", methods=["GET", "POST"])
    def command():
        """Relay live commands to / from the device's command file."""
        base_url = _get_device_base_url(bp.config_path)
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        if request.method == "GET":
            return _proxy(base_url, "GET", "/control/command")
        data = request.get_json(silent=True)
        if data is None:
            return jsonify({"error": "JSON body required"}), 400
        return _proxy(base_url, "POST", "/control/command", json=data)

    return bp
