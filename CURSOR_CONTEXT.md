# Cursor Context

This project implements an AI-powered file organization system for intelligently restructuring home directories.

## Primary Documentation

The comprehensive project specification, including architecture, data models, prompts, and implementation guidelines, is maintained in:

📁 **[docs/cursor_resources.md](docs/cursor_resources.md)**

Please refer to that document for:
- Project goals and guardrails
- Module architecture and contracts
- JSON schemas for data models
- AI prompts and classification rules
- Safety guidelines and file handling rules
- Testing strategy and code snippets

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Set OpenAI API key
export OPENAI_API_KEY='your-key-here'

# Run organizer
python organize_fs.py ~/Documents --dry-run
```

## Key Principles

1. **Reversibility**: All operations can be undone
2. **Safety**: Never modify dev projects or system files
3. **AI-Driven**: Smart classification based on content analysis
4. **Transparent**: Comprehensive logging of all actions
