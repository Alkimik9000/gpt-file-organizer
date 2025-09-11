"""
Main file organization script that orchestrates the entire process.
"""

import argparse
import shutil
import sys
import threading
import time
import webbrowser
from pathlib import Path
from typing import List, Dict, Optional, Tuple

from logger import logger
from db_utils import FileSystemDatabase
from ai_utils import AIOrganizer
from utils import (
    createRootFolders, resolveNameConflict, shouldSkipDirectory,
    sanitizePath
)


class FileOrganizer:
    """Main file organization orchestrator."""
    
    def __init__(self, base_path: Path, api_key: Optional[str] = None, 
                 dry_run: bool = False, web_ui: bool = True):
        self.base_path = sanitizePath(str(base_path))
        self.dry_run = dry_run
        self.web_ui = web_ui
        
        # Initialize components
        self.db = FileSystemDatabase()
        self.ai_organizer = AIOrganizer(api_key)
        
        # Statistics
        self.stats = {
            "files_processed": 0,
            "files_moved": 0,
            "files_renamed": 0,
            "errors": 0,
            "skipped": 0
        }
        
        # Progress tracking for UI
        self.current_file = None
        self.progress_percentage = 0
        self.is_running = False
        
        logger.info(f"FileOrganizer initialized for: {self.base_path}")
        if self.dry_run:
            logger.info("Running in DRY RUN mode - no files will be moved")
    
    def organizeDirectory(self) -> Dict:
        """Main method to organize the directory."""
        try:
            self.is_running = True
            
            # Step 1: Create root folders
            logger.info("Creating root folder structure...")
            createRootFolders(self.base_path)
            
            # Step 2: Capture initial state
            logger.info("Capturing initial file system state...")
            self.db.captureInitialState(self.base_path)
            
            # Step 3: Start web UI in background if enabled
            if self.web_ui:
                self._startWebUI()
            
            # Step 4: Process files
            logger.info("Starting file organization...")
            self._processFiles()
            
            # Step 5: Capture organized state
            logger.info("Capturing organized file system state...")
            self.db.captureOrganizedState(self.base_path)
            
            # Step 6: Report results
            self._reportResults()
            
            self.is_running = False
            return self.stats
            
        except Exception as e:
            logger.error(f"Fatal error during organization: {str(e)}")
            self.is_running = False
            raise
    
    def _processFiles(self) -> None:
        """Process all files in the directory."""
        # Get all files to process
        files_to_process = self._collectFiles()
        total_files = len(files_to_process)
        
        logger.info(f"Found {total_files} files to process")
        
        for index, file_path in enumerate(files_to_process):
            self.current_file = str(file_path)
            self.progress_percentage = int((index / total_files) * 100)
            
            try:
                self._processFile(file_path)
                self.stats["files_processed"] += 1
            except Exception as e:
                logger.error(f"Error processing {file_path}: {str(e)}")
                self.stats["errors"] += 1
    
    def _collectFiles(self) -> List[Path]:
        """Collect all files that should be processed."""
        files = []
        
        for item in self.base_path.rglob('*'):
            # Skip if not a file
            if not item.is_file():
                continue
            
            # Skip hidden files
            if item.name.startswith('.'):
                continue
            
            # Skip if in a directory that should be skipped
            should_skip = False
            for parent in item.parents:
                if parent == self.base_path:
                    break
                if shouldSkipDirectory(parent):
                    should_skip = True
                    break
            
            if should_skip:
                continue
            
            # Skip if already in correct root folder
            relative_path = item.relative_to(self.base_path)
            if len(relative_path.parts) > 1:
                root_folder = relative_path.parts[0]
                if root_folder in {"Applications", "Desktop", "Development", 
                                 "Documents", "Downloads", "Favorites", 
                                 "Games", "Music", "Pictures", "Videos"}:
                    continue
            
            files.append(item)
        
        return files
    
    def _processFile(self, file_path: Path) -> None:
        """Process a single file."""
        logger.info(f"Processing: {file_path}")
        
        # Get AI classification
        classification = self.ai_organizer.classifyFile(file_path)
        
        # Determine destination
        dest_root = self.base_path / classification["root_folder"]
        dest_path = dest_root
        
        # Create subfolder structure
        for subfolder in classification["sub_folders"]:
            dest_path = dest_path / subfolder
        
        # Add filename
        new_filename = classification["suggested_name"]
        dest_file = dest_path / new_filename
        
        # Check if file needs to be moved
        if file_path.parent == dest_path and file_path.name == new_filename:
            logger.info(f"File already in correct location: {file_path}")
            self.stats["skipped"] += 1
            return
        
        # Resolve naming conflicts
        dest_file = resolveNameConflict(dest_file)
        
        # Log the action
        logger.logAction(
            "ORGANIZE",
            str(file_path),
            str(dest_file),
            reason=classification["reasoning"]
        )
        
        # Move file (unless dry run)
        if not self.dry_run:
            try:
                # Create destination directory
                dest_path.mkdir(parents=True, exist_ok=True)
                
                # Move the file
                shutil.move(str(file_path), str(dest_file))
                
                self.stats["files_moved"] += 1
                if file_path.name != new_filename:
                    self.stats["files_renamed"] += 1
                    
            except Exception as e:
                logger.error(f"Failed to move {file_path}: {str(e)}")
                self.stats["errors"] += 1
        else:
            logger.info(f"DRY RUN: Would move {file_path} -> {dest_file}")
            self.stats["files_moved"] += 1
    
    def _startWebUI(self) -> None:
        """Start the web UI server in a background thread."""
        def runServer():
            try:
                # Import here to avoid circular dependencies
                from server import createApp
                app = createApp(self)
                
                # Open browser after short delay
                def openBrowser():
                    time.sleep(1.5)
                    webbrowser.open('http://localhost:5000')
                
                browser_thread = threading.Thread(target=openBrowser)
                browser_thread.daemon = True
                browser_thread.start()
                
                # Run Flask app
                app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)
            except Exception as e:
                logger.error(f"Failed to start web UI: {str(e)}")
        
        server_thread = threading.Thread(target=runServer)
        server_thread.daemon = True
        server_thread.start()
        
        logger.info("Web UI started at http://localhost:5000")
    
    def _reportResults(self) -> None:
        """Report organization results."""
        logger.info("=" * 60)
        logger.info("ORGANIZATION COMPLETE")
        logger.info("=" * 60)
        logger.info(f"Files processed: {self.stats['files_processed']}")
        logger.info(f"Files moved: {self.stats['files_moved']}")
        logger.info(f"Files renamed: {self.stats['files_renamed']}")
        logger.info(f"Files skipped: {self.stats['skipped']}")
        logger.info(f"Errors: {self.stats['errors']}")
        logger.info("=" * 60)
    
    def revertChanges(self) -> Tuple[int, int]:
        """Revert all changes made during organization."""
        logger.info("Starting revert process...")
        moved_count, error_count = self.db.revertToInitialState(dry_run=self.dry_run)
        logger.info(f"Revert complete: {moved_count} files restored, {error_count} errors")
        return moved_count, error_count


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="AI-powered file organization tool"
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=str(Path.home()),
        help="Path to organize (default: home directory)"
    )
    parser.add_argument(
        "--api-key",
        help="OpenAI API key (or set OPENAI_API_KEY env var)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulate organization without moving files"
    )
    parser.add_argument(
        "--no-ui",
        action="store_true",
        help="Run without web UI"
    )
    parser.add_argument(
        "--revert",
        action="store_true",
        help="Revert previous organization"
    )
    
    args = parser.parse_args()
    
    # Validate path
    target_path = Path(args.path).resolve()
    if not target_path.exists():
        print(f"Error: Path '{target_path}' does not exist")
        sys.exit(1)
    
    if not target_path.is_dir():
        print(f"Error: Path '{target_path}' is not a directory")
        sys.exit(1)
    
    # Initialize organizer
    organizer = FileOrganizer(
        base_path=target_path,
        api_key=args.api_key,
        dry_run=args.dry_run,
        web_ui=not args.no_ui
    )
    
    try:
        if args.revert:
            # Revert mode
            organizer.revertChanges()
        else:
            # Organization mode
            organizer.organizeDirectory()
            
            # Keep running if web UI is active
            if not args.no_ui:
                print("\nWeb UI is running at http://localhost:5000")
                print("Press Ctrl+C to stop...")
                try:
                    while True:
                        time.sleep(1)
                except KeyboardInterrupt:
                    print("\nShutting down...")
                    
    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
        sys.exit(0)
    except Exception as e:
        print(f"\nError: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
