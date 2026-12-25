"""
MEDUSA Live Control Blueprint

Provides a Flask Blueprint for composing and sending live commands to a
running experiment. Actions are defined by the yaml editor's schema
(single source of truth for action types); commands are relayed to the
device's /control/command endpoint, which appends them to the command file
polled by the runner's await_command loop.
"""

from flask import Blueprint, render_template, request, jsonify
import json
import requests
import yaml

from medusa_apps.config import load_config, schema_path, server_base_url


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
    def _load_schema_json():
        return json.dumps(yaml.safe_load(schema_path(config_path, "yaml_editor.yaml").read_text()))

    @bp.route("/")
    def index():
        """Main live control interface."""
        config = load_config(bp.config_path)
        return render_template("medusa_live_control.html", schema_json=_load_schema_json(), config=config)

    @bp.route("/api/config")
    def get_config():
        """Return current configuration (for client-side use)."""
        config = load_config(bp.config_path)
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
        base_url = server_base_url(bp.config_path)
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        return _proxy(base_url, "GET", "/control/status")

    @bp.route("/api/graph")
    def graph():
        """Relay the vessel node names from the device's in-use machine graph."""
        base_url = server_base_url(bp.config_path)
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        return _proxy(base_url, "GET", "/control/graph")

    @bp.route("/api/graph_files")
    def graph_files():
        """List machine graph files available on the device, for picking a graph_override."""
        base_url = server_base_url(bp.config_path)
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        return _proxy(base_url, "GET", "/api/files/graphs", params={"pattern": "*.json"})

    @bp.route("/api/start", methods=["POST"])
    def start():
        """Launch the live-only session (a program that just enters await_command)."""
        base_url = server_base_url(bp.config_path)
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        data = request.get_json(silent=True) or {}
        payload = {
            "live_session": True,  # the server knows which program that is
            "graph_override": data.get("graph_override", ""),
        }
        return _proxy(base_url, "POST", "/control/start", json=payload)

    @bp.route("/api/command", methods=["GET", "POST"])
    def command():
        """Relay live commands to / from the device's command file."""
        base_url = server_base_url(bp.config_path)
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        if request.method == "GET":
            return _proxy(base_url, "GET", "/control/command")
        data = request.get_json(silent=True)
        if data is None:
            return jsonify({"error": "JSON body required"}), 400
        return _proxy(base_url, "POST", "/control/command", json=data)

    return bp
