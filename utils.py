"""
Shared utility functions for the file organizer project.
"""

import os
import re
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

from logger import logger


def getSafeFileName(name: str) -> str:
    """
    Convert a string to a safe filename by removing/replacing invalid characters.
    """
    # Replace invalid characters with underscores
    safe_name = re.sub(r'[<>:"/\\|?*]', '_', name)
    
    # Remove leading/trailing spaces and dots
    safe_name = safe_name.strip('. ')
    
    # Ensure non-empty name
    if not safe_name:
        safe_name = "unnamed"
    
    return safe_name


def resolveNameConflict(file_path: Path) -> Path:
    """
    Resolve naming conflicts by appending a counter or timestamp.
    """
    if not file_path.exists():
        return file_path
    
    base_path = file_path.parent
    stem = file_path.stem
    suffix = file_path.suffix
    
    # Try counter approach first
    counter = 1
    while counter < 100:
        new_name = f"{stem}_{counter}{suffix}"
        new_path = base_path / new_name
        if not new_path.exists():
            return new_path
        counter += 1
    
    # Fall back to timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    new_name = f"{stem}_{timestamp}{suffix}"
    return base_path / new_name


def getFileCategory(file_path: Path) -> str:
    """
    Determine the general category of a file based on its extension.
    """
    extension = file_path.suffix.lower()
    
    # Define category mappings
    categories = {
        "Documents": {".pdf", ".doc", ".docx", ".txt", ".odt", ".rtf", ".tex", ".md"},
        "Pictures": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".ico", ".tiff", ".webp"},
        "Videos": {".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm", ".m4v", ".mpg"},
        "Music": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma", ".m4a", ".opus"},
        "Applications": {".exe", ".msi", ".app", ".deb", ".rpm", ".dmg", ".pkg", ".appimage"},
        "Development": {".py", ".js", ".java", ".cpp", ".c", ".h", ".cs", ".php", ".rb", ".go"},
        "Games": {".rom", ".iso", ".nds", ".gb", ".gba", ".nes", ".snes"},
        "Downloads": {".part", ".crdownload", ".tmp", ".temp"}
    }
    
    for category, extensions in categories.items():
        if extension in extensions:
            return category
    
    # Default category for unknown files
    return "Documents"


def createRootFolders(base_path: Path) -> List[Path]:
    """
    Create the standard root folders for organization.
    """
    root_folders = [
        "Applications",
        "Desktop", 
        "Development",
        "Documents",
        "Downloads",
        "Favorites",
        "Games",
        "Music",
        "Pictures",
        "Videos"
    ]
    
    created_folders = []
    for folder_name in root_folders:
        folder_path = base_path / folder_name
        folder_path.mkdir(exist_ok=True)
        created_folders.append(folder_path)
        logger.info(f"Created/verified folder: {folder_path}")
    
    return created_folders


def isDevProject(path: Path) -> bool:
    """
    Check if a directory is a development project (git repo, npm project, etc).
    """
    if not path.is_dir():
        return False
    
    # Check for common project indicators
    dev_indicators = [
        ".git",
        "package.json",
        "requirements.txt",
        "setup.py",
        "Cargo.toml",
        "go.mod",
        "pom.xml",
        "build.gradle",
        ".project",
        "Makefile",
        "CMakeLists.txt"
    ]
    
    for indicator in dev_indicators:
        if (path / indicator).exists():
            return True
    
    return False


def shouldSkipDirectory(dir_path: Path) -> bool:
    """
    Determine if a directory should be skipped during organization.
    """
    # Skip hidden directories
    if dir_path.name.startswith('.'):
        return True
    
    # Skip system directories
    skip_dirs = {
        'node_modules',
        '__pycache__',
        '.venv',
        'venv',
        'env',
        'build',
        'dist',
        '.git',
        '.svn',
        '.hg'
    }
    
    if dir_path.name in skip_dirs:
        return True
    
    # Skip if it's a dev project
    if isDevProject(dir_path):
        return True
    
    return False


def getHumanReadableSize(size_bytes: int) -> str:
    """
    Convert bytes to human-readable format.
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"


def extractFileMetadata(file_path: Path) -> dict:
    """
    Extract basic metadata from a file.
    """
    try:
        stat = file_path.stat()
        return {
            "size": stat.st_size,
            "size_readable": getHumanReadableSize(stat.st_size),
            "modified": datetime.fromtimestamp(stat.st_mtime),
            "created": datetime.fromtimestamp(stat.st_ctime),
            "extension": file_path.suffix.lower(),
            "mime_type": None  # Would need python-magic for this
        }
    except Exception as e:
        logger.error(f"Error extracting metadata from {file_path}: {str(e)}")
        return {}


def sanitizePath(path: str) -> Path:
    """
    Sanitize and validate a file path.
    """
    # Convert to Path object
    path_obj = Path(path)
    
    # Resolve to absolute path
    try:
        path_obj = path_obj.resolve()
    except:
        # If resolve fails, try to work with what we have
        pass
    
    return path_obj
