"""
MEDUSA YAML Editor Blueprint

Provides a Flask Blueprint for the experiment YAML editor interface.
"""

from flask import Blueprint, render_template, request, jsonify, send_file
import tempfile
import os
import json
import yaml

from medusa_apps.config import eln_dialog, load_config, save_schema, schema_path

SCHEMA = "yaml_editor.yaml"


def create_blueprint(config_path=None):
    """
    Create and configure the MEDUSA YAML Editor blueprint.

    Args:
        config_path: Path to config.yaml file (optional)

    Returns:
        Flask Blueprint
    """

    bp = Blueprint(
        "medusa_yaml_editor",
        __name__,
        template_folder="templates",
        static_folder="static",
        static_url_path="/yaml-editor-static",
    )

    bp.config_path = config_path

    def _load_schema_json():
        return json.dumps(yaml.safe_load(schema_path(config_path, SCHEMA).read_text()))

    @bp.route("/")
    def index():
        """Main YAML editor interface."""
        config = load_config(bp.config_path)
        return render_template(
            "medusa_yaml_editor.html",
            schema_json=_load_schema_json(),
            config=config,
            eln_dialog=eln_dialog(),
        )

    @bp.route("/api/schema", methods=["GET", "PUT"])
    def schema():
        """Read or overwrite the editor schema (raw YAML text)."""
        if request.method == "GET":
            path = schema_path(config_path, SCHEMA)
            return jsonify({"content": path.read_text(), "path": str(path)})

        data = request.get_json()
        if not data or "content" not in data:
            return jsonify({"error": "No schema content provided"}), 400
        try:
            parsed = yaml.safe_load(data["content"])
        except yaml.YAMLError as e:
            return jsonify({"error": f"Invalid YAML: {e}"}), 400
        if not isinstance(parsed, dict):
            return jsonify({"error": "Schema must be a YAML mapping"}), 400
        save_schema(config_path, SCHEMA, data["content"])
        return jsonify({"ok": True})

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

    @bp.route("/api/export", methods=["POST"])
    def export_yaml():
        """Accept YAML text and return it as a downloadable file."""
        data = request.get_json()
        if not data or "yaml" not in data:
            return jsonify({"error": "No YAML content provided"}), 400

        filename = data.get("filename", "experiment.yaml")
        yaml_text = data["yaml"]

        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write(yaml_text)
            temp_path = f.name

        try:
            return send_file(temp_path, mimetype="text/yaml", as_attachment=True, download_name=filename)
        finally:
            try:
                os.unlink(temp_path)
            except OSError:
                pass

    return bp
