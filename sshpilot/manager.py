"""
SSH Connection Manager for SSHPilot
Handles SSH connection operations including connect, disconnect, and session management.
"""

import os
import sys
import subprocess
import signal
from typing import Optional, Dict, Any, List
from pathlib import Path
from datetime import datetime

from .config import SSHConnection, ConfigManager
from .recorder import SessionRecorder


class SSHConnectionManager:
    """
    SSH Connection Manager.
    
    Features:
    - Establish SSH connections
    - Support password and key-based authentication
    - Session recording
    - Connection status tracking
    """
    
    def __init__(self, config_manager: Optional[ConfigManager] = None):
        """
        Initialize SSH Connection Manager.
        
        Args:
            config_manager: ConfigManager instance for managing configurations
        """
        self.config_manager = config_manager or ConfigManager()
        self.active_sessions: Dict[str, Dict[str, Any]] = {}
        self.recorders: Dict[str, SessionRecorder] = {}
    
    def connect(
        self,
        connection: SSHConnection,
        record_session: bool = True,
        extra_options: Optional[Dict[str, str]] = None,
    ) -> int:
        """
        Establish an SSH connection.
        
        Args:
            connection: SSHConnection object
            record_session: Whether to record the session
            extra_options: Additional SSH options
            
        Returns:
            Exit code of SSH session
        """
        # Build SSH command
        ssh_cmd = self._build_ssh_command(connection, extra_options)
        
        # Setup session recording
        if record_session and self.config_manager.settings.get("session_recording", True):
            recorder = SessionRecorder(
                connection.id,
                connection.name,
                Path(self.config_manager.settings.get("recording_dir", ""))
            )
            self.recorders[connection.id] = recorder
            recorder.start()
        
        # Update last connected time
        self.config_manager.update_last_connected(connection.id)
        
        # Track active session
        self.active_sessions[connection.id] = {
            "connection": connection,
            "started_at": datetime.now(),
            "pid": os.getpid(),
        }
        
        try:
            # Execute SSH command
            result = subprocess.run(ssh_cmd)
            return result.returncode
        finally:
            # Cleanup
            self._cleanup_session(connection.id)
    
    def _build_ssh_command(
        self,
        connection: SSHConnection,
        extra_options: Optional[Dict[str, str]] = None,
    ) -> List[str]:
        """
        Build SSH command with options.
        
        Args:
            connection: SSHConnection object
            extra_options: Additional SSH options
            
        Returns:
            List of command arguments
        """
        cmd = ["ssh"]
        
        # Add port
        cmd.extend(["-p", str(connection.port)])
        
        # Add connection timeout
        timeout = self.config_manager.settings.get("connection_timeout", 30)
        cmd.extend(["-o", f"ConnectTimeout={timeout}"])
        
        # Add strict host key checking option
        cmd.extend(["-o", "StrictHostKeyChecking=accept-new"])
        
        # Add authentication options
        if connection.auth_type == "key" and connection.key_path:
            cmd.extend(["-i", os.path.expanduser(connection.key_path)])
        
        # Add extra options
        if extra_options:
            for key, value in extra_options.items():
                cmd.extend(["-o", f"{key}={value}"])
        
        # Add destination
        cmd.append(f"{connection.username}@{connection.host}")
        
        return cmd
    
    def _cleanup_session(self, connection_id: str) -> None:
        """
        Cleanup session resources.
        
        Args:
            connection_id: Connection ID to cleanup
        """
        # Stop recorder
        if connection_id in self.recorders:
            self.recorders[connection_id].stop()
            del self.recorders[connection_id]
        
        # Remove from active sessions
        if connection_id in self.active_sessions:
            del self.active_sessions[connection_id]
    
    def connect_by_id(
        self,
        connection_id: str,
        record_session: bool = True,
    ) -> int:
        """
        Connect using connection ID.
        
        Args:
            connection_id: ID of the connection
            record_session: Whether to record the session
            
        Returns:
            Exit code of SSH session
        """
        connection = self.config_manager.get_connection(connection_id)
        if not connection:
            raise ValueError(f"Connection not found: {connection_id}")
        return self.connect(connection, record_session)
    
    def connect_by_name(
        self,
        name: str,
        record_session: bool = True,
    ) -> int:
        """
        Connect using connection name.
        
        Args:
            name: Name of the connection
            record_session: Whether to record the session
            
        Returns:
            Exit code of SSH session
        """
        for conn in self.config_manager.get_all_connections():
            if conn.name == name:
                return self.connect(conn, record_session)
        raise ValueError(f"Connection not found: {name}")
    
    def quick_connect(
        self,
        host: str,
        username: str,
        port: int = 22,
        password: Optional[str] = None,
        key_path: Optional[str] = None,
    ) -> int:
        """
        Quick connect without saving configuration.
        
        Args:
            host: Host address
            username: SSH username
            port: SSH port
            password: Password (optional)
            key_path: Path to private key (optional)
            
        Returns:
            Exit code of SSH session
        """
        auth_type = "key" if key_path else "password"
        connection = SSHConnection(
            id="quick_connect",
            name=f"quick_{username}@{host}",
            host=host,
            port=port,
            username=username,
            auth_type=auth_type,
            password=password,
            key_path=key_path,
        )
        return self.connect(connection, record_session=False)
    
    def get_active_sessions(self) -> List[Dict[str, Any]]:
        """Get list of active sessions."""
        return list(self.active_sessions.values())
    
    def is_connected(self, connection_id: str) -> bool:
        """Check if a connection is active."""
        return connection_id in self.active_sessions
    
    def test_connection(
        self,
        connection: SSHConnection,
        timeout: int = 10,
    ) -> Dict[str, Any]:
        """
        Test SSH connection without establishing a full session.
        
        Args:
            connection: SSHConnection object
            timeout: Connection timeout in seconds
            
        Returns:
            Dict with test results
        """
        result = {
            "success": False,
            "message": "",
            "time_ms": 0,
        }
        
        start_time = datetime.now()
        
        try:
            cmd = self._build_ssh_command(connection, {"BatchMode": "yes"})
            cmd.extend(["-o", f"ConnectTimeout={timeout}"])
            cmd.append("echo 'SSHPilot connection test successful'")
            
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout + 5,
            )
            
            elapsed = (datetime.now() - start_time).total_seconds() * 1000
            result["time_ms"] = int(elapsed)
            
            if proc.returncode == 0:
                result["success"] = True
                result["message"] = "Connection successful"
            else:
                result["message"] = f"Connection failed: {proc.stderr.strip()}"
        
        except subprocess.TimeoutExpired:
            result["message"] = "Connection timed out"
        except Exception as e:
            result["message"] = f"Connection error: {str(e)}"
        
        return result
    
    def get_connection_info(self, connection_id: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed connection information.
        
        Args:
            connection_id: Connection ID
            
        Returns:
            Connection info dict or None
        """
        connection = self.config_manager.get_connection(connection_id)
        if not connection:
            return None
        
        return {
            "id": connection.id,
            "name": connection.name,
            "host": connection.host,
            "port": connection.port,
            "username": connection.username,
            "auth_type": connection.auth_type,
            "group": connection.group,
            "description": connection.description,
            "tags": connection.tags,
            "created_at": connection.created_at,
            "last_connected": connection.last_connected,
            "connection_string": connection.get_connection_string(),
            "is_active": self.is_connected(connection_id),
        }
    
    def copy_id(
        self,
        connection: SSHConnection,
    ) -> Dict[str, Any]:
        """
        Copy SSH public key to remote server.
        
        Args:
            connection: SSHConnection object
            
        Returns:
            Dict with operation results
        """
        result = {
            "success": False,
            "message": "",
        }
        
        # Find default public key
        default_key_path = Path.home() / ".ssh" / "id_rsa.pub"
        if not default_key_path.exists():
            # Try ed25519
            default_key_path = Path.home() / ".ssh" / "id_ed25519.pub"
        
        if not default_key_path.exists():
            result["message"] = "No public key found. Generate one with ssh-keygen"
            return result
        
        try:
            cmd = [
                "ssh-copy-id",
                "-i", str(default_key_path),
                "-p", str(connection.port),
                f"{connection.username}@{connection.host}",
            ]
            
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
            )
            
            if proc.returncode == 0:
                result["success"] = True
                result["message"] = "Public key copied successfully"
            else:
                result["message"] = f"Failed to copy key: {proc.stderr.strip()}"
        
        except Exception as e:
            result["message"] = f"Error: {str(e)}"
        
        return result
    
    def generate_ssh_key(
        self,
        key_path: Optional[str] = None,
        key_type: str = "ed25519",
        comment: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate a new SSH key pair.
        
        Args:
            key_path: Path for the new key
            key_type: Key type (rsa, ed25519, ecdsa)
            comment: Comment for the key
            
        Returns:
            Dict with operation results
        """
        result = {
            "success": False,
            "message": "",
            "key_path": "",
        }
        
        if key_path is None:
            key_path = str(Path.home() / ".ssh" / f"id_{key_type}")
        
        cmd = ["ssh-keygen", "-t", key_type, "-f", key_path, "-N", ""]
        
        if comment:
            cmd.extend(["-C", comment])
        
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
            )
            
            if proc.returncode == 0:
                result["success"] = True
                result["message"] = f"SSH key generated: {key_path}"
                result["key_path"] = key_path
            else:
                result["message"] = f"Failed to generate key: {proc.stderr.strip()}"
        
        except Exception as e:
            result["message"] = f"Error: {str(e)}"
        
        return result
