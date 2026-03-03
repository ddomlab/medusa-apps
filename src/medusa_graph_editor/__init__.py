"""
MEDUSA Graph Editor - Flask Blueprint

A visual editor for configuring the MEDUSA automated chemistry platform.
Can be installed as a pip package and mounted as a Blueprint in any Flask app.

Usage:
    from medusa_graph_editor import create_blueprint
    
    app = Flask(__name__)
    medusa_bp = create_blueprint(config_path='config.yaml')
    app.register_blueprint(medusa_bp, url_prefix='/graph-editor')
"""

__version__ = "0.1.0"

from .blueprint import create_blueprint

__all__ = ['create_blueprint', '__version__']
