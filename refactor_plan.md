# Refactoring Plan: Step-by-Step Implementation Guide

## Phase 1: Project Restructuring (Do First)

### Step 1.1: Create New Directory Structure
```bash
mkdir -p src/server/views
mkdir -p tests/data
```

### Step 1.2: Move and Reorganize Files
```bash
# Move core modules to src/
mv ai_utils.py src/
mv db_utils.py src/
mv file_analyzer.py src/

# Server will be split later
# Logger will become observability.py
```

### Step 1.3: Split utils.py into Specialized Modules

**Create `src/fs_utils.py`:**
```python
"""File system utilities for moving, renaming, and conflict resolution."""

from pathlib import Path
from typing import List, Dict, Optional, Any
import shutil
import uuid

def planMoves(entries: List[Dict], ai_classifications: Dict[str, Dict]) -> List[Dict]:
    """Plan file moves based on AI classifications."""
    actions = []
    for entry in entries:
        if entry['id'] in ai_classifications:
            classification = ai_classifications[entry['id']]
            action = {
                'id': entry['id'],
                'type': 'move',
                'from': entry['original_path'],
                'to': buildDestinationPath(entry, classification),
                'reason': classification['rationale'],
                'conflict_policy': 'append_counter'
            }
            actions.append(action)
    return actions

def applyActions(actions: List[Dict]) -> Dict[str, Any]:
    """Apply planned actions to file system."""
    report = {'moved': 0, 'errors': 0, 'details': []}
    # Implementation here
    return report
```

**Create `src/rules.py`:**
```python
"""Static rules, patterns, and MIME type mappings."""

MIME_TO_CATEGORY = {
    'image/': 'Pictures',
    'video/': 'Videos',
    'audio/': 'Music',
    'application/pdf': 'Documents',
    # ... more mappings
}

EXTENSION_PATTERNS = {
    'development': {'.py', '.js', '.java', '.cpp', '.go'},
    'documents': {'.pdf', '.doc', '.docx', '.txt'},
    # ... more patterns
}
```

**Create `src/observability.py`:**
```python
"""Structured logging and metrics."""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

class StructuredLogger:
    def __init__(self, log_path: Path):
        self.log_path = log_path
        self.start_times = {}
    
    def logOperation(self, op: str, from_path: str, to_path: Optional[str] = None,
                    result: str = 'ok', sha256: Optional[str] = None,
                    note: Optional[str] = None) -> None:
        """Log operation in JSON format."""
        duration_ms = None
        if op in self.start_times:
            duration_ms = int((time.time() - self.start_times[op]) * 1000)
            del self.start_times[op]
        
        log_entry = {
            'ts': datetime.utcnow().isoformat() + 'Z',
            'level': 'info' if result == 'ok' else 'error',
            'op': op,
            'from': from_path,
            'result': result
        }
        
        # Add optional fields
        if to_path:
            log_entry['to'] = to_path
        if sha256:
            log_entry['sha256'] = sha256
        if duration_ms:
            log_entry['duration_ms'] = duration_ms
        if note:
            log_entry['note'] = note
        
        with open(self.log_path, 'a') as f:
            f.write(json.dumps(log_entry) + '\n')
```

## Phase 2: Update Data Models

### Step 2.1: Update State Entry Schema
```python
# In src/db_utils.py

import uuid
from typing import Dict, List, Optional
from datetime import datetime
from pathlib import Path

def createStateEntry(file_path: Path, original_path: Optional[Path] = None) -> Dict:
    """Create a state entry with UUID and metadata."""
    stat = file_path.stat()
    
    entry = {
        'id': str(uuid.uuid4()),
        'original_path': str(original_path or file_path),
        'current_path': str(file_path),
        'name': file_path.name,
        'size': stat.st_size,
        'sha256': calculateHash(file_path) if file_path.is_file() else None,
        'is_dir': file_path.is_dir(),
        'meta': {
            'ext': file_path.suffix.lower(),
            'mime': getMimeType(file_path),
            'origin': determineOrigin(file_path)
        }
    }
    return entry

def createStateDatabase(entries: List[Dict], home_path: Path) -> Dict:
    """Create state database with versioning."""
    return {
        'home': str(home_path),
        'created_at': datetime.utcnow().isoformat() + 'Z',
        'entries': entries,
        'version': '1.0.0'
    }
```

### Step 2.2: Add Hash Caching
```python
# In src/db_utils.py

import os
from typing import Dict, Tuple

class HashCache:
    def __init__(self):
        self.cache: Dict[Tuple[int, float], str] = {}
    
    def getHash(self, file_path: Path) -> str:
        """Get hash with caching based on inode and mtime."""
        stat = file_path.stat()
        cache_key = (stat.st_ino, stat.st_mtime)
        
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        hash_value = calculateHash(file_path)
        self.cache[cache_key] = hash_value
        return hash_value
```

## Phase 3: Server Restructuring

### Step 3.1: Create src/server/app.py
```python
"""Main Flask/FastAPI application."""

from flask import Flask, render_template, jsonify
from flask_cors import CORS
import queue

def createApp(organizer=None):
    app = Flask(__name__)
    CORS(app)
    
    # Event queue for SSE
    app.event_queue = queue.Queue()
    app.organizer = organizer
    
    # Import routes
    from .events import init_events
    init_events(app)
    
    return app
```

### Step 3.2: Create src/server/events.py
```python
"""Server-sent events for progress updates."""

from flask import Response
import json
import queue

def init_events(app):
    @app.route('/events')
    def streamEvents():
        def generate():
            q = queue.Queue()
            app.event_queue.put(q)
            
            try:
                while True:
                    event = q.get()
                    yield f"data: {json.dumps(event)}\n\n"
            except GeneratorExit:
                app.event_queue.remove(q)
        
        return Response(generate(), mimetype='text/event-stream')
    
    def pushEvent(event_type: str, target: str, detail: str):
        """Push event to all connected clients."""
        event = {
            'ts': datetime.utcnow().isoformat() + 'Z',
            'kind': event_type,
            'target': target,
            'detail': detail
        }
        
        # Broadcast to all queues
        for q in list(app.event_queue):
            try:
                q.put_nowait(event)
            except:
                pass
    
    app.push_event = pushEvent
```

## Phase 4: Update AI Integration

### Step 4.1: Update AI Prompts
```python
# In src/ai_utils.py

SYSTEM_PROMPT = """You categorize home-directory files into target roots:
Applications, Desktop, Development, Documents, Downloads, Favorites, Games, Music, Pictures, Videos.
NEVER modify repo/app contents. Prefer conservative moves; justify each.
Return strict JSON with: destination_root, subdirs (array), suggested_name (or null), rationale."""

def prepareUserContent(file_info: Dict, sample_text: Optional[str] = None) -> str:
    """Prepare user content in specification format."""
    content = {
        'file': {
            'name': file_info['name'],
            'ext': file_info['meta']['ext'],
            'size': file_info['size'],
            'path': file_info['original_path']
        },
        'metadata': {
            'mime': file_info['meta']['mime'],
            'sha256': file_info.get('sha256', '')
        },
        'parent_context': Path(file_info['original_path']).parent.name + '/'
    }
    
    if sample_text:
        content['sample_text'] = sample_text[:1024]
    
    return json.dumps(content, indent=2)
```

## Phase 5: Testing Structure

### Step 5.1: Create Test Fixtures
```python
# In tests/test_db_utils.py

import unittest
from pathlib import Path
import tempfile
import shutil

class TestDbUtils(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.test_home = Path(self.test_dir) / 'home'
        self.test_home.mkdir()
        
        # Create test structure
        (self.test_home / 'Downloads').mkdir()
        (self.test_home / 'Documents').mkdir()
        
        # Create test files
        test_file = self.test_home / 'Downloads' / 'test.pdf'
        test_file.write_text('test content')
    
    def tearDown(self):
        shutil.rmtree(self.test_dir)
    
    def testHashCalculation(self):
        # Test implementation
        pass
    
    def testStateSnapshot(self):
        # Test implementation
        pass
```

## Migration Considerations

### Handle Old State Files
```python
def loadStateWithMigration(state_path: Path) -> Dict:
    """Load state file with automatic migration."""
    with open(state_path) as f:
        data = json.load(f)
    
    # Check version
    if 'version' not in data:
        # Migrate from old format
        return migrateV0ToV1(data)
    
    return data

def migrateV0ToV1(old_data: Dict) -> Dict:
    """Migrate old state format to v1.0.0."""
    entries = []
    for file_info in old_data.get('files', []):
        entry = {
            'id': str(uuid.uuid4()),
            'original_path': file_info['path'],
            'current_path': file_info['path'],
            'name': file_info['name'],
            'size': file_info['size'],
            'sha256': file_info.get('sha256'),
            'is_dir': file_info.get('is_dir', False),
            'meta': {
                'ext': Path(file_info['name']).suffix.lower(),
                'mime': None,
                'origin': 'unknown'
            }
        }
        entries.append(entry)
    
    return {
        'home': old_data.get('home', str(Path.home())),
        'created_at': old_data.get('timestamp', datetime.utcnow().isoformat() + 'Z'),
        'entries': entries,
        'version': '1.0.0'
    }
```

## Next Steps

1. **Start with Phase 1**: Restructure the project without breaking functionality
2. **Test after each phase**: Ensure existing features still work
3. **Gradual migration**: Update one module at a time
4. **Document changes**: Update README and docstrings as you go
5. **Keep backwards compatibility**: Support old state files during transition
