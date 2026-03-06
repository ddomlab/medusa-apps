"""
MEDUSA YAML Editor Blueprint

Provides a Flask Blueprint for the experiment YAML editor interface.
"""

from flask import Blueprint, render_template, request, jsonify, send_file
import tempfile
import os
import json
from pathlib import Path
import yaml


def create_blueprint():
    """
    Create and configure the MEDUSA YAML Editor blueprint.

    Returns:
        Flask Blueprint
    """

    bp = Blueprint(
        'medusa_yaml_editor',
        __name__,
        template_folder='templates',
        static_folder='static',
        static_url_path='/yaml-editor-static'
    )

    _schema_path = Path(__file__).parent / 'schema.yaml'
    with open(_schema_path) as _f:
        _schema = yaml.safe_load(_f)
    _schema_json = json.dumps(_schema)

    @bp.route('/')
    def index():
        """Main YAML editor interface."""
        return render_template('medusa_yaml_editor.html', schema_json=_schema_json)

    @bp.route('/api/export', methods=['POST'])
    def export_yaml():
        """Accept YAML text and return it as a downloadable file."""
        data = request.get_json()
        if not data or 'yaml' not in data:
            return jsonify({"error": "No YAML content provided"}), 400

        filename = data.get('filename', 'experiment.yaml')
        yaml_text = data['yaml']

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_text)
            temp_path = f.name

        try:
            return send_file(
                temp_path,
                mimetype='text/yaml',
                as_attachment=True,
                download_name=filename
            )
        finally:
            try:
                os.unlink(temp_path)
            except OSError:
                pass

    return bp
