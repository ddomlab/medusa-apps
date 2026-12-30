# MEDUSA Graph Editor
A pip-installable Flask Blueprint for visually configuring the MEDUSA automated chemistry platform.

## Installation

```bash
pip install medusa-graph-editor
```

Or install from source:

```bash
cd medusa-graph-editor
pip install -e .
```

## Quick Start

### As a Blueprint in your Flask app

```python
from flask import Flask
from medusa_graph_editor import create_blueprint

app = Flask(__name__)

# Create the blueprint with optional config
medusa_bp = create_blueprint(
    config_path='config.yaml',           # Optional: path to config file
    definitions_path='devices.json'       # Optional: custom device definitions
)

# Mount at any URL prefix
app.register_blueprint(medusa_bp, url_prefix='/graph-editor')

if __name__ == '__main__':
    app.run()
```

### On their own

The apps can run separately from medusa-server, on the same device or another
one. They reach the server only over HTTP, so this device needs neither the
server's code nor its files.

```bash
mkdir -p ~/medusa-apps-data
cp config.yaml.example ~/medusa-apps-data/config.yml   # then set server_url and home_url
export MEDUSA_APPS_HOME=~/medusa-apps-data
uv run medusa-apps
```

| Address | App |
|---|---|
| `/graph/` | Graph editor |
| `/program/` | YAML editor |
| `/live/` | Live control |

`--config`, `--host` and `--port` override the defaults. In medusa-server's
config, set `apps_url` to this device so its home page links here.

There is no login: anyone who can open the apps can change files on the device
and start runs. Only listen on a network you trust.

## Configuration

Inside medusa-server the apps read the server's own config file. On their own
they read `$MEDUSA_APPS_HOME/config.yml`, or `config.yaml` in the current folder.
See [config.yaml.example](config.yaml.example).

### Configuration Options

| Option | Description | Default |
|--------|-------------|---------|
| `server_url` | Address of medusa-server. Only its host and port are used. The old name `device_url` still works | `null` (device files disabled) |
| `device_name` | Display name for target device | `"Device"` |
| `home_url` | URL the logo links to | `"/"` |
| `apps_home` | Folder for schemas edited in the browser (`schemas/`). Without it, `$MEDUSA_APPS_HOME` is used, and without that, edits are saved inside the package | |
| `host`, `port` | Where `medusa-apps` listens | `127.0.0.1`, `5002` |

## API Endpoints

All endpoints are relative to the blueprint's URL prefix.

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Main editor interface |
| `/api/config` | GET | Get current configuration |
| `/api/device-definitions` | GET | Get device type definitions |
| `/api/edge-types` | GET | Get connection type definitions |
| `/api/load-graph` | POST | Upload graph JSON file |
| `/api/export-graph` | POST | Download graph as JSON |
| `/api/send-to-device` | POST | Send graph to configured device URL |
| `/api/validate-graph` | POST | Validate graph structure |

## Send to Device

When `server_url` is configured, clicking "Send to Device" will:

1. POST the graph JSON to the configured URL
2. Display success/error message based on response
3. Include response body in error messages for debugging

Expected response: HTTP 2xx for success, any other status treated as error.

## Open from / Send to ELN

The **ELN** button in both editors searches the lab's elabFTW notebook. The
server makes the requests with its own key, so uploads appear under that key's
account.

- **Open from ELN** saves the experiment's program and graph on the device and
  opens the program, or in the graph editor saves and opens only the graph.
- **Upload to ELN** attaches the open program and the graph it names, or the open
  graph. It never replaces an attachment.

This needs a medusa-server with `POST /eln/experiments/<id>/uploads`.

## Open from Device (File Browser)

The "Open from Device" button provides a file browser to:
- Browse files and folders on the device
- Open existing graph configurations for editing
- Save configurations back to the device
- Delete files

**Requirements:** Your server must implement the file API endpoints. See `SERVER_FILE_API.md` for complete implementation guide.

Quick summary of required endpoints:
| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/files/list` | GET | List files/folders |
| `/api/files/get` | GET | Get file content |
| `/api/files/save` | POST | Save file |
| `/api/files/delete` | POST | Delete file |

## Custom Device Definitions

You can provide custom device definitions by passing a JSON file path:

```python
medusa_bp = create_blueprint(
    definitions_path='/path/to/my_devices.json'
)
```

Format:
```json
{
  "MyCustomPump": {
    "category": "Pump",
    "description": "My Custom Pump",
    "settings": {
      "com_port": {
        "type": "string",
        "required": true,
        "default": "COM1",
        "description": "COM Port"
      },
      "speed": {
        "type": "float",
        "required": false,
        "default": 1.0,
        "unit": "mL/min",
        "description": "Flow Rate"
      }
    }
  }
}
```

### Setting Types

| Type | Description |
|------|-------------|
| `string` | Text input |
| `integer` | Whole number |
| `float` | Decimal number |
| `boolean` | Checkbox |
| `enum` | Dropdown (requires `options` array) |

## Integration Example

Here's how to integrate with a MEDUSA control server:

```python
from flask import Flask, request, jsonify
from medusa_graph_editor import create_blueprint

app = Flask(__name__)

# Mount the graph editor
app.register_blueprint(
    create_blueprint(config_path='config.yaml'),
    url_prefix='/editor'
)

# Endpoint that receives graph from the editor
@app.route('/api/graph', methods=['POST'])
def receive_graph():
    graph_data = request.get_json()

    # Process the graph...
    nodes = graph_data.get('nodes', [])
    links = graph_data.get('links', [])

    # Save, validate, or apply configuration
    save_graph_to_file(graph_data)

    return jsonify({
        "status": "ok",
        "message": f"Received {len(nodes)} nodes and {len(links)} links"
    })
```

With `config.yaml`:
```yaml
device_url: "http://localhost:5000/api/graph"
device_name: "Local MEDUSA"
home_url: "/"
```

## Keyboard Shortcuts

| Action | Shortcut |
|--------|----------|
| Edit node | Double-click |
| View connection | Click edge |
| Connect two nodes | Shift+click both |
| Thermal connection | Ctrl+click both |
| Port manager | Right-click node |

## License

MIT
