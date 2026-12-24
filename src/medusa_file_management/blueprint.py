"""
MEDUSA File Management Blueprint

Provides a Flask Blueprint for accessing and managing files on the MEDUSA platform.
Shared by medusa_graph_editor and medusa_yaml_editor.
"""

from flask import Blueprint, request, jsonify
import requests
from urllib.parse import urlparse
from pathlib import Path
import yaml


def _load_config(config_path):
    config = {"device_url": None}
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


def create_blueprint(config_path=None):
    """
    Create the MEDUSA File Management blueprint.

    Args:
        config_path: Path to config.yaml containing device_url.

    Routes (all relative to the registered url_prefix):
        GET  /directories            — list available directories on device
        GET  /list/<directory>       — list files in a directory
        GET  /get/<filepath> pro        — fetch a file as JSON
        POST /save                   — save JSON content to a file path
        POST /delete                 — delete a file
    """
    bp = Blueprint("medusa_file_management", __name__)
    bp.config_path = config_path

    @bp.route("/health", methods=["GET"])
    def health():
        """Simple liveness check — confirms the blueprint is registered."""
        base_url = _get_device_base_url(bp.config_path)
        return jsonify(
            {
                "status": "ok",
                "device_url_configured": base_url is not None,
                "device_base_url": base_url,
            }
        )

    @bp.route("/directories", methods=["GET"])
    def list_directories():
        # return jsonify({"error": "Not implemented yet"}), 501
        """List available directories on the device."""
        base_url = _get_device_base_url(bp.config_path)
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        try:
            response = requests.get(f"{base_url}/api/files", timeout=10)
            if response.status_code == 200:
                return jsonify(response.json())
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

    @bp.route("/list/<path:directory>", methods=["GET"])
    @bp.route("/list/", methods=["GET"], defaults={"directory": ""})
    def list_files(directory):
        """List files in a directory on the device."""
        base_url = _get_device_base_url(bp.config_path)
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        pattern = request.args.get("pattern", "*.json")
        recursive = request.args.get("recursive", "false")
        try:
            url = f"{base_url}/api/files/{directory}" if directory else f"{base_url}/api/files"
            response = requests.get(url, params={"pattern": pattern, "recursive": recursive}, timeout=10)
            if response.status_code == 200:
                return jsonify(response.json())
            return jsonify(
                {
                    "error": f"Device returned status {response.status_code}",
                    "response": response.text[:500] if response.text else None,
                }
            ), response.status_code
        except requests.Timeout:
            return jsonify({"error": "Request timed out"}), 504
        except requests.ConnectionError:
            return jsonify({"error": "Could not connect to device"}), 503
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @bp.route("/get/<path:filepath>", methods=["GET"])
    def get_file(filepath):
        """Fetch a file from the device as JSON."""
        base_url = _get_device_base_url(bp.config_path)
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        try:
            response = requests.get(f"{base_url}/api/files/{filepath}", timeout=10)
            if response.status_code == 200:
                if filepath.endswith((".yaml", ".yml")):
                    try:
                        content = yaml.safe_load(response.text)
                        return jsonify({"content": content})
                    except yaml.YAMLError as e:
                        return jsonify({"error": f"Invalid YAML: {e}"}), 400
                content_type = response.headers.get("Content-Type", "")
                if "application/json" in content_type:
                    return jsonify({"content": response.json()})
                return response.text, 200, {"Content-Type": content_type}
            return jsonify(
                {
                    "error": f"Device returned status {response.status_code}",
                    "response": response.text[:500] if response.text else None,
                }
            ), response.status_code
        except requests.Timeout:
            return jsonify({"error": "Request timed out"}), 504
        except requests.ConnectionError:
            return jsonify({"error": "Could not connect to device"}), 503
        except Exception as e:
            return jsonify({"error": str(e), "request": f"{base_url}/api/files/{filepath}"}), 500

    @bp.route("/save", methods=["POST"])
    def save_file():
        """Save content to a file path on the device. YAML files are written as YAML text; others as JSON."""
        base_url = _get_device_base_url(bp.config_path)
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        data = request.get_json()
        if not data or "filepath" not in data or "content" not in data:
            return jsonify({"error": "filepath and content required"}), 400
        try:
            filepath = data["filepath"]
            if filepath.endswith((".yaml", ".yml")):
                body = yaml.dump(data["content"], sort_keys=False)
                kwargs = {"data": body, "headers": {"Content-Type": "application/x-yaml"}}
            else:
                kwargs = {"json": data["content"], "headers": {"Content-Type": "application/json"}}
            response = requests.put(f"{base_url}/api/files/{filepath}", timeout=10, **kwargs)
            if response.status_code == 200:
                return jsonify(response.json() if response.text else {"success": True})
            return jsonify(
                {
                    "error": f"Device returned status {response.status_code}",
                    "response": response.text[:500] if response.text else None,
                }
            ), response.status_code
        except requests.Timeout:
            return jsonify({"error": "Request timed out"}), 504
        except requests.ConnectionError:
            return jsonify({"error": "Could not connect to device"}), 503
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @bp.route("/delete", methods=["POST"])
    def delete_file():
        """Delete a file on the device."""
        base_url = _get_device_base_url(bp.config_path)
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        data = request.get_json()
        filepath = data.get("filepath") if data else None
        if not filepath:
            return jsonify({"error": "No filepath provided"}), 400
        try:
            response = requests.delete(f"{base_url}/api/files/{filepath}", timeout=10)
            if response.status_code == 200:
                return jsonify(response.json() if response.text else {"success": True})
            return jsonify(
                {
                    "error": f"Device returned status {response.status_code}",
                    "response": response.text[:500] if response.text else None,
                }
            ), response.status_code
        except requests.Timeout:
            return jsonify({"error": "Request timed out"}), 504
        except requests.ConnectionError:
            return jsonify({"error": "Could not connect to device"}), 503
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    return bp
