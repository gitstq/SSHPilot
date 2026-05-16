"""
Configuration Manager for SSHPilot
Handles loading, saving, and managing SSH connection configurations.
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime
import uuid


@dataclass
class SSHConnection:
    """SSH Connection configuration data class."""
    id: str
    name: str
    host: str
    port: int
    username: str
    auth_type: str  # 'password' or 'key'
    password: Optional[str] = None
    key_path: Optional[str] = None
    group: str = "default"
    description: str = ""
    created_at: str = ""
    last_connected: str = ""
    tags: List[str] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SSHConnection':
        """Create from dictionary."""
        return cls(**data)
    
    def get_connection_string(self) -> str:
        """Get SSH connection string."""
        return f"{self.username}@{self.host}:{self.port}"


class ConfigManager:
    """
    Configuration Manager for SSH connections.
    
    Features:
    - Load/save connection configurations
    - Group management
    - Import/export configurations
    - Search and filter connections
    """
    
    DEFAULT_CONFIG_DIR = Path.home() / ".sshpilot"
    DEFAULT_CONFIG_FILE = "config.json"
    DEFAULT_CONNECTIONS_FILE = "connections.json"
    
    def __init__(self, config_dir: Optional[Path] = None):
        """
        Initialize ConfigManager.
        
        Args:
            config_dir: Custom configuration directory path
        """
        self.config_dir = config_dir or self.DEFAULT_CONFIG_DIR
        self.config_file = self.config_dir / self.DEFAULT_CONFIG_FILE
        self.connections_file = self.config_dir / self.DEFAULT_CONNECTIONS_FILE
        
        self.connections: Dict[str, SSHConnection] = {}
        self.groups: Dict[str, List[str]] = {"default": []}
        self.settings: Dict[str, Any] = {
            "default_port": 22,
            "connection_timeout": 30,
            "session_recording": True,
            "recording_dir": str(self.config_dir / "recordings"),
            "theme": "dark",
        }
        
        self._ensure_config_dir()
        self.load()
    
    def _ensure_config_dir(self) -> None:
        """Ensure configuration directory exists."""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        recordings_dir = self.config_dir / "recordings"
        recordings_dir.mkdir(exist_ok=True)
    
    def load(self) -> None:
        """Load configuration from files."""
        # Load settings
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    self.settings.update(json.load(f))
            except (json.JSONDecodeError, IOError):
                pass
        
        # Load connections
        if self.connections_file.exists():
            try:
                with open(self.connections_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for conn_data in data.get("connections", []):
                        conn = SSHConnection.from_dict(conn_data)
                        self.connections[conn.id] = conn
                    self.groups = data.get("groups", {"default": []})
            except (json.JSONDecodeError, IOError):
                pass
    
    def save(self) -> None:
        """Save configuration to files."""
        # Save settings
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(self.settings, f, indent=2, ensure_ascii=False)
        
        # Save connections
        connections_data = {
            "connections": [conn.to_dict() for conn in self.connections.values()],
            "groups": self.groups,
        }
        with open(self.connections_file, 'w', encoding='utf-8') as f:
            json.dump(connections_data, f, indent=2, ensure_ascii=False)
    
    def add_connection(self, connection: SSHConnection) -> None:
        """
        Add a new SSH connection.
        
        Args:
            connection: SSHConnection object to add
        """
        self.connections[connection.id] = connection
        
        # Add to group
        if connection.group not in self.groups:
            self.groups[connection.group] = []
        if connection.id not in self.groups[connection.group]:
            self.groups[connection.group].append(connection.id)
        
        self.save()
    
    def update_connection(self, connection: SSHConnection) -> None:
        """
        Update an existing SSH connection.
        
        Args:
            connection: SSHConnection object with updated data
        """
        if connection.id in self.connections:
            old_group = self.connections[connection.id].group
            if old_group != connection.group:
                # Remove from old group
                if old_group in self.groups and connection.id in self.groups[old_group]:
                    self.groups[old_group].remove(connection.id)
                # Add to new group
                if connection.group not in self.groups:
                    self.groups[connection.group] = []
                if connection.id not in self.groups[connection.group]:
                    self.groups[connection.group].append(connection.id)
            
            self.connections[connection.id] = connection
            self.save()
    
    def delete_connection(self, connection_id: str) -> bool:
        """
        Delete an SSH connection.
        
        Args:
            connection_id: ID of connection to delete
            
        Returns:
            True if deleted, False if not found
        """
        if connection_id in self.connections:
            conn = self.connections[connection_id]
            # Remove from group
            if conn.group in self.groups and connection_id in self.groups[conn.group]:
                self.groups[conn.group].remove(connection_id)
            
            del self.connections[connection_id]
            self.save()
            return True
        return False
    
    def get_connection(self, connection_id: str) -> Optional[SSHConnection]:
        """
        Get a connection by ID.
        
        Args:
            connection_id: Connection ID
            
        Returns:
            SSHConnection object or None
        """
        return self.connections.get(connection_id)
    
    def get_all_connections(self) -> List[SSHConnection]:
        """Get all connections."""
        return list(self.connections.values())
    
    def get_connections_by_group(self, group: str) -> List[SSHConnection]:
        """
        Get connections by group.
        
        Args:
            group: Group name
            
        Returns:
            List of SSHConnection objects
        """
        if group not in self.groups:
            return []
        return [
            self.connections[conn_id] 
            for conn_id in self.groups[group] 
            if conn_id in self.connections
        ]
    
    def search_connections(self, query: str) -> List[SSHConnection]:
        """
        Search connections by name, host, or tags.
        
        Args:
            query: Search query string
            
        Returns:
            List of matching SSHConnection objects
        """
        query = query.lower()
        results = []
        
        for conn in self.connections.values():
            if (query in conn.name.lower() or
                query in conn.host.lower() or
                query in conn.username.lower() or
                any(query in tag.lower() for tag in conn.tags) or
                query in conn.description.lower()):
                results.append(conn)
        
        return results
    
    def create_connection(
        self,
        name: str,
        host: str,
        username: str,
        port: int = 22,
        auth_type: str = "password",
        password: Optional[str] = None,
        key_path: Optional[str] = None,
        group: str = "default",
        description: str = "",
        tags: Optional[List[str]] = None,
    ) -> SSHConnection:
        """
        Create a new SSH connection.
        
        Args:
            name: Connection name
            host: Host address
            username: SSH username
            port: SSH port
            auth_type: Authentication type ('password' or 'key')
            password: Password for password auth
            key_path: Path to private key for key auth
            group: Group name
            description: Connection description
            tags: List of tags
            
        Returns:
            Created SSHConnection object
        """
        connection = SSHConnection(
            id=str(uuid.uuid4()),
            name=name,
            host=host,
            port=port,
            username=username,
            auth_type=auth_type,
            password=password,
            key_path=key_path,
            group=group,
            description=description,
            tags=tags or [],
        )
        self.add_connection(connection)
        return connection
    
    def get_groups(self) -> List[str]:
        """Get all group names."""
        return list(self.groups.keys())
    
    def add_group(self, group_name: str) -> None:
        """Add a new group."""
        if group_name not in self.groups:
            self.groups[group_name] = []
            self.save()
    
    def delete_group(self, group_name: str) -> bool:
        """
        Delete a group and move connections to default.
        
        Args:
            group_name: Group name to delete
            
        Returns:
            True if deleted, False if not found
        """
        if group_name == "default":
            return False
        
        if group_name in self.groups:
            # Move connections to default group
            for conn_id in self.groups[group_name]:
                if conn_id in self.connections:
                    self.connections[conn_id].group = "default"
                    self.groups["default"].append(conn_id)
            
            del self.groups[group_name]
            self.save()
            return True
        return False
    
    def export_config(self, export_path: Path) -> None:
        """
        Export configuration to a file.
        
        Args:
            export_path: Path to export file
        """
        export_data = {
            "connections": [conn.to_dict() for conn in self.connections.values()],
            "groups": self.groups,
            "settings": self.settings,
            "exported_at": datetime.now().isoformat(),
        }
        
        with open(export_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
    
    def import_config(self, import_path: Path, merge: bool = True) -> int:
        """
        Import configuration from a file.
        
        Args:
            import_path: Path to import file
            merge: If True, merge with existing; if False, replace
            
        Returns:
            Number of connections imported
        """
        with open(import_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if not merge:
            self.connections.clear()
            self.groups = {"default": []}
        
        imported_count = 0
        for conn_data in data.get("connections", []):
            conn = SSHConnection.from_dict(conn_data)
            # Generate new ID to avoid conflicts
            conn.id = str(uuid.uuid4())
            self.add_connection(conn)
            imported_count += 1
        
        self.save()
        return imported_count
    
    def update_last_connected(self, connection_id: str) -> None:
        """Update last connected timestamp for a connection."""
        if connection_id in self.connections:
            self.connections[connection_id].last_connected = datetime.now().isoformat()
            self.save()
    
    def get_settings(self) -> Dict[str, Any]:
        """Get current settings."""
        return self.settings.copy()
    
    def update_settings(self, settings: Dict[str, Any]) -> None:
        """Update settings."""
        self.settings.update(settings)
        self.save()
