# GPT File Organizer

<p align="center">
  <strong>Content-aware AI document organizer (PDF, DOCX, and OCR) with a live Flask web UI and 1-click reversible state snapshots.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/Web%20UI-Flask-000000?logo=flask&logoColor=white" alt="Flask"/>
  <img src="https://img.shields.io/badge/AI-OpenAI%20API-412991?logo=openai&logoColor=white" alt="OpenAI API"/>
  <img src="https://img.shields.io/badge/License-MIT-blue" alt="MIT License"/>
</p>

---

## Overview

Unstructured folders of PDFs, contracts, Word documents, and scanned images slow down every operations and onboarding team. **GPT File Organizer** extracts actual document contents (PDF text, DOCX paragraphs, and OCR for images), proposes clean folder structures and filenames via OpenAI models, and streams live status in a browser UI.

**Safety First:** Every organization run records a deterministic state snapshot before moving a single file, enabling complete **1-click rollback** if you want to revert changes.

---

## Key Capabilities

- **Content-Based Classification:** Reads inside PDFs, Word docs, and scanned images (OCR) rather than guessing from cryptic filenames.
- **1-Click Reversible Snapshots:** Stores before/after move manifests in SQLite so any run can be undone safely.
- **Live Browser Control Panel:** Lightweight Flask web UI for selecting target directories, previewing plans, and monitoring execution.
- **Clean Local Configuration:** Copy `env.example` to `.env` with your own OpenAI API key; zero secrets committed.

---

## Quick Start

