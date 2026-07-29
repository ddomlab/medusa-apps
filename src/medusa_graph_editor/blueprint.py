"""
MEDUSA Graph Editor Blueprint

Provides a Flask Blueprint for the graph editor interface.
"""

from flask import Blueprint, render_template, request, jsonify, send_file
import json
from pathlib import Path
import tempfile
import yaml


def load_config(config_path):
    """Load configuration from YAML file."""
    config = {
        'device_url': None,
        'device_name': 'Device',
        'home_url': '/',
    }
    
    if config_path and Path(config_path).exists():
        with open(config_path, 'r') as f:
            file_config = yaml.safe_load(f) or {}
            config.update(file_config)
    
    return config


_SCHEMA_PATH = Path(__file__).parent / 'schema.json'
_DEFAULT_SCHEMA_PATH = Path(__file__).parent / 'schema.default.json'

def load_device_definitions(definitions_path):
    """Load device definitions from JSON file."""
    # If _SCHEMA_PATH does not exist, copy from _DEFAULT_SCHEMA_PATH
    if not _SCHEMA_PATH.exists() and _DEFAULT_SCHEMA_PATH.exists():
        _SCHEMA_PATH.write_text(_DEFAULT_SCHEMA_PATH.read_text())
    # Use the provided definitions_path as override if given, otherwise use _SCHEMA_PATH
    path = Path(definitions_path) if definitions_path else _SCHEMA_PATH
    with open(path, 'r') as f:
        return json.load(f)


# Edge type definitions
EDGE_TYPES = {
    "volumetric": {
        "description": "Liquid/fluid connection",
        "requires_port": True,
        "has_tube_params": True,
        "color": "#4682B4"
    },
    "gas": {
        "description": "Gas line connection",
        "requires_port": True,
        "has_tube_params": True,
        "color": "#808080"
    },
    "thermal": {
        "description": "Thermal coupling (hotplate to vessel)",
        "requires_port": False,
        "color": "#DC143C"
    }
}


def create_blueprint(config_path=None, definitions_path=None):
    """
    Create and configure the MEDUSA Graph Editor blueprint.
    
    Args:
        config_path: Path to config.yaml file (optional)
        definitions_path: Path to device_definitions.json file (optional)
    
    Returns:
        Flask Blueprint
    
    Config file (config.yaml) options:
        device_url: URL to POST graph JSON to (e.g., "http://localhost:5001/api/graph")
        device_name: Display name for the device (e.g., "MEDUSA-01")
        home_url: URL for the home link (default: "/")
    """
    
    bp = Blueprint(
        'medusa_graph_editor',
        __name__,
        template_folder='templates',
        static_folder='static',
        static_url_path='/static'
    )
    
    # Store config in blueprint
    bp.editor_config = load_config(config_path)
    bp.device_definitions = load_device_definitions(definitions_path)
    bp.config_path = config_path
    bp.definitions_path = definitions_path
    
    @bp.route('/')
    def index():
        """Main editor interface."""
        # Reload config on each request for hot-reload during development
        config = load_config(bp.config_path)
        return render_template(
            'medusa_editor.html',
            config=config,
            home_url=config.get('home_url', '/')
        )
    
    @bp.route('/api/validate-graph', methods=['POST'])
    def validate_graph():
        """Validate the graph structure."""
        try:
            data = request.get_json()
            errors = []
            warnings = []
            
            definitions = load_device_definitions(bp.definitions_path)
            nodes = {n['name']: n for n in data.get('nodes', [])}
            links = data.get('links', [])
            
            # Check for required system vessels
            for vessel_name in ['Waste Vessel', 'Gas Reservoir Vessel', 'Vacuum Reservoir Vessel']:
                if vessel_name not in nodes:
                    warnings.append(f"Missing required vessel: {vessel_name}")
            
            # Check for pump
            has_pump = any(
                definitions.get(n['type'], {}).get('category') == 'Pump'
                for n in data.get('nodes', [])
            )
            if not has_pump:
                warnings.append("No pump found - liquid transfers won't work")
            
            # Check for duplicate names
            names = [n['name'] for n in data.get('nodes', [])]
            duplicates = set(n for n in names if names.count(n) > 1)
            if duplicates:
                errors.append(f"Duplicate node names: {', '.join(duplicates)}")
            
            # Validate links
            for i, link in enumerate(links):
                source = link.get('source')
                target = link.get('target')
                link_type = link.get('type')
                
                if source not in nodes:
                    errors.append(f"Link {i+1}: Source '{source}' does not exist")
                    continue
                if target not in nodes:
                    errors.append(f"Link {i+1}: Target '{target}' does not exist")
                    continue
                
                source_cat = definitions.get(nodes[source]['type'], {}).get('category')
                target_cat = definitions.get(nodes[target]['type'], {}).get('category')
                
                if link_type == 'thermal':
                    if source_cat != 'Hotplate' and target_cat != 'Hotplate':
                        errors.append(f"Link {i+1}: Thermal connections require a hotplate")
                    if source_cat == 'Hotplate' and target_cat == 'Hotplate':
                        errors.append(f"Link {i+1}: Cannot connect two hotplates")
                else:
                    if source_cat == 'Hotplate' or target_cat == 'Hotplate':
                        errors.append(f"Link {i+1}: Hotplates can only have thermal connections")
            
            return jsonify({
                "valid": len(errors) == 0,
                "errors": errors,
                "warnings": warnings
            })
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @bp.route('/api/export-graph', methods=['POST'])
    def export_graph():
        """Export the graph to a JSON file."""
        try:
            data = request.get_json()
            if not data:
                return jsonify({"error": "No data provided"}), 400
            
            output = {
                "nodes": data.get('nodes', []),
                "links": data.get('links', [])
            }
            
            if data.get('visual_links'):
                output["visual_links"] = data.get('visual_links')
            
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                json.dump(output, f, indent=2)
                temp_path = f.name
            
            return send_file(
                temp_path,
                mimetype='application/json',
                as_attachment=True,
                download_name='graph.json'
            )
        except Exception as e:
            return jsonify({"error": str(e)}), 500 
   
    @bp.route('/api/device-definitions')
    def get_device_definitions():
        """Return device type definitions."""
        definitions = load_device_definitions(bp.definitions_path)
        return jsonify(definitions)
    
    @bp.route('/api/schema', methods=['GET', 'PUT'])
    def schema():
        """Read or overwrite the device definitions schema (raw JSON text)."""
        path = Path(bp.definitions_path) if bp.definitions_path else _SCHEMA_PATH

        if request.method == 'GET':
            return jsonify({'content': path.read_text(), 'path': str(path)})

        data = request.get_json()
        if not data or 'content' not in data:
            return jsonify({"error": "No schema content provided"}), 400
        try:
            parsed = json.loads(data['content'])
        except json.JSONDecodeError as e:
            return jsonify({"error": f"Invalid JSON: {e}"}), 400
        if not isinstance(parsed, dict):
            return jsonify({"error": "Schema must be a JSON object"}), 400
        path.write_text(data['content'])
        return jsonify({"ok": True})

    @bp.route('/api/edge-types')
    def get_edge_types():
        """Return edge type definitions."""
        return jsonify(EDGE_TYPES)
    
    @bp.route('/api/config')
    def get_config():
        """Return current configuration (for client-side use)."""
        config = load_config(bp.config_path)
        return jsonify({
            'device_url': config.get('device_url'),
            'device_name': config.get('device_name', 'Device'),
            'home_url': config.get('home_url', '/')
        })
    
    @bp.route('/api/load-graph', methods=['POST'])
    def load_graph():
        """Load a graph from uploaded JSON file."""
        if 'file' not in request.files:
            return jsonify({"error": "No file uploaded"}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400
        
        try:
            content = file.read().decode('utf-8')
            graph_data = json.loads(content)
            return jsonify(graph_data)
        except json.JSONDecodeError as e:
            return jsonify({"error": f"Invalid JSON: {str(e)}"}), 400
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    return bp
