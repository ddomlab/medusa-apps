"""
MEDUSA ELN Blueprint

Passes the editors' ELN requests on to medusa-server, which holds the ELN key
and answers them at /eln itself. Only needed when the apps run on their own.
"""

import requests
from flask import Blueprint, Response, jsonify, request

from medusa_apps.config import server_base_url

TIMEOUT = 60  # one import or upload is several requests from the server to the ELN


def create_blueprint(config_path=None):
    bp = Blueprint("medusa_eln", __name__)

    @bp.route("/experiments", methods=["GET"])
    @bp.route("/experiments/<int:exp_id>/<any(import, uploads):action>", methods=["POST"])
    def forward(exp_id=None, action=None):
        base_url = server_base_url(config_path)
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        url = f"{base_url}/eln/experiments" + (f"/{exp_id}/{action}" if action else "")
        try:
            r = requests.request(
                request.method,
                url,
                params=request.args,
                json=request.get_json(silent=True),
                timeout=TIMEOUT,
            )
        except requests.Timeout:
            return jsonify({"error": "Request timed out"}), 504
        except requests.RequestException:
            return jsonify({"error": f"Could not connect to device {base_url}"}), 503
        return Response(r.content, r.status_code, content_type=r.headers.get("Content-Type"))

    return bp
