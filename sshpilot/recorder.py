"""
Session Recorder for SSHPilot
Handles SSH session recording and playback.
"""

import os
import sys
import time
import fcntl
import struct
import termios
import pty
import select
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
import json
import threading


@dataclass
class RecordingSession:
    """Recording session metadata."""
    id: str
    connection_id: str
    connection_name: str
    started_at: str
    ended_at: Optional[str] = None
    duration_seconds: float = 0
    file_path: str = ""
    file_size_bytes: int = 0
    command_count: int = 0


class SessionRecorder:
    """
    SSH Session Recorder.
    
    Features:
    - Record SSH sessions in asciinema format
    - Playback recorded sessions
    - Session metadata management
    """
    
    ASCIINEMA_VERSION = 2
    
    def __init__(
        self,
        connection_id: str,
        connection_name: str,
        recording_dir: Path,
    ):
        """
        Initialize Session Recorder.
        
        Args:
            connection_id: Connection ID
            connection_name: Connection name
            recording_dir: Directory for recordings
        """
        self.connection_id = connection_id
        self.connection_name = connection_name
        self.recording_dir = Path(recording_dir)
        self.recording_dir.mkdir(parents=True, exist_ok=True)
        
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.recording_file: Optional[Path] = None
        self.metadata_file: Optional[Path] = None
        self.session: Optional[RecordingSession] = None
        
        self._is_recording = False
        self._start_time: float = 0
        self._output_buffer: List[str] = []
        self._lock = threading.Lock()
    
    def start(self) -> None:
        """Start recording session."""
        if self._is_recording:
            return
        
        self._is_recording = True
        self._start_time = time.time()
        
        # Create recording file
        filename = f"{self.connection_name}_{self.session_id}.cast"
        self.recording_file = self.recording_dir / filename
        self.metadata_file = self.recording_dir / f"{filename}.meta.json"
        
        # Initialize asciinema v2 format
        self._write_header()
        
        # Create session metadata
        self.session = RecordingSession(
            id=self.session_id,
            connection_id=self.connection_id,
            connection_name=self.connection_name,
            started_at=datetime.now().isoformat(),
            file_path=str(self.recording_file),
        )
    
    def _write_header(self) -> None:
        """Write asciinema v2 header."""
        header = {
            "version": self.ASCIINEMA_VERSION,
            "width": self._get_terminal_width(),
            "height": self._get_terminal_height(),
            "timestamp": int(self._start_time),
            "env": {
                "SHELL": os.environ.get("SHELL", "/bin/bash"),
                "TERM": os.environ.get("TERM", "xterm-256color"),
            },
            "title": f"SSHPilot - {self.connection_name}",
        }
        
        with open(self.recording_file, 'w', encoding='utf-8') as f:
            f.write(json.dumps(header) + "\n")
    
    def _get_terminal_width(self) -> int:
        """Get terminal width."""
        try:
            return os.get_terminal_size().columns
        except OSError:
            return 80
    
    def _get_terminal_height(self) -> int:
        """Get terminal height."""
        try:
            return os.get_terminal_size().lines
        except OSError:
            return 24
    
    def record_output(self, data: bytes) -> None:
        """
        Record output data.
        
        Args:
            data: Output bytes to record
        """
        if not self._is_recording:
            return
        
        elapsed = time.time() - self._start_time
        
        # Write asciinema v2 event
        event = [
            elapsed,
            "o",  # output event
            data.decode('utf-8', errors='replace'),
        ]
        
        with self._lock:
            with open(self.recording_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(event) + "\n")
    
    def record_input(self, data: bytes) -> None:
        """
        Record input data.
        
        Args:
            data: Input bytes to record
        """
        if not self._is_recording:
            return
        
        elapsed = time.time() - self._start_time
        
        # Write asciinema v2 event
        event = [
            elapsed,
            "i",  # input event
            data.decode('utf-8', errors='replace'),
        ]
        
        with self._lock:
            with open(self.recording_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(event) + "\n")
    
    def stop(self) -> RecordingSession:
        """
        Stop recording session.
        
        Returns:
            RecordingSession with final metadata
        """
        if not self._is_recording:
            return self.session
        
        self._is_recording = False
        end_time = time.time()
        duration = end_time - self._start_time
        
        # Update session metadata
        if self.session:
            self.session.ended_at = datetime.now().isoformat()
            self.session.duration_seconds = round(duration, 2)
            
            if self.recording_file and self.recording_file.exists():
                self.session.file_size_bytes = self.recording_file.stat().st_size
            
            # Save metadata
            self._save_metadata()
        
        return self.session
    
    def _save_metadata(self) -> None:
        """Save session metadata."""
        if not self.metadata_file or not self.session:
            return
        
        metadata = {
            "id": self.session.id,
            "connection_id": self.session.connection_id,
            "connection_name": self.session.connection_name,
            "started_at": self.session.started_at,
            "ended_at": self.session.ended_at,
            "duration_seconds": self.session.duration_seconds,
            "file_path": self.session.file_path,
            "file_size_bytes": self.session.file_size_bytes,
        }
        
        with open(self.metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)
    
    @property
    def is_recording(self) -> bool:
        """Check if currently recording."""
        return self._is_recording


class SessionPlayer:
    """
    SSH Session Player.
    
    Features:
    - Play recorded sessions
    - Speed control
    - Pause/resume
    """
    
    def __init__(self, recording_path: Path):
        """
        Initialize Session Player.
        
        Args:
            recording_path: Path to recording file
        """
        self.recording_path = Path(recording_path)
        self.metadata_path = self.recording_path.with_suffix('.cast.meta.json')
        
        self._events: List[List] = []
        self._metadata: Dict[str, Any] = {}
        self._is_playing = False
        self._pause_flag = threading.Event()
        self._stop_flag = threading.Event()
    
    def load(self) -> bool:
        """
        Load recording file.
        
        Returns:
            True if loaded successfully
        """
        if not self.recording_path.exists():
            return False
        
        try:
            with open(self.recording_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            # First line is header
            self._metadata = json.loads(lines[0])
            
            # Rest are events
            self._events = [json.loads(line) for line in lines[1:]]
            
            return True
        except (json.JSONDecodeError, IOError):
            return False
    
    def play(
        self,
        speed: float = 1.0,
        realtime: bool = True,
    ) -> None:
        """
        Play recorded session.
        
        Args:
            speed: Playback speed (1.0 = normal)
            realtime: Play in realtime or as fast as possible
        """
        if not self._events:
            if not self.load():
                print("Error: Could not load recording")
                return
        
        self._is_playing = True
        self._stop_flag.clear()
        self._pause_flag.clear()
        
        last_time = 0
        
        for event in self._events:
            if self._stop_flag.is_set():
                break
            
            # Handle pause
            while self._pause_flag.is_set():
                time.sleep(0.1)
            
            timestamp, event_type, data = event
            
            if realtime:
                # Calculate delay
                delay = (timestamp - last_time) / speed
                if delay > 0:
                    time.sleep(delay)
            
            last_time = timestamp
            
            # Output data
            if event_type == "o":
                sys.stdout.write(data)
                sys.stdout.flush()
        
        self._is_playing = False
    
    def pause(self) -> None:
        """Pause playback."""
        self._pause_flag.set()
    
    def resume(self) -> None:
        """Resume playback."""
        self._pause_flag.clear()
    
    def stop(self) -> None:
        """Stop playback."""
        self._stop_flag.set()
    
    @property
    def is_playing(self) -> bool:
        """Check if currently playing."""
        return self._is_playing
    
    def get_duration(self) -> float:
        """Get recording duration in seconds."""
        if self._events:
            return self._events[-1][0]
        return 0
    
    def get_info(self) -> Dict[str, Any]:
        """Get recording information."""
        return {
            "file": str(self.recording_path),
            "duration_seconds": self.get_duration(),
            "event_count": len(self._events),
            "terminal_size": (
                self._metadata.get("width", 80),
                self._metadata.get("height", 24),
            ),
            "title": self._metadata.get("title", ""),
            "timestamp": self._metadata.get("timestamp", 0),
        }


class RecordingManager:
    """
    Recording Manager for managing multiple recordings.
    
    Features:
    - List recordings
    - Delete recordings
    - Get recording info
    """
    
    def __init__(self, recording_dir: Path):
        """
        Initialize Recording Manager.
        
        Args:
            recording_dir: Directory containing recordings
        """
        self.recording_dir = Path(recording_dir)
        self.recording_dir.mkdir(parents=True, exist_ok=True)
    
    def list_recordings(self) -> List[Dict[str, Any]]:
        """
        List all recordings.
        
        Returns:
            List of recording info dictionaries
        """
        recordings = []
        
        for cast_file in self.recording_dir.glob("*.cast"):
            meta_file = cast_file.with_suffix('.cast.meta.json')
            
            info = {
                "file": str(cast_file),
                "name": cast_file.stem,
                "size_bytes": cast_file.stat().st_size,
                "modified": datetime.fromtimestamp(
                    cast_file.stat().st_mtime
                ).isoformat(),
            }
            
            # Load metadata if exists
            if meta_file.exists():
                try:
                    with open(meta_file, 'r', encoding='utf-8') as f:
                        metadata = json.load(f)
                    info.update(metadata)
                except (json.JSONDecodeError, IOError):
                    pass
            
            recordings.append(info)
        
        # Sort by modification time, newest first
        recordings.sort(key=lambda x: x["modified"], reverse=True)
        
        return recordings
    
    def delete_recording(self, recording_path: Path) -> bool:
        """
        Delete a recording.
        
        Args:
            recording_path: Path to recording file
            
        Returns:
            True if deleted successfully
        """
        recording_path = Path(recording_path)
        
        try:
            if recording_path.exists():
                recording_path.unlink()
            
            # Delete metadata file
            meta_file = recording_path.with_suffix('.cast.meta.json')
            if meta_file.exists():
                meta_file.unlink()
            
            return True
        except OSError:
            return False
    
    def get_recording(self, recording_name: str) -> Optional[Path]:
        """
        Get recording path by name.
        
        Args:
            recording_name: Recording name (without extension)
            
        Returns:
            Path to recording file or None
        """
        recording_path = self.recording_dir / f"{recording_name}.cast"
        if recording_path.exists():
            return recording_path
        return None
    
    def get_total_size(self) -> int:
        """Get total size of all recordings in bytes."""
        total = 0
        for cast_file in self.recording_dir.glob("*.cast"):
            total += cast_file.stat().st_size
        return total
    
    def cleanup_old_recordings(self, days: int = 30) -> int:
        """
        Delete recordings older than specified days.
        
        Args:
            days: Number of days to keep
            
        Returns:
            Number of recordings deleted
        """
        from datetime import timedelta
        
        cutoff = datetime.now() - timedelta(days=days)
        deleted = 0
        
        for cast_file in self.recording_dir.glob("*.cast"):
            modified = datetime.fromtimestamp(cast_file.stat().st_mtime)
            if modified < cutoff:
                if self.delete_recording(cast_file):
                    deleted += 1
        
        return deleted
