"""
`medusa-apps`: serve the editors and live control on their own, on the same
device as medusa-server or on another one.
"""

import argparse
import os
from pathlib import Path

from flask import Flask, redirect

from medusa_eln import create_blueprint as create_eln_blueprint
from medusa_file_management import create_blueprint as create_files_blueprint
from medusa_graph_editor import create_blueprint as create_graph_blueprint
from medusa_live_control import create_blueprint as create_live_blueprint
from medusa_yaml_editor import create_blueprint as create_yaml_blueprint

from .config import HOME_ENV_VAR, load_config, server_base_url

DEFAULT_PORT = 5002  # medusa-server uses 5000, and 5001 for its test server


def find_config():
    """$MEDUSA_APPS_HOME/config.yml, or config.yaml in the current folder."""
    home = os.environ.get(HOME_ENV_VAR)
    path = Path(home).expanduser() / "config.yml" if home else None
    return path if path and path.exists() else Path("config.yaml")


def create_app(config_path=None):
    """The apps at the same addresses they have inside medusa-server."""
    config_path = config_path or find_config()
    app = Flask(__name__)
    app.register_blueprint(create_graph_blueprint(config_path=config_path), url_prefix="/graph")
    app.register_blueprint(create_yaml_blueprint(config_path=config_path), url_prefix="/program")
    app.register_blueprint(create_live_blueprint(config_path=config_path), url_prefix="/live")
    app.register_blueprint(create_files_blueprint(config_path=config_path), url_prefix="/files")
    app.register_blueprint(create_eln_blueprint(config_path=config_path), url_prefix="/eln")

    @app.route("/")
    def index():
        return redirect("/graph/")

    return app


def serve(app, host, port):
    try:
        from gunicorn.app.base import BaseApplication
    except ImportError:  # gunicorn does not run on Windows
        app.run(host=host, port=port, threaded=True)
        return

    class Server(BaseApplication):
        def load_config(self):
            self.cfg.set("bind", f"[{host}]:{port}" if ":" in host else f"{host}:{port}")
            self.cfg.set("threads", 8)

        def load(self):
            return app

    Server().run()


def main():
    parser = argparse.ArgumentParser(description="Serve the MEDUSA editors and live control.")
    parser.add_argument(
        "--config", type=Path, help=f"config file (default: ${HOME_ENV_VAR}/config.yml, then ./config.yaml)"
    )
    parser.add_argument("--host", help="address to listen on (default: `host` in the config, or 127.0.0.1)")
    parser.add_argument("--port", type=int, help=f"default: `port` in the config, or {DEFAULT_PORT}")
    args = parser.parse_args()

    config_path = (args.config or find_config()).expanduser()
    if not config_path.exists():
        parser.error(f"config file not found: {config_path} (see config.yaml.example)")
    if not server_base_url(config_path):
        parser.error(f"server_url is not set in {config_path}")
    config = load_config(config_path)
    host = args.host or config.get("host", "127.0.0.1")
    port = args.port or config.get("port", DEFAULT_PORT)
    print(f"MEDUSA apps on http://{host}:{port}, using the server at {server_base_url(config_path)}")
    serve(create_app(config_path), host, port)


if __name__ == "__main__":
    main()
