# GPT File Organizer

<p align="center">
  <strong>AI-powered file system organizer with PDF/DOCX/OCR content analysis, live Web UI, and 1-click reversible state snapshots.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/Web%20UI-Flask-000000?logo=flask&logoColor=white" alt="Flask"/>
  <img src="https://img.shields.io/badge/AI-OpenAI%20API-412991?logo=openai&logoColor=white" alt="OpenAI API"/>
  <img src="https://img.shields.io/badge/License-MIT-green" alt="MIT License"/>
</p>

---

## Overview

**GPT File Organizer** inspects actual file contents — including **PDFs, Word documents, and images via OCR** — uses OpenAI models to propose clean folder hierarchies and filenames, and streams progress in a live Flask web UI. Every organization pass records a full state snapshot so changes can be **reverted in one click**.

---

## Architecture

```mermaid
flowchart LR
    FS["Target Directory"] --> AN["file_analyzer.py<br/>(PDF · DOCX · OCR · Metadata)"]
    AN --> AI["ai_utils.py<br/>(OpenAI Classification)"]
    AI --> PLAN["organize_fs.py<br/>(Dry-Run / Move Planner)"]
    PLAN --> DB["db_utils.py<br/>(State Snapshots &amp; Revert)"]
    PLAN --> UI["server.py<br/>(Live Flask Web UI)"]
```

---

## Key Features

- **Content-Aware Classification:** Reads inside PDFs, `.docx` files, and images (OCR) rather than relying only on filenames.
- **Reversible Snapshots:** Captures pre- and post-move state in `db_utils.py` so any run can be rolled back cleanly (`--revert`).
- **Safety-First Defaults:** Supports `--dry-run` previews and automatically skips hidden files, system directories, and active dev repositories.
- **Live Web UI:** Real-time progress monitoring via `server.py` (or headless via `--no-ui`).

---

## Quickstart

```bash
git clone https://github.com/Alkimik9000/gpt-file-organizer.git
cd gpt-file-organizer

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

export OPENAI_API_KEY="your-api-key-here"
```

### Usage

```bash
# Preview changes without moving any files
python organize_fs.py /path/to/directory --dry-run

# Organize with live Web UI
python organize_fs.py /path/to/directory

# Revert the previous organization run
python organize_fs.py --revert
```

---

## Project Structure

```text
├── organize_fs.py     # CLI entry point & orchestration
├── file_analyzer.py   # PDF, DOCX, and OCR content extraction
├── ai_utils.py        # OpenAI classification & naming logic
├── db_utils.py        # Snapshot persistence & rollback engine
├── server.py          # Live Flask Web UI
├── logger.py          # Structured action logging
└── test_setup.py      # Environment & setup verification
```
