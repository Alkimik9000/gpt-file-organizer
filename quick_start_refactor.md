# Quick Start: Minimal Refactoring Example

This guide shows how to start aligning with the specification without breaking existing functionality.

## Step 1: Add UUID Support (Non-Breaking)

Update `db_utils.py` to add UUIDs while maintaining compatibility:

```python
# Add to existing db_utils.py
import uuid

def captureFileInfo(self, file_path: Path) -> Optional[Dict]:
    """Capture information about a single file."""
    try:
        if not file_path.exists() or self.shouldSkipFile(file_path):
            return None
        
        stat_info = file_path.stat()
        
        file_info = {
            # New: Add UUID
            "id": str(uuid.uuid4()),
            # Keep existing fields
            "path": str(file_path.absolute()),
            "name": file_path.name,
            "size": stat_info.st_size,
            "modified": datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
            "is_file": file_path.is_file(),
            "is_dir": file_path.is_dir(),
            # New: Add metadata
            "meta": {
                "ext": file_path.suffix.lower(),
                "origin": file_path.parent.name
            }
        }
        
        # Add hash for files
        if file_path.is_file():
            file_hash = self.calculateFileHash(file_path)
            if file_hash:
                file_info["sha256"] = file_hash
        
        return file_info
        
    except (OSError, PermissionError) as e:
        logger.error(f"Error capturing info for {file_path}: {str(e)}")
        return None
```

## Step 2: Add JSON Logging (Alongside Existing)

Create a new logger that outputs JSON without breaking the existing one:

```python
# Add to logger.py

import json

class JSONLogger:
    """JSON line logger for structured logging."""
    
    def __init__(self, log_file: Path):
        self.log_file = log_file
    
    def logMove(self, from_path: str, to_path: str, sha256: str, 
                duration_ms: int, reason: str = None):
        """Log a move operation in JSON format."""
        entry = {
            "ts": datetime.utcnow().isoformat() + "Z",
            "level": "info",
            "op": "move",
            "from": from_path,
            "to": to_path,
            "sha256": sha256,
            "result": "ok",
            "duration_ms": duration_ms
        }
        if reason:
            entry["note"] = reason
        
        with open(self.log_file, 'a') as f:
            f.write(json.dumps(entry) + '\n')

# Add to existing FileOrganizerLogger
class FileOrganizerLogger:
    def __init__(self, log_dir: str = "logs", log_file: str = "actions.log"):
        # ... existing init code ...
        
        # Add JSON logger
        self.json_logger = JSONLogger(self.log_dir / "actions.jsonl")
```

## Step 3: Add SSE Support (Non-Breaking)

Add server-sent events without removing existing endpoints:

```python
# Add to server.py

import queue
from flask import Response

# Global event queue
event_queue = queue.Queue()

def createApp(organizer=None):
    """Create and configure the Flask application."""
    app = Flask(__name__)
    CORS(app)
    
    # Store organizer reference
    app.organizer = organizer
    
    # ... existing routes ...
    
    @app.route('/events')
    def streamEvents():
        """Server-sent events endpoint."""
        def generate():
            q = queue.Queue()
            
            # Subscribe to events
            try:
                while True:
                    # Get events from organizer
                    if app.organizer and hasattr(app.organizer, 'getNextEvent'):
                        event = app.organizer.getNextEvent()
                        if event:
                            yield f"data: {json.dumps(event)}\n\n"
                    else:
                        # Fallback to polling status
                        time.sleep(1)
                        status = {
                            "ts": datetime.utcnow().isoformat() + "Z",
                            "kind": "status",
                            "detail": f"Progress: {app.organizer.progress_percentage}%"
                        }
                        yield f"data: {json.dumps(status)}\n\n"
            except GeneratorExit:
                pass
        
        return Response(generate(), mimetype='text/event-stream')
    
    return app
```

## Step 4: Gradual Module Split

Start by creating new modules without removing the old ones:

```python
# Create src/rules.py with extracted functionality

CATEGORY_RULES = {
    "Applications": {
        "extensions": {".exe", ".msi", ".app", ".deb", ".rpm", ".dmg"},
        "mime_prefixes": ["application/x-executable"]
    },
    "Pictures": {
        "extensions": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg"},
        "mime_prefixes": ["image/"]
    },
    # ... more categories
}

def getCategoryByExtension(extension: str) -> Optional[str]:
    """Get category based on file extension."""
    ext_lower = extension.lower()
    for category, rules in CATEGORY_RULES.items():
        if ext_lower in rules["extensions"]:
            return category
    return None
```

Then update existing code to import from the new module:

```python
# In utils.py, add:
try:
    from src.rules import getCategoryByExtension as _getCategoryByExtension
    # Delegate to new implementation
    def getFileCategory(file_path: Path) -> str:
        result = _getCategoryByExtension(file_path.suffix)
        return result or "Documents"  # Default
except ImportError:
    # Keep existing implementation as fallback
    pass
```

## Testing the Changes

Run existing tests to ensure nothing breaks:

```bash
# Test basic functionality
python test_setup.py

# Do a dry run
python organize_fs.py ~/test_directory --dry-run

# Check logs for both formats
tail logs/actions.log
tail logs/actions.jsonl
```

## Benefits of This Approach

1. **No Breaking Changes**: Existing functionality continues to work
2. **Gradual Migration**: Can update one piece at a time
3. **Easy Rollback**: Can revert individual changes if issues arise
4. **Testing Confidence**: Can verify each change independently

## Next Steps

1. Add UUIDs to state tracking (Step 1)
2. Enable JSON logging alongside existing logs (Step 2)
3. Add SSE endpoint for future real-time updates (Step 3)
4. Begin extracting modules one at a time (Step 4)
5. Update tests to cover new functionality

This incremental approach allows you to improve the codebase while maintaining stability!
