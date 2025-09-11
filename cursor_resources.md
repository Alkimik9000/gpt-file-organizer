# Cursor Resources – Intelligent, Reversible Home-Directory Organizer

This document centralizes **APIs, conventions, schemas, prompts, and runbooks** so that Cursor (and contributors) can act consistently and safely.

---

## Table of Contents
1. Goals & Guardrails
2. Project Architecture (modules, contracts)
3. Data Models (JSON schemas)
4. Prompts & AI Calling Conventions
5. File Handling & Safety Rules
6. Logging & Observability
7. Web Server/UI Protocol
8. Testing Strategy
9. Dependency Guide & Snippets
10. Reference Library (docs & links)

---

## 1) Goals & Guardrails

**Primary goals**
- Organize `$HOME` into these root folders (exact names):
```
Applications
Desktop
Development
Documents
Downloads
Favorites
Games
Music
Pictures
Videos
```
- Use AI to infer categories, propose renames, and create nested subfolders (e.g., `Documents/Finance/Receipts/2025`).
- **Reversibility**: Snapshot initial state to `db/initial_state.json` (path, size, sha256) and post-org state to `db/organized_state.json`. Support full revert (verify hashes).
- **Web UI** (Flask or FastAPI): live progress, initial vs. current tree, "Revert" button.

**Do not**
- Modify contents inside **application folders**, **git repos**, or **development projects** (files inside remain untouched).  
- Process **hidden/system paths**.  
- Break permissions/ownership.

**Order of operations**
1) Process **top-level** `$HOME` entries first.  
2) Then recurse depth-first into moved items.  

---

## 2) Project Architecture

```
project_root/
├─ organize_fs.py         # entry point (CLI + orchestrator)
├─ src/
│  ├─ ai_utils.py         # LLM calls + classification policy
│  ├─ db_utils.py         # snapshot, load/save JSON, hashing
│  ├─ fs_utils.py         # walkers/movers/conflict resolution
│  ├─ rules.py            # static rules, regexes, MIME maps
│  ├─ server/
│  │  ├─ app.py           # Flask/FastAPI app
│  │  ├─ events.py        # SSE/WebSocket progress push
│  │  └─ views/           # HTML/JS/CSS (simple tree view)
│  └─ observability.py    # logging + metrics (structured)
├─ db/
│  ├─ initial_state.json
│  └─ organized_state.json
├─ logs/
│  └─ actions.log
├─ tests/
│  ├─ test_db_utils.py
│  ├─ test_fs_utils.py
│  ├─ test_revert.py
│  └─ data/               # sample fixtures
└─ docs/
   ├─ cursor_resources.md
   └─ api_contracts.md    # (optional)
```

**Module contracts (high level):**
- `db_utils.snapshot(home_path) -> StateDB`: builds a full tree with `{id, original_path, name, size, sha256, is_dir}`  
- `db_utils.persist(state: StateDB, path: Path)`  
- `db_utils.load(path) -> StateDB`  
- `fs_utils.plan(…) -> list[Action]`: figures out moves/renames only (pure logic)  
- `fs_utils.apply(actions) -> ApplyReport`: performs moves/renames idempotently  
- `ai_utils.classify(FileSample) -> AIPlan`: suggests `{destination_root, subdirs[], new_name?, rationale}`  
- `server.events.push(event: ProgressEvent)`: notifies UI  
- `organize_fs.py`: CLI (`organize`, `revert`, `serve`)

---

## 3) Data Models (JSON Schemas)

**State entry (file or folder)**  
```json
{
  "id": "uuid-4",
  "original_path": "/home/mark/Downloads/invoice.pdf",
  "current_path": "/home/mark/Documents/Finance/Receipts/2025/invoice-2025-03-04.pdf",
  "name": "invoice.pdf",
  "size": 123456,
  "sha256": "hexstring",
  "is_dir": false,
  "meta": {
    "ext": ".pdf",
    "mime": "application/pdf",
    "origin": "downloads"
  }
}
```

**State database**
```json
{
  "home": "/home/mark",
  "created_at": "2025-09-11T11:22:33Z",
  "entries": [/* State entry */],
  "version": "1.0.0"
}
```

**Action (planned move/rename)**
```json
{
  "id": "uuid-of-entry",
  "type": "move",
  "from": "/home/mark/Downloads/invoice.pdf",
  "to": "/home/mark/Documents/Finance/Receipts/2025/invoice-2025-03-04.pdf",
  "reason": "AI: finance receipt, year 2025",
  "conflict_policy": "append_counter"  // or "timestamp"
}
```

**Progress event (server push)**
```json
{
  "ts": "2025-09-11T11:25:00Z",
  "kind": "analyze|move|skip|error|summary",
  "target": "/home/mark/Downloads/invoice.pdf",
  "detail": "Analyzing content (pdf sample 8KB)…"
}
```

---

## 4) Prompts & AI Calling Conventions

**Classification prompt (system message)**
```
You categorize home-directory files into target roots:
Applications, Desktop, Development, Documents, Downloads, Favorites, Games, Music, Pictures, Videos.
NEVER modify repo/app contents. Prefer conservative moves; justify each.
Return strict JSON with: destination_root, subdirs (array), suggested_name (or null), rationale.
```

**User content template**
```json
{
  "file": {
    "name": "invoice.pdf",
    "ext": ".pdf",
    "size": 234567,
    "path": "/home/mark/Downloads/invoice.pdf"
  },
  "metadata": {
    "mime": "application/pdf",
    "magic": "PDF document, version 1.7",
    "sha256": "…"
  },
  "sample_text": "…first 1024 chars…",
  "parent_context": "Downloads/"
}
```

**Expected assistant JSON**
```json
{
  "destination_root": "Documents",
  "subdirs": ["Finance", "Receipts", "2025"],
  "suggested_name": "invoice-2025-03-04.pdf",
  "rationale": "Appears to be a payment receipt dated 2025-03-04"
}
```

**Heuristics before calling LLM**
* If `mime` starts with `image/` → candidate: `Pictures/Year/Month` (confirm via EXIF date if available).
* If git repo detected (`.git/`) → **root = Development**, keep internal tree untouched.
* If binary/unknown and in `Downloads/` with installer signature → candidate: `Applications/Installers`.
* Large files: sample **first/last 4096 bytes** or OCR first page only.

---

## 5) File Handling & Safety Rules

* **Hidden/system**: skip entries starting with `.` or OS-reserved (Windows: `System Volume Information`, etc.).
* **Permissions**: if cannot read/hash, log + skip gracefully.
* **Conflicts**: if `to` exists, use `append_counter` (e.g., `name (2).ext`) or `append_timestamp`.
* **Atomicity**: prefer `shutil.move` and create parents with `exist_ok=True`.
* **Idempotency**: never re-hash unchanged files; cache sha256 by inode+mtime.
* **Revert**: verify `sha256`; if mismatch, warn and ask user in UI (do not overwrite by default).

---

## 6) Logging & Observability

* **File:** `logs/actions.log` (line-delimited JSON).
* **Fields:** `ts, level, op, from, to, result, sha256, duration_ms, note`.
* **Human summary:** final line per run with counts `{moved, skipped, errors}`.
* **CLI verbosity flags:** `-v / -q`.

**Sample log line**
```json
{"ts":"2025-09-11T11:31:00Z","level":"info","op":"move","from":"/home/mark/Downloads/invoice.pdf","to":"/home/mark/Documents/Finance/Receipts/2025/invoice-2025-03-04.pdf","sha256":"…","result":"ok","duration_ms":23}
```

---

## 7) Web Server/UI Protocol

* **Framework**: Flask or FastAPI.
* **Endpoints**
  * `GET /` – UI (tree views + progress area + Revert button)
  * `GET /events` – SSE / WebSocket stream of `ProgressEvent`
  * `POST /revert` – begins revert; streams progress
  * `GET /state` – returns `{initial_tree, current_tree}`

**UI**
* Minimal HTML/JS app rendering two trees:
  * **Initial Tree** from `db/initial_state.json`
  * **Current Tree** from in-memory index of `entries.current_path`
* Progress area shows recent 100 events.

---

## 8) Testing Strategy

**Unit**
* `test_db_utils.py`: hash correctness; snapshot load/save; stable ids.
* `test_fs_utils.py`: conflict resolution; hidden skip; permission errors.
* `test_revert.py`: move → revert → equality by `sha256`.

**Integration**
* On a fixture home (`tests/data/home_fixture/`), run `organize` then `revert`; verify trees identical.

**Smoke**
* Start server; hit `/state` & `/events`; ensure 200 responses.

---

## 9) Dependency Guide & Snippets

### Hashing
```python
import hashlib, pathlib

def sha256_of(path: pathlib.Path, bufsize: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(bufsize), b''):
            h.update(chunk)
    return h.hexdigest()
```

### Hidden detection (POSIX/Windows)
```python
def is_hidden(p: pathlib.Path) -> bool:
    name = p.name
    if name.startswith('.'):
        return True
    # On Windows, use FILE_ATTRIBUTE_HIDDEN if needed (ctypes); fallback to prefix rule.
    return False
```

### MIME via python-magic (optional)
```python
import magic
mime = magic.from_file(str(path), mime=True)
```

### Minimal Flask SSE
```python
from flask import Flask, Response
import queue, json

app = Flask(__name__)
events = queue.Queue()

@app.get("/events")
def stream():
    def gen():
        while True:
            ev = events.get()
            yield f"data: {json.dumps(ev)}\n\n"
    return Response(gen(), mimetype="text/event-stream")
```

---

## 10) Reference Library

### Python Standard Library
* os – https://docs.python.org/3/library/os.html
* pathlib – https://docs.python.org/3/library/pathlib.html
* shutil – https://docs.python.org/3/library/shutil.html
* hashlib – https://docs.python.org/3/library/hashlib.html
* json – https://docs.python.org/3/library/json.html
* logging – https://docs.python.org/3/library/logging.html
* unittest – https://docs.python.org/3/library/unittest.html

### AI & File Analysis
* OpenAI Python API – https://platform.openai.com/docs/api-reference/introduction
* PyMuPDF – https://pymupdf.readthedocs.io/en/latest/
* EasyOCR – https://www.jaided.ai/easyocr/
* Pillow – https://pillow.readthedocs.io/en/stable/
* python-docx – https://python-docx.readthedocs.io/en/latest/
* python-magic – https://github.com/ahupp/python-magic

### Web Server/UI
* Flask – https://flask.palletsprojects.com/en/latest/
* FastAPI – https://fastapi.tiangolo.com/
* websockets – https://websockets.readthedocs.io/en/stable/

### Project Structure & Docs
* Real Python: app layouts – https://realpython.com/python-application-layouts/
* Awesome README – https://github.com/matiassingers/awesome-readme
* PEP 8 – https://peps.python.org/pep-0008/
* Google Python Style Guide – https://google.github.io/styleguide/pyguide.html
* Documenting Python – https://realpython.com/documenting-python-code/

---
