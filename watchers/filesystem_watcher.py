"""
File System Watcher - Monitors specified directories for file changes
Part of Personal AI Employee - Gold Tier
"""

import os
import sys
import json
import time
import hashlib
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List, Any, Set
from dataclasses import dataclass, asdict, field

from watchdog.observers import Observer
from watchdog.events import (
    FileSystemEventHandler, 
    FileCreatedEvent, 
    FileModifiedEvent, 
    FileDeletedEvent, 
    FileMovedEvent
)
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('filesystem_watcher')

# Vault paths
VAULT_BASE = Path(__file__).parent.parent / 'vault'
NEEDS_ACTION_PATH = VAULT_BASE / 'Needs_Action'
LOGS_PATH = VAULT_BASE / 'Logs'

# Ensure directories exist
NEEDS_ACTION_PATH.mkdir(parents=True, exist_ok=True)
LOGS_PATH.mkdir(parents=True, exist_ok=True)


@dataclass
class FileEvent:
    """Represents a file system event"""
    id: str
    event_type: str  # 'created', 'modified', 'deleted', 'moved'
    src_path: str
    dest_path: Optional[str]
    file_size: int
    file_hash: Optional[str]
    timestamp: str
    watched_directory: str
    file_extension: str
    is_important: bool
    processed: bool = False
    action_required: bool = False
    priority: str = "normal"


class FileEventHandler(FileSystemEventHandler):
    """Handles file system events"""
    
    def __init__(self, watcher: 'FileSystemWatcher'):
        super().__init__()
        self.watcher = watcher
    
    def _handle_event(self, event_type: str, src_path: str, dest_path: Optional[str] = None):
        """Handle any file system event"""
        try:
            # Skip hidden files and temporary files
            src_name = os.path.basename(src_path)
            if src_name.startswith('.') or src_name.startswith('~'):
                return
            
            # Skip common temp/extensions
            skip_extensions = {'.tmp', '.temp', '.swp', '.bak', '.crdownload'}
            ext = Path(src_path).suffix.lower()
            if ext in skip_extensions:
                return
            
            # Calculate file hash if file exists
            file_hash = None
            file_size = 0
            
            if os.path.exists(src_path):
                try:
                    file_size = os.path.getsize(src_path)
                    file_hash = self.watcher.calculate_hash(src_path)
                except Exception as e:
                    logger.warning(f"Could not calculate hash for {src_path}: {e}")
            
            # Determine if file is important
            important_extensions = {'.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', 
                                   '.txt', '.md', '.json', '.xml', '.csv'}
            important_keywords = ['invoice', 'contract', 'agreement', 'report', 'proposal', 
                                 'budget', 'quote', 'order', 'receipt']
            
            is_important = (ext in important_extensions or 
                          any(kw in src_name.lower() for kw in important_keywords))
            
            # Determine priority
            priority = 'low'
            if is_important:
                priority = 'normal'
            if event_type == 'created' and is_important:
                priority = 'high'
            
            # Create event
            event_id = f"{event_type}_{int(time.time() * 1000)}_{hash(src_path)}"
            
            file_event = FileEvent(
                id=event_id,
                event_type=event_type,
                src_path=src_path,
                dest_path=dest_path,
                file_size=file_size,
                file_hash=file_hash,
                timestamp=datetime.now().isoformat(),
                watched_directory=self.watcher.get_watched_dir_for_path(src_path),
                file_extension=ext,
                is_important=is_important,
                action_required=is_important and event_type == 'created',
                priority=priority
            )
            
            # Process event
            self.watcher.process_event(file_event)
            
        except Exception as e:
            logger.error(f"Error handling file event: {e}")
    
    def on_created(self, event):
        if not event.is_directory:
            self._handle_event('created', str(event.src_path))
    
    def on_modified(self, event):
        if not event.is_directory:
            self._handle_event('modified', str(event.src_path))
    
    def on_deleted(self, event):
        if not event.is_directory:
            self._handle_event('deleted', str(event.src_path))
    
    def on_moved(self, event):
        if not event.is_directory:
            self._handle_event('moved', str(event.src_path), str(event.dest_path))


class FileSystemWatcher:
    """Watches file system directories for changes"""
    
    def __init__(self):
        # Get directories to watch from environment
        watch_dirs_str = os.getenv('FILESYSTEM_WATCH_DIRS', '')
        self.watch_directories = [
            d.strip() for d in watch_dirs_str.split(',') if d.strip()
        ]
        
        # Default directories if none specified
        if not self.watch_directories:
            self.watch_directories = [
                str(Path.home() / 'Downloads'),
                str(Path.home() / 'Documents'),
            ]
        
        self.poll_interval = int(os.getenv('FILESYSTEM_POLL_INTERVAL', '5'))
        self.running = False
        self.observer = None
        self.processed_events: Set[str] = set()
        self.event_handler = FileEventHandler(self)
        
    def get_watched_dir_for_path(self, path: str) -> str:
        """Get which watched directory contains the given path"""
        for watch_dir in self.watch_directories:
            if str(path).startswith(watch_dir):
                return watch_dir
        return ''
    
    def calculate_hash(self, file_path: str) -> Optional[str]:
        """Calculate SHA256 hash of a file"""
        try:
            sha256_hash = hashlib.sha256()
            with open(file_path, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            return sha256_hash.hexdigest()
        except Exception as e:
            logger.error(f"Error calculating hash: {e}")
            return None
    
    def _save_to_vault(self, event: FileEvent) -> str:
        """Save file event to vault"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"file_{event.event_type}_{timestamp}_{event.id[:8]}.json"
            filepath = NEEDS_ACTION_PATH / filename
            
            event_data = asdict(event)
            event_data['watched_at'] = datetime.now().isoformat()
            event_data['watcher'] = 'filesystem_watcher'
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(event_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Saved file event to vault: {filename}")
            return str(filepath)
            
        except Exception as e:
            logger.error(f"Error saving event to vault: {e}")
            return ''
    
    def _log_activity(self, activity: str, details: Dict):
        """Log watcher activity"""
        try:
            log_entry = {
                'timestamp': datetime.now().isoformat(),
                'watcher': 'filesystem_watcher',
                'activity': activity,
                'details': details
            }
            
            log_file = LOGS_PATH / f"filesystem_watcher_{datetime.now().strftime('%Y%m%d')}.jsonl"
            
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            logger.error(f"Error logging activity: {e}")
    
    def process_event(self, event: FileEvent):
        """Process a file event"""
        try:
            # Skip if already processed
            if event.id in self.processed_events:
                return
            
            # Save to vault
            filepath = self._save_to_vault(event)
            
            if filepath:
                self.processed_events.add(event.id)
                self._log_activity('event_processed', {
                    'event_id': event.id,
                    'event_type': event.event_type,
                    'file_path': event.src_path,
                    'priority': event.priority,
                    'vault_path': filepath
                })
                
                # Log important files
                if event.is_important:
                    logger.info(f"Important file {event.event_type}: {event.src_path}")
            
        except Exception as e:
            logger.error(f"Error processing file event: {e}")
    
    def start_watching(self):
        """Start watching directories"""
        try:
            self.observer = Observer()
            
            for directory in self.watch_directories:
                dir_path = Path(directory)
                if dir_path.exists() and dir_path.is_dir():
                    self.observer.schedule(
                        self.event_handler, 
                        str(dir_path), 
                        recursive=True
                    )
                    logger.info(f"Watching directory: {directory}")
                else:
                    logger.warning(f"Directory does not exist: {directory}")
            
            self.observer.start()
            self.running = True
            logger.info(f"File system watcher started. Watching {len(self.watch_directories)} directories.")
            
        except Exception as e:
            logger.error(f"Error starting file watcher: {e}")
    
    def stop_watching(self):
        """Stop watching directories"""
        try:
            self.running = False
            if self.observer:
                self.observer.stop()
                self.observer.join(timeout=5)
            logger.info("File system watcher stopped")
        except Exception as e:
            logger.error(f"Error stopping file watcher: {e}")
    
    def run_continuous(self):
        """Run continuous watching loop"""
        self.start_watching()
        
        try:
            while self.running:
                time.sleep(self.poll_interval)
        except KeyboardInterrupt:
            logger.info("File system watcher stopped by user")
        finally:
            self.stop_watching()
    
    def get_status(self) -> Dict:
        """Get watcher status"""
        return {
            'running': self.running,
            'watched_directories': self.watch_directories,
            'processed_events_count': len(self.processed_events),
            'poll_interval': self.poll_interval
        }


def main():
    """Main entry point"""
    watcher = FileSystemWatcher()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == '--status':
            print(json.dumps(watcher.get_status(), indent=2))
            return
        elif sys.argv[1] == '--test':
            # Test mode - just show what would be watched
            print("Would watch these directories:")
            for d in watcher.watch_directories:
                print(f"  - {d}")
            return
    
    # Run continuous watching
    watcher.run_continuous()


if __name__ == '__main__':
    main()
