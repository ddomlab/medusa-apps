"""
Standalone Flask app for testing the MEDUSA Graph Editor blueprint.

Usage:
    python run_standalone.py

This creates a minimal Flask app with the graph editor mounted at /graph-editor
"""

from flask import Flask, redirect
from medusa_graph_editor import create_blueprint

app = Flask(__name__)
app.secret_key = 'dev-secret-key-change-in-production'

# Create and register the blueprint
# config_path: Path to your config.yaml (optional)
# definitions_path: Path to custom device_definitions.json (optional)
medusa_bp = create_blueprint(
    config_path='config.yaml',
    definitions_path=None  # Uses built-in defaults
)

app.register_blueprint(medusa_bp, url_prefix='/graph-editor')


@app.route('/')
def index():
    """Redirect root to the graph editor."""
    return redirect('/graph-editor/')


if __name__ == '__main__':
    print("Starting MEDUSA Graph Editor...")
    print("Open http://localhost:5000/graph-editor/ in your browser")
    app.run(debug=True, port=5000)
