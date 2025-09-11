"""
Database utilities for capturing and restoring file system state.
"""

import hashlib
import json
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from logger import logger


class FileSystemDatabase:
    """Manages file system state capture and restoration."""
    
    def __init__(self, db_dir: str = "db"):
        self.db_dir = Path(db_dir)
        self.db_dir.mkdir(exist_ok=True)
        self.initial_state_file = self.db_dir / "initial_state.json"
        self.organized_state_file = self.db_dir / "organized_state.json"
    
    def calculateFileHash(self, file_path: Path) -> Optional[str]:
        """Calculate SHA-256 hash of a file."""
        if not file_path.is_file():
            return None
        
        try:
            sha256_hash = hashlib.sha256()
            with open(file_path, "rb") as f:
                # Read in chunks to handle large files
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            return sha256_hash.hexdigest()
        except (OSError, PermissionError) as e:
            logger.error(f"Error hashing file {file_path}: {str(e)}")
            return None
    
    def shouldSkipFile(self, file_path: Path) -> bool:
        """Check if a file should be skipped (hidden/system files)."""
        # Skip hidden files (starting with .)
        if file_path.name.startswith('.'):
            return True
        
        # Skip system files on Windows
        if os.name == 'nt':
            import stat
            try:
                attrs = os.stat(file_path).st_file_attributes
                if attrs & stat.FILE_ATTRIBUTE_SYSTEM or attrs & stat.FILE_ATTRIBUTE_HIDDEN:
                    return True
            except:
                pass
        
        return False
    
    def captureFileInfo(self, file_path: Path) -> Optional[Dict]:
        """Capture information about a single file."""
        try:
            if not file_path.exists() or self.shouldSkipFile(file_path):
                return None
            
            stat_info = file_path.stat()
            
            file_info = {
                "path": str(file_path.absolute()),
                "name": file_path.name,
                "size": stat_info.st_size,
                "modified": datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
                "is_file": file_path.is_file(),
                "is_dir": file_path.is_dir()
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
    
    def captureDirectoryState(self, root_path: Path, max_depth: Optional[int] = None) -> List[Dict]:
        """Recursively capture state of a directory."""
        state = []
        
        def _capture_recursive(path: Path, current_depth: int = 0):
            if max_depth is not None and current_depth > max_depth:
                return
            
            try:
                for item in path.iterdir():
                    if self.shouldSkipFile(item):
                        continue
                    
                    file_info = self.captureFileInfo(item)
                    if file_info:
                        state.append(file_info)
                    
                    # Recurse into directories
                    if item.is_dir() and not item.is_symlink():
                        # Skip certain directories
                        skip_dirs = {'.git', 'node_modules', '__pycache__', '.venv', 'venv'}
                        if item.name not in skip_dirs:
                            _capture_recursive(item, current_depth + 1)
                            
            except (OSError, PermissionError) as e:
                logger.error(f"Error accessing directory {path}: {str(e)}")
        
        _capture_recursive(root_path)
        return state
    
    def saveState(self, state: List[Dict], state_type: str = "initial") -> Path:
        """Save captured state to JSON file."""
        output_file = self.initial_state_file if state_type == "initial" else self.organized_state_file
        
        with open(output_file, 'w') as f:
            json.dump({
                "timestamp": datetime.now().isoformat(),
                "type": state_type,
                "files": state
            }, f, indent=2)
        
        logger.info(f"Saved {state_type} state to {output_file}")
        return output_file
    
    def loadState(self, state_type: str = "initial") -> Optional[Dict]:
        """Load state from JSON file."""
        state_file = self.initial_state_file if state_type == "initial" else self.organized_state_file
        
        if not state_file.exists():
            logger.error(f"State file {state_file} does not exist")
            return None
        
        try:
            with open(state_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading state from {state_file}: {str(e)}")
            return None
    
    def captureInitialState(self, root_path: Path) -> Path:
        """Capture initial state of the file system."""
        logger.info(f"Capturing initial state of {root_path}")
        state = self.captureDirectoryState(root_path)
        return self.saveState(state, "initial")
    
    def captureOrganizedState(self, root_path: Path) -> Path:
        """Capture organized state of the file system."""
        logger.info(f"Capturing organized state of {root_path}")
        state = self.captureDirectoryState(root_path)
        return self.saveState(state, "organized")
    
    def verifyFileIntegrity(self, file_path: Path, expected_hash: str) -> bool:
        """Verify file integrity by comparing hashes."""
        current_hash = self.calculateFileHash(file_path)
        return current_hash == expected_hash
    
    def revertToInitialState(self, dry_run: bool = False) -> Tuple[int, int]:
        """Revert file system to initial state."""
        initial_data = self.loadState("initial")
        organized_data = self.loadState("organized")
        
        if not initial_data or not organized_data:
            logger.error("Cannot revert: missing state data")
            return 0, 0
        
        initial_files = {f["path"]: f for f in initial_data["files"] if f.get("is_file")}
        organized_files = {f["path"]: f for f in organized_data["files"] if f.get("is_file")}
        
        moved_count = 0
        error_count = 0
        
        # Find files that were moved
        for org_path, org_info in organized_files.items():
            org_hash = org_info.get("sha256")
            if not org_hash:
                continue
            
            # Find matching file in initial state by hash
            for init_path, init_info in initial_files.items():
                if init_info.get("sha256") == org_hash and init_path != org_path:
                    # This file was moved
                    try:
                        if not dry_run:
                            # Create parent directories if needed
                            Path(init_path).parent.mkdir(parents=True, exist_ok=True)
                            
                            # Move file back
                            shutil.move(org_path, init_path)
                            logger.logAction("REVERT", org_path, init_path, 
                                           reason="Restoring to initial location")
                        else:
                            logger.info(f"Would revert: {org_path} -> {init_path}")
                        
                        moved_count += 1
                        break
                        
                    except Exception as e:
                        logger.error(f"Error reverting {org_path}: {str(e)}")
                        error_count += 1
        
        logger.info(f"Revert complete: {moved_count} files moved, {error_count} errors")
        return moved_count, error_count
