"""
MEDUSA Graph Editor Blueprint

Provides a Flask Blueprint for the graph editor interface.
"""

from flask import Blueprint, render_template, request, jsonify, send_file, current_app
import json
from pathlib import Path
import tempfile
import yaml
import requests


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


def load_device_definitions(definitions_path):
    """Load device definitions from JSON file."""
    if definitions_path and Path(definitions_path).exists():
        with open(definitions_path, 'r') as f:
            return json.load(f)
    
    # Return default definitions if no file provided
    return get_default_device_definitions()


def get_default_device_definitions():
    """Return default device definitions."""
    return {
        "Pump": {
            "category": "Pump",
            "description": "Generic Syringe Pump",
            "settings": {
                "com_port": {"type": "string", "required": True, "default": "COM1", "description": "COM Port"},
                "syringe_volume": {"type": "float", "required": True, "default": 1e-3, "unit": "L", "description": "Syringe Volume"}
            }
        },
        "TecanXCPump": {
            "category": "Pump",
            "description": "Tecan XC Syringe Pump",
            "settings": {
                "com_port": {"type": "string", "required": True, "default": "COM1", "description": "COM Port"},
                "address": {"type": "integer", "required": True, "default": 0, "description": "Device Address"},
                "syringe_volume": {"type": "float", "required": True, "default": 1e-3, "unit": "L", "description": "Syringe Volume"},
                "num_valve_port": {"type": "integer", "required": True, "default": 12, "description": "Number of Valve Ports"},
                "init_valve": {"type": "integer", "required": False, "default": 1, "description": "Initial Valve Position"},
                "out_valve": {"type": "integer", "required": False, "default": 1, "description": "Output Valve Position"}
            }
        },
        "RunzePump": {
            "category": "Pump",
            "description": "Runze Syringe Pump",
            "settings": {
                "com_port": {"type": "string", "required": True, "default": "COM1", "description": "COM Port"},
                "address": {"type": "integer", "required": True, "default": 0, "description": "Device Address"},
                "pump_model": {"type": "enum", "required": True, "default": "SY-01B", "options": ["SY-01B", "SY-01C"], "description": "Pump Model"},
                "syringe_volume": {"type": "float", "required": True, "default": 1e-3, "unit": "L", "description": "Syringe Volume"},
                "num_valve_port": {"type": "integer", "required": True, "default": 12, "description": "Number of Valve Ports"},
                "init_valve": {"type": "integer", "required": False, "default": 1, "description": "Initial Valve Position"},
                "out_valve": {"type": "integer", "required": False, "default": 1, "description": "Output Valve Position"}
            }
        },
        "Valve": {
            "category": "Valve",
            "description": "Generic Switching Valve",
            "settings": {
                "com_port": {"type": "string", "required": True, "default": "COM1", "description": "COM Port"},
                "num_port": {"type": "integer", "required": True, "default": 6, "description": "Number of Ports"}
            }
        },
        "ValcoSelectionValve": {
            "category": "Valve",
            "description": "Valco Selection Valve",
            "settings": {
                "com_port": {"type": "string", "required": True, "default": "COM1", "description": "COM Port"},
                "num_port": {"type": "integer", "required": True, "default": 10, "description": "Number of Ports"}
            }
        },
        "RunzeSelectionValve": {
            "category": "Valve",
            "description": "Runze Selection Valve",
            "settings": {
                "com_port": {"type": "string", "required": True, "default": "COM1", "description": "COM Port"},
                "address": {"type": "integer", "required": True, "default": 0, "description": "Device Address"},
                "num_port": {"type": "integer", "required": True, "default": 12, "description": "Number of Ports"},
                "init_port": {"type": "integer", "required": False, "default": 1, "description": "Initial Port Position"}
            }
        },
        "Hotplate": {
            "category": "Hotplate",
            "description": "Generic Hotplate Stirrer",
            "settings": {
                "com_port": {"type": "string", "required": True, "default": "COM1", "description": "COM Port"},
                "max_temp": {"type": "float", "required": False, "default": 130, "unit": "°C", "description": "Maximum Temperature"},
                "max_rpm": {"type": "float", "required": False, "default": 1000, "unit": "rpm", "description": "Maximum RPM"}
            }
        },
        "IKAHotplate": {
            "category": "Hotplate",
            "description": "IKA Hotplate Stirrer",
            "settings": {
                "com_port": {"type": "string", "required": True, "default": "COM1", "description": "COM Port"},
                "max_temp": {"type": "float", "required": False, "default": 130, "unit": "°C", "description": "Maximum Temperature"},
                "max_rpm": {"type": "float", "required": False, "default": 1000, "unit": "rpm", "description": "Maximum RPM"}
            }
        },
        "Relay": {
            "category": "Relay",
            "description": "Generic Relay Module",
            "settings": {
                "com_port": {"type": "string", "required": True, "default": "COM1", "description": "COM Port"},
                "channel": {"type": "integer", "required": True, "default": 1, "description": "Relay Channel"}
            }
        },
        "R421B16Relay": {
            "category": "Relay",
            "description": "R421B16 Relay Module (16-channel)",
            "settings": {
                "com_port": {"type": "string", "required": True, "default": "COM1", "description": "COM Port"},
                "address": {"type": "integer", "required": True, "default": 1, "description": "Device Address"},
                "channel": {"type": "integer", "required": True, "default": 1, "description": "Relay Channel (1-16)"}
            }
        },
        "Vessel": {
            "category": "Vessel",
            "description": "Container/Vial/Reservoir",
            "settings": {
                "max_volume": {"type": "float", "required": True, "default": 5, "unit": "mL", "description": "Maximum Volume"},
                "current_volume": {"type": "float", "required": False, "default": 0, "unit": "mL", "description": "Current Volume"},
                "min_volume": {"type": "float", "required": False, "default": 0, "unit": "mL", "description": "Minimum Volume"},
                "addable": {"type": "boolean", "required": True, "default": True, "description": "Can Add Liquid"},
                "removable": {"type": "boolean", "required": True, "default": True, "description": "Can Remove Liquid"},
                "content": {"type": "string", "required": False, "default": "empty", "description": "Initial Content"}
            }
        }
    }


# Edge type definitions
EDGE_TYPES = {
    "volumetric": {
        "description": "Liquid/fluid connection",
        "requires_port": True,
        "color": "#4682B4"
    },
    "gas": {
        "description": "Gas line connection",
        "requires_port": True,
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
    
    @bp.route('/api/device-definitions')
    def get_device_definitions():
        """Return device type definitions."""
        definitions = load_device_definitions(bp.definitions_path)
        return jsonify(definitions)
    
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
    
    # @bp.route('/api/send-to-device', methods=['POST'])
    # def send_to_device():
    #     """Send graph configuration to the configured device URL."""
    #     config = load_config(bp.config_path)
    #     device_url = config.get('device_url')
        
    #     if not device_url:
    #         return jsonify({
    #             "success": False,
    #             "error": "No device URL configured. Set 'device_url' in config.yaml"
    #         }), 400
        
    #     try:
    #         data = request.get_json()
    #         if not data:
    #             return jsonify({"success": False, "error": "No data provided"}), 400
            
    #         # Prepare the payload
    #         payload = {
    #             "nodes": data.get('nodes', []),
    #             "links": data.get('links', [])
    #         }
            
    #         # Send to device
    #         response = requests.post(
    #             device_url,
    #             json=payload,
    #             headers={'Content-Type': 'application/json'},
    #             timeout=30
    #         )
            
    #         if response.status_code >= 200 and response.status_code < 300:
    #             return jsonify({
    #                 "success": True,
    #                 "message": f"Configuration sent to {config.get('device_name', 'device')}",
    #                 "status_code": response.status_code,
    #                 "response": response.text[:500] if response.text else None
    #             })
    #         else:
    #             return jsonify({
    #                 "success": False,
    #                 "error": f"Device returned status {response.status_code}",
    #                 "response": response.text[:500] if response.text else None
    #             }), 502
                
    #     except requests.Timeout:
    #         return jsonify({
    #             "success": False,
    #             "error": "Request timed out - device may be unreachable"
    #         }), 504
    #     except requests.ConnectionError:
    #         return jsonify({
    #             "success": False,
    #             "error": "Could not connect to device - check URL and network"
    #         }), 503
    #     except Exception as e:
    #         return jsonify({
    #             "success": False,
    #             "error": str(e)
    #         }), 500
    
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
    
    def get_device_base_url():
        """Extract base URL from device_url config."""
        config = load_config(bp.config_path)
        device_url = config.get('device_url')
        if not device_url:
            return None
        # Remove trailing path components to get base URL
        # e.g., http://localhost:5000/api/graph -> http://localhost:5000
        from urllib.parse import urlparse
        parsed = urlparse(device_url)
        return f"{parsed.scheme}://{parsed.netloc}"
    
    @bp.route('/api/files/directories', methods=['GET'])
    def list_directories():
        """Get list of available directories from device."""
        base_url = get_device_base_url()
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        
        try:
            response = requests.get(
                f"{base_url}/api/files",
                timeout=10
            )
            
            if response.status_code == 200:
                return jsonify(response.json())
            else:
                return jsonify({
                    "error": f"Device returned status {response.status_code}",
                    "response": response.text[:500] if response.text else None
                }), response.status_code
                
        except requests.Timeout:
            return jsonify({"error": "Request timed out"}), 504
        except requests.ConnectionError:
            return jsonify({"error": f"Could not connect to device {base_url}"}), 503
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @bp.route('/api/files/list/<path:directory>', methods=['GET'])
    @bp.route('/api/files/list/', methods=['GET'], defaults={'directory': ''})
    def list_files(directory):
        """List files in a directory on device."""
        base_url = get_device_base_url()
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        
        # Get optional pattern parameter
        pattern = request.args.get('pattern', '*.json')
        recursive = request.args.get('recursive', 'false')
        
        try:
            if directory:
                url = f"{base_url}/api/files/{directory}"
            else:
                # No directory specified - return directories list
                url = f"{base_url}/api/files"
            
            response = requests.get(
                url,
                params={'pattern': pattern, 'recursive': recursive},
                timeout=10
            )
            
            if response.status_code == 200:
                return jsonify(response.json())
            else:
                return jsonify({
                    "error": f"Device returned status {response.status_code}",
                    "response": response.text[:500] if response.text else None
                }), response.status_code
                
        except requests.Timeout:
            return jsonify({"error": "Request timed out"}), 504
        except requests.ConnectionError:
            return jsonify({"error": "Could not connect to device"}), 503
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @bp.route('/api/files/get/<path:filepath>', methods=['GET'])
    def get_file(filepath):
        """Get a file from device. filepath is dir/filename."""
        base_url = get_device_base_url()
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        
        try:
            response = requests.get(
                f"{base_url}/api/files/{filepath}",
                params={'as_json': 'true'},
                timeout=10
            )
            
            if response.status_code == 200:
                # Return the parsed JSON content
                return jsonify({"content": response.json()})
            else:
                return jsonify({
                    "error": f"Device returned status {response.status_code}",
                    "response": response.text[:500] if response.text else None
                }), response.status_code
                
        except requests.Timeout:
            return jsonify({"error": "Request timed out"}), 504
        except requests.ConnectionError:
            return jsonify({"error": "Could not connect to device"}), 503
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @bp.route('/api/files/save', methods=['POST'])
    def save_file():
        """Save a file to device using PUT."""
        base_url = get_device_base_url()
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        
        data = request.get_json()
        if not data or 'filepath' not in data or 'content' not in data:
            return jsonify({"error": "filepath and content required"}), 400
        
        filepath = data['filepath']
        content = data['content']
        
        try:
            response = requests.put(
                f"{base_url}/api/files/{filepath}",
                json=content,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            if response.status_code == 200:
                return jsonify(response.json() if response.text else {"success": True})
            else:
                return jsonify({
                    "error": f"Device returned status {response.status_code}",
                    "response": response.text[:500] if response.text else None
                }), response.status_code
                
        except requests.Timeout:
            return jsonify({"error": "Request timed out"}), 504
        except requests.ConnectionError:
            return jsonify({"error": "Could not connect to device"}), 503
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @bp.route('/api/files/delete', methods=['POST'])
    def delete_file():
        """Delete a file on device using DELETE method."""
        base_url = get_device_base_url()
        if not base_url:
            return jsonify({"error": "No device URL configured"}), 400
        
        data = request.get_json()
        filepath = data.get('filepath') if data else None
        if not filepath:
            return jsonify({"error": "No filepath provided"}), 400
        
        try:
            response = requests.delete(
                f"{base_url}/api/files/{filepath}",
                timeout=10
            )
            
            if response.status_code == 200:
                return jsonify(response.json() if response.text else {"success": True})
            else:
                return jsonify({
                    "error": f"Device returned status {response.status_code}",
                    "response": response.text[:500] if response.text else None
                }), response.status_code
                
        except requests.Timeout:
            return jsonify({"error": "Request timed out"}), 504
        except requests.ConnectionError:
            return jsonify({"error": "Could not connect to device"}), 503
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    return bp
