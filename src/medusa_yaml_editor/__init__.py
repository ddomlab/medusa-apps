"""
MEDUSA YAML Editor - Flask Blueprint

A visual editor for composing MEDUSA experiment YAML files.
Can be mounted as a Blueprint in any Flask app.

Usage:
    from medusa_yaml_editor import create_blueprint

    app = Flask(__name__)
    yaml_bp = create_blueprint()
    app.register_blueprint(yaml_bp, url_prefix='/yaml-editor')
"""

__version__ = "0.1.0"

from .blueprint import create_blueprint

__all__ = ["create_blueprint", "__version__"]
