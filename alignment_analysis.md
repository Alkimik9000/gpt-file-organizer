# Alignment Analysis: Current Implementation vs. Specification

This document analyzes the gaps between the current implementation and the resource specification in `cursor_resources.md`.

## Key Misalignments Found

### 1. Project Structure
**Current:**
```
refactor_master/
├── organize_fs.py
├── ai_utils.py
├── db_utils.py
├── file_analyzer.py
├── logger.py
├── server.py
├── utils.py
└── docs/
```

**Specification Requires:**
```
refactor_master/
├── organize_fs.py
├── src/
│   ├── ai_utils.py
│   ├── db_utils.py
│   ├── fs_utils.py
│   ├── rules.py
│   ├── server/
│   │   ├── app.py
│   │   ├── events.py
│   │   └── views/
│   └── observability.py
└── tests/
    ├── test_db_utils.py
    ├── test_fs_utils.py
    ├── test_revert.py
    └── data/
```

### 2. Data Model Differences

**Current State Model:**
```json
{
  "path": "/path/to/file",
  "name": "file.txt",
  "size": 123,
  "sha256": "hash",
  "modified": "2024-01-01T00:00:00"
}
```

**Spec Requires:**
```json
{
  "id": "uuid-4",
  "original_path": "/path/to/file",
  "current_path": "/new/path/to/file",
  "name": "file.txt",
  "size": 123,
  "sha256": "hash",
  "is_dir": false,
  "meta": {
    "ext": ".txt",
    "mime": "text/plain",
    "origin": "downloads"
  }
}
```

### 3. Logging Format

**Current:** Plain text logging with formatted messages
**Spec Requires:** Line-delimited JSON with specific fields:
```json
{
  "ts": "2025-09-11T11:31:00Z",
  "level": "info",
  "op": "move",
  "from": "/path/from",
  "to": "/path/to",
  "sha256": "...",
  "result": "ok",
  "duration_ms": 23
}
```

### 4. Server Architecture

**Current:** Single `server.py` file with Flask routes
**Spec Requires:** 
- Modular server/ directory
- SSE/WebSocket support for real-time events
- Separate events.py for progress streaming
- views/ directory for UI assets

### 5. Module Responsibilities

**Current `utils.py`** contains mixed utilities
**Spec Requires** separation into:
- `fs_utils.py`: File system operations, conflict resolution
- `rules.py`: Static rules, regex patterns, MIME mappings
- `observability.py`: Structured logging and metrics

### 6. AI Integration

**Current:** Basic OpenAI integration with simple prompts
**Spec Requires:**
- Specific system message format
- Structured user content template
- Expected JSON response format
- Pre-LLM heuristics for common cases

### 7. Missing Features

- UUID-based file tracking
- Caching SHA256 by inode+mtime
- SSE/WebSocket progress streaming
- Proper state versioning
- Comprehensive test fixtures
- CLI verbosity flags (-v/-q)

## Concrete Refactor Suggestions

### Phase 1: Restructure Project (Priority: High)
1. Create `src/` directory
2. Move existing modules to `src/`
3. Create `src/server/` subdirectory
4. Split `utils.py` into specialized modules

### Phase 2: Update Data Models (Priority: High)
1. Add UUID generation for file entries
2. Include both original_path and current_path
3. Add metadata object with MIME, extension, origin
4. Update state database schema with version field

### Phase 3: Implement Proper Logging (Priority: Medium)
1. Create `observability.py` module
2. Implement JSON line logging
3. Add duration tracking for operations
4. Include all required fields from spec

### Phase 4: Enhance Server (Priority: Medium)
1. Restructure server into modular components
2. Add SSE endpoint for progress streaming
3. Create events queue system
4. Separate UI assets into views/

### Phase 5: Improve AI Integration (Priority: Low)
1. Update prompts to match specification
2. Add pre-LLM heuristics
3. Implement proper JSON validation
4. Add sample_text extraction limits

## Recommended Implementation Order

1. **Week 1: Core Restructuring**
   - Reorganize project structure
   - Update imports and dependencies
   - Ensure existing functionality still works

2. **Week 2: Data Model Updates**
   - Implement new JSON schemas
   - Add UUID tracking
   - Update database persistence

3. **Week 3: Logging & Observability**
   - Implement JSON logging
   - Add proper metrics
   - Update all log calls

4. **Week 4: Server Enhancements**
   - Add SSE support
   - Implement event streaming
   - Update UI for real-time updates

5. **Week 5: Testing & Polish**
   - Add comprehensive tests
   - Create test fixtures
   - Update documentation

## Benefits of Alignment

1. **Better Maintainability**: Modular structure makes code easier to understand
2. **Enhanced Tracking**: UUID-based system enables better file tracking
3. **Real-time Updates**: SSE/WebSocket support improves user experience
4. **Structured Logging**: JSON logs enable better debugging and monitoring
5. **Testability**: Separated concerns make unit testing easier

## Backward Compatibility Considerations

- Existing state files will need migration to new format
- Add version detection to handle old vs new state formats
- Provide migration script for existing users
- Maintain CLI interface compatibility
