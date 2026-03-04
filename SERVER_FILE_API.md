# MEDUSA File Server API

This document describes the file API that the MEDUSA Graph Editor expects.

## API Endpoints

| Operation | Method | Endpoint |
|-----------|--------|----------|
| List directories | GET | `/api/files` |
| List files in dir | GET | `/api/files/{dir}` |
| Download file | GET | `/api/files/{dir}/{filename}?as_json=true` |
| Upload/Save file | PUT | `/api/files/{dir}/{filename}` |
| Delete file | DELETE | `/api/files/{dir}/{filename}` |

## Endpoint Details

### List Available Directories

```
GET /api/files
```

**Response:**
```json
{
  "directories": ["configs", "experiments", "graphs", "data", "logs"]
}
```

### List Files in Directory

```
GET /api/files/{directory}
GET /api/files/{directory}?pattern=*.json
GET /api/files/{directory}?recursive=true
```

**Parameters:**
- `pattern`: Glob pattern (default: `*`)
- `recursive`: Search subdirectories (default: `false`)

**Response:**
```json
{
  "directory": "configs",
  "files": ["GraphDefaults.json", "pump.json", "settings.json"]
}
```

### Download/Read a File

```
GET /api/files/{directory}/{filename}
GET /api/files/{directory}/{filename}?as_json=true
```

**Parameters:**
- `as_json`: If `true`, parse and return JSON content (default: `false`, downloads raw file)

**Response (with as_json=true):**
```json
{
  "nodes": [...],
  "links": [...]
}
```

### Upload/Save a File

```
PUT /api/files/{directory}/{filename}
```

**⚠️ Always overwrites existing files.**

**Request Body:**
```json
{
  "nodes": [...],
  "links": [...]
}
```

**Response:**
```json
{
  "success": true,
  "file": "graph.json",
  "overwritten": true
}
```

### Delete a File

```
DELETE /api/files/{directory}/{filename}
```

**Response:**
```json
{
  "success": true,
  "file": "old_config.json"
}
```

## Error Responses

| Status | Meaning |
|--------|---------|
| 200 | Success |
| 403 | Invalid path (traversal attempt) |
| 404 | Directory not managed or file not found |
| 500 | Server error |

**Error format:**
```json
{
  "error": "File not found"
}
```

## How the Graph Editor Uses This API

The editor proxies requests through its own endpoints to handle CORS:

| Editor Endpoint | Server Endpoint |
|-----------------|-----------------|
| `GET /api/files/directories` | `GET /api/files` |
| `GET /api/files/list/{dir}` | `GET /api/files/{dir}?pattern=*.json` |
| `GET /api/files/get/{dir}/{file}` | `GET /api/files/{dir}/{file}?as_json=true` |
| `POST /api/files/save` | `PUT /api/files/{dir}/{file}` |
| `POST /api/files/delete` | `DELETE /api/files/{dir}/{file}` |

## Configuration

In `config.yaml`, set `device_url` to your server's graph endpoint. The editor derives the file API base URL from this:

```yaml
# If device_url is http://localhost:5000/api/graph
# File API calls go to http://localhost:5000/api/files/...
device_url: "http://localhost:5000/api/graph"
device_name: "MEDUSA-01"
```
