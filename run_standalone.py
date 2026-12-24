"""
Standalone Flask app for testing the MEDUSA Graph Editor blueprint.

Usage:
    python run_standalone.py

This creates a minimal Flask app with the graph editor mounted at /graph-editor
"""

from flask import Flask, redirect
from medusa_graph_editor import create_blueprint
from medusa_yaml_editor import create_blueprint as create_yaml_blueprint
from medusa_file_management import create_blueprint as create_files_blueprint
from medusa_live_control import create_blueprint as create_live_blueprint

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-in-production"

# Graph editor
graph_bp = create_blueprint(
    config_path="config.yaml",
    definitions_path=None,  # Uses built-in defaults
)
app.register_blueprint(graph_bp, url_prefix="/graph-editor")
# YAML editor
yaml_bp = create_yaml_blueprint(config_path="config.yaml")
app.register_blueprint(yaml_bp, url_prefix="/yaml-editor")

# Shared file management (proxies to MEDUSA device)
files_bp = create_files_blueprint(config_path="config.yaml")
app.register_blueprint(files_bp, url_prefix="/files")

# Live control (proxies /control commands to MEDUSA device)
live_bp = create_live_blueprint(config_path="config.yaml")
app.register_blueprint(live_bp, url_prefix="/live-control")


@app.route("/")
def index():
    """Redirect root to the graph editor."""
    return redirect("/graph-editor/")


if __name__ == "__main__":
    print("Starting MEDUSA editors...")
    print("  Graph editor: http://localhost:5000/graph-editor/")
    print("  YAML editor:  http://localhost:5000/yaml-editor/")
    print("  Live control: http://localhost:5000/live-control/")
    app.run(debug=True, port=5000)
