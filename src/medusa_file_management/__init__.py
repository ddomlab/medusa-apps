"""
MEDUSA File Management - Flask Blueprint

API tools to access and manage files on the MEDUSA platform. Provides endpoints for listing, uploading, downloading, and deleting files. Can be installed as a pip package and mounted as a Blueprint in any Flask app.

Usage:
    from medusa_file_management import create_blueprint
    
    app = Flask(__name__)
    medusa_bp = create_blueprint(config_path='config.yaml')
    app.register_blueprint(medusa_bp, url_prefix='/files/')
"""

__version__ = "0.1.0"

from .blueprint import create_blueprint

__all__ = ['create_blueprint', '__version__']
