"""
MEDUSA Live Control - Flask Blueprint

A composer for sending live commands to a running MEDUSA experiment
(the runner's await_command loop) via the device's /control/command API.
Can be mounted as a Blueprint in any Flask app.

Usage:
    from medusa_live_control import create_blueprint

    app = Flask(__name__)
    live_bp = create_blueprint()
    app.register_blueprint(live_bp, url_prefix='/live')
"""

__version__ = "0.1.0"

from .blueprint import create_blueprint

__all__ = ["create_blueprint", "__version__"]
