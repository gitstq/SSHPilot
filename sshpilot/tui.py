"""
TUI Interface for SSHPilot
Beautiful terminal user interface for SSH connection management.
"""

import os
import sys
from typing import Optional, List, Dict, Any
from pathlib import Path
from datetime import datetime

# Use only standard library for zero dependencies
try:
    import curses
    HAS_CURSES = True
except ImportError:
    HAS_CURSES = False

from .config import ConfigManager, SSHConnection
from .manager import SSHConnectionManager
from .executor import BatchExecutor
from .recorder import RecordingManager


class TUIApp:
    """
    Terminal User Interface for SSHPilot.
    
    Features:
    - Connection list with groups
    - Quick connect
    - Connection management
    - Batch execution
    - Session recordings
    """
    
    # Color pairs
    COLOR_HEADER = 1
    COLOR_SELECTED = 2
    COLOR_SUCCESS = 3
    COLOR_ERROR = 4
    COLOR_INFO = 5
    COLOR_GROUP = 6
    
    def __init__(self, config_manager: Optional[ConfigManager] = None):
        """
        Initialize TUI App.
        
        Args:
            config_manager: ConfigManager instance
        """
        if not HAS_CURSES:
            raise RuntimeError("curses library not available")
        
        self.config_manager = config_manager or ConfigManager()
        self.connection_manager = SSHConnectionManager(self.config_manager)
        self.batch_executor = BatchExecutor(self.config_manager)
        self.recording_manager = RecordingManager(
            Path(self.config_manager.settings.get("recording_dir", ""))
        )
        
        self.stdscr = None
        self.selected_index = 0
        self.current_view = "connections"  # connections, groups, recordings
        self.filter_text = ""
        self.status_message = ""
        self.running = True
        
        # Display data
        self.display_items: List[Dict[str, Any]] = []
        self.current_group = "all"
    
    def run(self) -> None:
        """Run the TUI application."""
        curses.wrapper(self._main_loop)
    
    def _main_loop(self, stdscr) -> None:
        """
        Main application loop.
        
        Args:
            stdscr: Curses standard screen
        """
        self.stdscr = stdscr
        
        # Setup curses
        curses.curs_set(0)  # Hide cursor
        stdscr.keypad(True)  # Enable keypad
        curses.noecho()  # No echo
        
        # Setup colors
        if curses.has_colors():
            curses.start_color()
            curses.init_pair(self.COLOR_HEADER, curses.COLOR_WHITE, curses.COLOR_BLUE)
            curses.init_pair(self.COLOR_SELECTED, curses.COLOR_BLACK, curses.COLOR_CYAN)
            curses.init_pair(self.COLOR_SUCCESS, curses.COLOR_GREEN, curses.COLOR_BLACK)
            curses.init_pair(self.COLOR_ERROR, curses.COLOR_RED, curses.COLOR_BLACK)
            curses.init_pair(self.COLOR_INFO, curses.COLOR_CYAN, curses.COLOR_BLACK)
            curses.init_pair(self.COLOR_GROUP, curses.COLOR_YELLOW, curses.COLOR_BLACK)
        
        # Initial render
        self._refresh_items()
        
        while self.running:
            self._render()
            
            # Handle input
            try:
                key = stdscr.getch()
                self._handle_input(key)
            except KeyboardInterrupt:
                self.running = False
    
    def _refresh_items(self) -> None:
        """Refresh display items based on current view."""
        self.display_items = []
        
        if self.current_view == "connections":
            connections = self.config_manager.get_all_connections()
            
            if self.filter_text:
                connections = self.config_manager.search_connections(self.filter_text)
            elif self.current_group != "all":
                connections = self.config_manager.get_connections_by_group(self.current_group)
            
            for conn in connections:
                self.display_items.append({
                    "type": "connection",
                    "data": conn,
                    "display": f"  {conn.name} ({conn.username}@{conn.host}:{conn.port})",
                })
        
        elif self.current_view == "groups":
            groups = self.config_manager.get_groups()
            for group in groups:
                count = len(self.config_manager.get_connections_by_group(group))
                self.display_items.append({
                    "type": "group",
                    "data": group,
                    "display": f"  {group} ({count} connections)",
                })
        
        elif self.current_view == "recordings":
            recordings = self.recording_manager.list_recordings()
            for rec in recordings:
                duration = rec.get("duration_seconds", 0)
                self.display_items.append({
                    "type": "recording",
                    "data": rec,
                    "display": f"  {rec['name']} ({duration:.1f}s)",
                })
        
        # Ensure selected index is valid
        if self.selected_index >= len(self.display_items):
            self.selected_index = max(0, len(self.display_items) - 1)
    
    def _render(self) -> None:
        """Render the TUI."""
        self.stdscr.clear()
        height, width = self.stdscr.getmaxyx()
        
        # Render header
        self._render_header(width)
        
        # Render items
        self._render_items(height - 4, width)
        
        # Render footer
        self._render_footer(height, width)
        
        # Render status
        if self.status_message:
            self._render_status(height, width)
        
        self.stdscr.refresh()
    
    def _render_header(self, width: int) -> None:
        """Render header bar."""
        header = " SSHPilot - SSH Connection Manager "
        
        # Add view indicator
        views = {
            "connections": "[1] Connections",
            "groups": "[2] Groups",
            "recordings": "[3] Recordings",
        }
        
        view_str = " | ".join(
            v if k != self.current_view else f"[{v}]"
            for k, v in views.items()
        )
        
        # Draw header
        self.stdscr.addstr(0, 0, header.ljust(width), curses.color_pair(self.COLOR_HEADER))
        self.stdscr.addstr(1, 0, view_str.ljust(width), curses.color_pair(self.COLOR_HEADER))
        
        # Draw filter if active
        if self.filter_text:
            filter_str = f" Filter: {self.filter_text} "
            self.stdscr.addstr(2, 0, filter_str.ljust(width), curses.color_pair(self.COLOR_INFO))
    
    def _render_items(self, max_height: int, width: int) -> None:
        """Render item list."""
        start_y = 3 if not self.filter_text else 4
        
        for i, item in enumerate(self.display_items):
            if i >= max_height:
                break
            
            y = start_y + i
            
            # Determine display style
            if i == self.selected_index:
                style = curses.color_pair(self.COLOR_SELECTED)
            elif item["type"] == "group":
                style = curses.color_pair(self.COLOR_GROUP)
            else:
                style = 0
            
            # Draw item
            display = item["display"][:width - 1]
            try:
                self.stdscr.addstr(y, 0, display.ljust(width - 1), style)
            except curses.error:
                pass
    
    def _render_footer(self, height: int, width: int) -> None:
        """Render footer bar."""
        footer = " [Enter] Connect | [e] Edit | [d] Delete | [n] New | [/] Filter | [q] Quit "
        
        try:
            self.stdscr.addstr(
                height - 2, 0,
                footer.ljust(width),
                curses.color_pair(self.COLOR_HEADER)
            )
        except curses.error:
            pass
    
    def _render_status(self, height: int, width: int) -> None:
        """Render status message."""
        try:
            self.stdscr.addstr(
                height - 1, 0,
                self.status_message[:width - 1],
                curses.color_pair(self.COLOR_INFO)
            )
        except curses.error:
            pass
    
    def _handle_input(self, key: int) -> None:
        """
        Handle keyboard input.
        
        Args:
            key: Key code
        """
        # Navigation
        if key == curses.KEY_UP or key == ord('k'):
            self.selected_index = max(0, self.selected_index - 1)
        
        elif key == curses.KEY_DOWN or key == ord('j'):
            self.selected_index = min(
                len(self.display_items) - 1,
                self.selected_index + 1
            )
        
        elif key == curses.KEY_HOME:
            self.selected_index = 0
        
        elif key == curses.KEY_END:
            self.selected_index = max(0, len(self.display_items) - 1)
        
        # View switching
        elif key == ord('1'):
            self.current_view = "connections"
            self._refresh_items()
        
        elif key == ord('2'):
            self.current_view = "groups"
            self._refresh_items()
        
        elif key == ord('3'):
            self.current_view = "recordings"
            self._refresh_items()
        
        # Actions
        elif key == ord('\n') or key == curses.KEY_ENTER:
            self._handle_select()
        
        elif key == ord('n'):
            self._handle_new()
        
        elif key == ord('e'):
            self._handle_edit()
        
        elif key == ord('d'):
            self._handle_delete()
        
        elif key == ord('/'):
            self._handle_filter()
        
        elif key == ord('r'):
            self._handle_refresh()
        
        elif key == ord('b'):
            self._handle_batch()
        
        elif key == ord('q') or key == 27:  # q or ESC
            self.running = False
        
        # Clear filter
        elif key == curses.KEY_BACKSPACE or key == 127:
            if self.filter_text:
                self.filter_text = self.filter_text[:-1]
                self._refresh_items()
    
    def _handle_select(self) -> None:
        """Handle selection action."""
        if not self.display_items:
            return
        
        item = self.display_items[self.selected_index]
        
        if item["type"] == "connection":
            conn = item["data"]
            self.status_message = f"Connecting to {conn.name}..."
            self._render()
            
            # Connect
            try:
                self.connection_manager.connect(conn)
            except Exception as e:
                self.status_message = f"Error: {str(e)}"
            
            self._refresh_items()
        
        elif item["type"] == "group":
            self.current_group = item["data"]
            self.current_view = "connections"
            self._refresh_items()
        
        elif item["type"] == "recording":
            # Play recording
            self.status_message = "Playing recording..."
    
    def _handle_new(self) -> None:
        """Handle new connection creation."""
        # For simplicity, show a message
        self.status_message = "Use 'sshpilot add' command to create new connection"
    
    def _handle_edit(self) -> None:
        """Handle edit action."""
        if not self.display_items:
            return
        
        item = self.display_items[self.selected_index]
        if item["type"] == "connection":
            self.status_message = "Use 'sshpilot edit <id>' to edit connection"
    
    def _handle_delete(self) -> None:
        """Handle delete action."""
        if not self.display_items:
            return
        
        item = self.display_items[self.selected_index]
        
        if item["type"] == "connection":
            conn = item["data"]
            self.config_manager.delete_connection(conn.id)
            self.status_message = f"Deleted: {conn.name}"
            self._refresh_items()
        
        elif item["type"] == "recording":
            rec = item["data"]
            self.recording_manager.delete_recording(Path(rec["file"]))
            self.status_message = f"Deleted: {rec['name']}"
            self._refresh_items()
    
    def _handle_filter(self) -> None:
        """Handle filter input."""
        curses.echo()
        curses.curs_set(1)
        
        self.stdscr.addstr(2, 0, "Filter: " + self.filter_text)
        self.stdscr.refresh()
        
        # Get input
        input_str = ""
        while True:
            key = self.stdscr.getch()
            if key == ord('\n') or key == curses.KEY_ENTER:
                break
            elif key == 27:  # ESC
                input_str = ""
                break
            elif key == curses.KEY_BACKSPACE or key == 127:
                input_str = input_str[:-1]
            else:
                input_str += chr(key)
            
            self.stdscr.addstr(2, 0, f"Filter: {input_str}    ")
            self.stdscr.refresh()
        
        self.filter_text = input_str
        curses.noecho()
        curses.curs_set(0)
        self._refresh_items()
    
    def _handle_refresh(self) -> None:
        """Handle refresh action."""
        self._refresh_items()
        self.status_message = "Refreshed"
    
    def _handle_batch(self) -> None:
        """Handle batch execution."""
        self.status_message = "Use 'sshpilot exec' command for batch execution"


def run_tui() -> None:
    """Run the TUI application."""
    if not HAS_CURSES:
        print("Error: curses library not available")
        print("Install with: pip install windows-curses (Windows)")
        sys.exit(1)
    
    app = TUIApp()
    app.run()
