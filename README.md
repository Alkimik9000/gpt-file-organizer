# AI File Organizer 🗂️

![Python](https://img.shields.io/badge/python-3.10%2B-blue?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/flask-2.0%2B-black?logo=flask)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![Last Commit](https://img.shields.io/github/last-commit/alkimik9000/gpt-file-organizer)
![Code Style: Black](https://img.shields.io/badge/code%20style-black-000000.svg)

An intelligent Python application that organizes your file system using AI-powered classification. The tool analyzes file contents, suggests meaningful names and folder structures, and provides a beautiful web interface for monitoring progress. All changes are reversible!

📚 **[View Complete Project Specification](docs/cursor_resources.md)** - Comprehensive documentation including architecture, data models, and implementation guidelines.

## Features 🚀

- **AI-Powered Organization**: Uses OpenAI GPT-4 to analyze file contents and suggest optimal organization
- **Content Analysis**: Extracts text from PDFs, Word documents, images (OCR), and more
- **Smart Categorization**: Automatically sorts files into predefined categories (Documents, Pictures, Videos, etc.)
- **Reversible Changes**: Complete state capture before and after organization with one-click revert
- **Web UI**: Real-time progress monitoring with file tree visualization
- **Safe Operation**: Skips system files, hidden files, and development projects
- **Cross-Platform**: Works on Linux, macOS, and Windows
- **Dry Run Mode**: Preview changes without actually moving files
- **Comprehensive Logging**: Every action is logged for transparency

## Installation 📦

1. **Clone the repository**:
```bash
git clone https://github.com/yourusername/refactor_master.git
cd refactor_master
```

2. **Create a virtual environment** (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Set up OpenAI API key**:
```bash
export OPENAI_API_KEY='your-api-key-here'  # On Windows: set OPENAI_API_KEY=your-api-key-here
```

Or create a `.env` file:
```
OPENAI_API_KEY=your-api-key-here
```

## Usage 🎯

### Basic Usage

Organize your home directory:
```bash
python organize_fs.py
```

Organize a specific directory:
```bash
python organize_fs.py /path/to/directory
```

### Command Line Options

```bash
python organize_fs.py [path] [options]

Options:
  --api-key KEY     OpenAI API key (overrides environment variable)
  --dry-run         Preview changes without moving files
  --no-ui           Run without web interface
  --revert          Revert previous organization
```

### Examples

**Dry run to preview changes**:
```bash
python organize_fs.py ~/Downloads --dry-run
```

**Organize without web UI**:
```bash
python organize_fs.py ~/Documents --no-ui
```

**Revert previous organization**:
```bash
python organize_fs.py --revert
```

## Project Structure 📁

```
refactor_master/
├── organize_fs.py      # Main entry point
├── ai_utils.py         # AI integration and file classification
├── db_utils.py         # State management and file tracking
├── file_analyzer.py    # Content extraction from various file types
├── server.py           # Flask web server and UI
├── logger.py           # Logging utilities
├── utils.py            # Shared utility functions
├── requirements.txt    # Python dependencies
├── README.md           # This file
├── .gitignore         # Git ignore rules
├── db/                # Database files (created at runtime)
│   ├── initial_state.json
│   └── organized_state.json
└── logs/              # Log files (created at runtime)
    └── actions.log
```

## How It Works 🔧

1. **Initial Scan**: Captures the current state of your file system with SHA-256 hashes
2. **Content Analysis**: Extracts text/content from files using appropriate libraries
3. **AI Classification**: Sends content to OpenAI for intelligent categorization
4. **Organization**: Moves files to suggested locations with meaningful names
5. **State Capture**: Saves the final state for potential reversion
6. **Web Monitoring**: Real-time progress updates through a local web server

## Folder Structure 📂

Files are organized into these root categories:

- **Applications**: Executables, installers, app packages
- **Desktop**: Desktop files and shortcuts
- **Development**: Code projects, scripts, repositories
- **Documents**: PDFs, Word docs, text files, spreadsheets
- **Downloads**: Temporary downloads, incomplete files
- **Favorites**: Bookmarked or starred items
- **Games**: Game files, ROMs, game-related content
- **Music**: Audio files, playlists, podcasts
- **Pictures**: Images, photos, screenshots
- **Videos**: Video files, movies, recordings

AI creates intelligent subfolders based on content (e.g., `Documents/Finance/Receipts/2025/`)

## Safety Features 🛡️

- **No Modification of Dev Projects**: Detects and skips git repositories, npm projects, etc.
- **Hidden Files Protected**: System and hidden files are never touched
- **Hash Verification**: File integrity checked via SHA-256 before and after moves
- **Permission Handling**: Gracefully handles permission errors
- **Atomic Operations**: All changes can be reverted to original state

## Web Interface 🌐

The web UI (http://localhost:5000) provides:

- Real-time progress tracking
- Visual file tree comparison (before/after)
- Live action logs
- Statistics dashboard
- One-click revert button

## Troubleshooting 🔍

**Issue**: "OpenAI API key not found"
- Solution: Set the `OPENAI_API_KEY` environment variable or use `--api-key` flag

**Issue**: "Permission denied" errors
- Solution: Run with appropriate permissions or skip protected directories

**Issue**: Web UI not opening
- Solution: Check if port 5000 is available or use `--no-ui` flag

**Issue**: Files not being organized
- Solution: Check logs in `logs/actions.log` for detailed error messages

## Contributing 🤝

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Follow the existing code style (camelCase functions, snake_case variables)
4. Add type annotations
5. Test thoroughly
6. Submit a pull request

## License 📄

MIT License - see LICENSE file for details

## Reference Resources 📚

Python Standard Library:
- [os module](https://docs.python.org/3/library/os.html)
- [pathlib](https://docs.python.org/3/library/pathlib.html)
- [shutil](https://docs.python.org/3/library/shutil.html)
- [hashlib](https://docs.python.org/3/library/hashlib.html)
- [json](https://docs.python.org/3/library/json.html)

AI & File Analysis:
- [OpenAI Python API](https://platform.openai.com/docs/api-reference/introduction)
- [PyMuPDF docs](https://pymupdf.readthedocs.io/en/latest/)
- [EasyOCR docs](https://www.jaided.ai/easyocr/)
- [Pillow docs](https://pillow.readthedocs.io/en/stable/)
- [python-docx docs](https://python-docx.readthedocs.io/en/latest/)

Web Server/UI:
- [Flask documentation](https://flask.palletsprojects.com/en/latest/)
- [FastAPI documentation](https://fastapi.tiangolo.com/)
- [Python websockets](https://websockets.readthedocs.io/en/stable/)
