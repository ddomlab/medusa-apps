# Server File API Integration Guide

This document explains how to implement the server-side file API endpoints that the MEDUSA Graph Editor expects for the "Open from Device" feature.

## Overview

The Graph Editor's file browser communicates with your server through four API endpoints. These endpoints allow users to browse, open, save, and delete graph configuration files stored on your device/server.

## Required Endpoints

Your server must implement these endpoints:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/files/list` | GET | List files and folders |
| `/api/files/get` | GET | Get file contents |
| `/api/files/save` | POST | Save file contents |
| `/api/files/delete` | POST | Delete a file |

## Endpoint Specifications

### 1. List Files: `GET /api/files/list`

**Query Parameters:**
- `path` (optional): Subdirectory path to list. Empty or omitted = root directory.

**Response (200 OK):**
```json
{
  "files": [
    {"name": "config1.json", "type": "file"},
    {"name": "config2.json", "type": "file"},
    {"name": "experiments", "type": "directory"},
    {"name": "archive", "type": "directory"}
  ]
}
```

**Response Fields:**
- `files`: Array of file/folder objects
  - `name`: Filename or folder name (not full path)
  - `type`: Either `"file"` or `"directory"`

**Error Response:**
```json
{"error": "Path not found"}
```

---

### 2. Get File: `GET /api/files/get`

**Query Parameters:**
- `filename` (required): Full path to the file (e.g., `experiments/test1.json`)

**Response (200 OK):**
```json
{
  "content": {
    "nodes": [...],
    "links": [...]
  }
}
```

Or the content directly (also supported):
```json
{
  "nodes": [...],
  "links": [...]
}
```

**Error Response:**
```json
{"error": "File not found"}
```

---

### 3. Save File: `POST /api/files/save`

**Request Body:**
```json
{
  "filename": "experiments/my_config.json",
  "content": {
    "nodes": [...],
    "links": [...]
  }
}
```

**Response (200 OK):**
```json
{"success": true, "message": "File saved"}
```

**Error Response:**
```json
{"error": "Permission denied"}
```

---

### 4. Delete File: `POST /api/files/delete`

**Request Body:**
```json
{
  "filename": "experiments/old_config.json"
}
```

**Response (200 OK):**
```json
{"success": true}
```

**Error Response:**
```json
{"error": "File not found"}
```

---

## Example Flask Implementation

Here's a complete Flask implementation you can adapt:

```python
from flask import Flask, request, jsonify
import json
from pathlib import Path

app = Flask(__name__)

# Configure the root directory for graph files
# SECURITY: Only files within this directory will be accessible
GRAPHS_DIR = Path('/path/to/your/graphs')

def safe_path(filename):
    """
    Validate and resolve a filename to prevent directory traversal attacks.
    Returns None if the path would escape GRAPHS_DIR.
    """
    if not filename:
        return GRAPHS_DIR
    
    # Resolve the full path
    full_path = (GRAPHS_DIR / filename).resolve()
    
    # Ensure it's within GRAPHS_DIR
    try:
        full_path.relative_to(GRAPHS_DIR.resolve())
        return full_path
    except ValueError:
        return None


@app.route('/api/files/list', methods=['GET'])
def list_files():
    """List files and directories."""
    path = request.args.get('path', '')
    
    target_dir = safe_path(path)
    if target_dir is None:
        return jsonify({"error": "Invalid path"}), 400
    
    if not target_dir.exists():
        return jsonify({"error": "Path not found"}), 404
    
    if not target_dir.is_dir():
        return jsonify({"error": "Not a directory"}), 400
    
    files = []
    for item in target_dir.iterdir():
        # Skip hidden files
        if item.name.startswith('.'):
            continue
        
        files.append({
            "name": item.name,
            "type": "directory" if item.is_dir() else "file"
        })
    
    return jsonify({"files": files})


@app.route('/api/files/get', methods=['GET'])
def get_file():
    """Get file contents."""
    filename = request.args.get('filename')
    if not filename:
        return jsonify({"error": "No filename provided"}), 400
    
    file_path = safe_path(filename)
    if file_path is None:
        return jsonify({"error": "Invalid path"}), 400
    
    if not file_path.exists():
        return jsonify({"error": "File not found"}), 404
    
    if not file_path.is_file():
        return jsonify({"error": "Not a file"}), 400
    
    try:
        with open(file_path, 'r') as f:
            content = json.load(f)
        return jsonify({"content": content})
    except json.JSONDecodeError:
        return jsonify({"error": "Invalid JSON file"}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/files/save', methods=['POST'])
def save_file():
    """Save file contents."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    filename = data.get('filename')
    content = data.get('content')
    
    if not filename:
        return jsonify({"error": "No filename provided"}), 400
    if content is None:
        return jsonify({"error": "No content provided"}), 400
    
    file_path = safe_path(filename)
    if file_path is None:
        return jsonify({"error": "Invalid path"}), 400
    
    # Ensure parent directory exists
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        with open(file_path, 'w') as f:
            json.dump(content, f, indent=2)
        return jsonify({"success": True, "message": "File saved"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/files/delete', methods=['POST'])
def delete_file():
    """Delete a file or empty directory."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    filename = data.get('filename')
    if not filename:
        return jsonify({"error": "No filename provided"}), 400
    
    file_path = safe_path(filename)
    if file_path is None:
        return jsonify({"error": "Invalid path"}), 400
    
    if not file_path.exists():
        return jsonify({"error": "File not found"}), 404
    
    try:
        if file_path.is_dir():
            file_path.rmdir()  # Only works on empty directories
        else:
            file_path.unlink()
        return jsonify({"success": True})
    except OSError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# Also include the graph submission endpoint
@app.route('/api/graph', methods=['POST'])
def receive_graph():
    """Receive graph configuration from the editor's 'Send to Device' button."""
    data = request.get_json()
    
    # Process the graph as needed
    nodes = data.get('nodes', [])
    links = data.get('links', [])
    
    # Example: Save to a "current" file
    current_path = GRAPHS_DIR / 'current.json'
    with open(current_path, 'w') as f:
        json.dump(data, f, indent=2)
    
    return jsonify({
        "status": "ok",
        "message": f"Received {len(nodes)} nodes and {len(links)} links"
    })


if __name__ == '__main__':
    # Ensure graphs directory exists
    GRAPHS_DIR.mkdir(parents=True, exist_ok=True)
    app.run(host='0.0.0.0', port=5001)
```

## Security Considerations

1. **Path Traversal Prevention**: Always validate that requested paths stay within your designated directory. The `safe_path()` function above demonstrates this.

2. **File Type Restrictions**: Consider limiting operations to `.json` files only:
   ```python
   if not filename.endswith('.json'):
       return jsonify({"error": "Only JSON files allowed"}), 400
   ```

3. **Size Limits**: Consider limiting file sizes:
   ```python
   app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB
   ```

4. **Authentication**: If your server is network-accessible, add authentication:
   ```python
   from functools import wraps
   
   def require_api_key(f):
       @wraps(f)
       def decorated(*args, **kwargs):
           api_key = request.headers.get('X-API-Key')
           if api_key != 'your-secret-key':
               return jsonify({"error": "Unauthorized"}), 401
           return f(*args, **kwargs)
       return decorated
   
   @app.route('/api/files/list')
   @require_api_key
   def list_files():
       ...
   ```

## Configuration

In the Graph Editor's `config.yaml`, set `device_url` to your server:

```yaml
device_url: "http://your-server:5001/api/graph"
device_name: "MEDUSA-01"
home_url: "/"
```

The file browser will automatically derive the file API URLs from this base URL:
- `device_url`: `http://your-server:5001/api/graph`
- Files list: `http://your-server:5001/api/files/list`
- File get: `http://your-server:5001/api/files/get`
- File save: `http://your-server:5001/api/files/save`
- File delete: `http://your-server:5001/api/files/delete`

## Testing

You can test your endpoints with curl:

```bash
# List root directory
curl http://localhost:5001/api/files/list

# List subdirectory
curl "http://localhost:5001/api/files/list?path=experiments"

# Get a file
curl "http://localhost:5001/api/files/get?filename=experiments/test.json"

# Save a file
curl -X POST http://localhost:5001/api/files/save \
  -H "Content-Type: application/json" \
  -d '{"filename": "test.json", "content": {"nodes": [], "links": []}}'

# Delete a file
curl -X POST http://localhost:5001/api/files/delete \
  -H "Content-Type: application/json" \
  -d '{"filename": "test.json"}'
```

## Troubleshooting

**"Could not connect to device"**
- Check that your server is running and accessible
- Verify the `device_url` in config.yaml

**"Invalid path" errors**
- The path may contain `..` or other traversal attempts
- Check that the file/folder exists within your GRAPHS_DIR

**CORS errors**
- If the editor and server are on different origins, add CORS headers:
  ```python
  from flask_cors import CORS
  CORS(app)
  ```
