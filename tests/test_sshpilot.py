"""
Unit tests for SSHPilot
"""

import unittest
import tempfile
import json
from pathlib import Path

from sshpilot.config import ConfigManager, SSHConnection
from sshpilot.executor import BatchExecutor, ExecutionResult
from sshpilot.recorder import RecordingManager


class TestConfigManager(unittest.TestCase):
    """Tests for ConfigManager."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.config = ConfigManager(Path(self.temp_dir))
    
    def test_create_connection(self):
        """Test creating a connection."""
        conn = self.config.create_connection(
            name="test_server",
            host="192.168.1.1",
            username="admin",
            port=22,
            group="test",
        )
        
        self.assertEqual(conn.name, "test_server")
        self.assertEqual(conn.host, "192.168.1.1")
        self.assertEqual(conn.username, "admin")
        self.assertEqual(conn.port, 22)
        self.assertEqual(conn.group, "test")
    
    def test_get_connection(self):
        """Test getting a connection."""
        conn = self.config.create_connection(
            name="test_server",
            host="192.168.1.1",
            username="admin",
        )
        
        retrieved = self.config.get_connection(conn.id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.name, "test_server")
    
    def test_delete_connection(self):
        """Test deleting a connection."""
        conn = self.config.create_connection(
            name="test_server",
            host="192.168.1.1",
            username="admin",
        )
        
        result = self.config.delete_connection(conn.id)
        self.assertTrue(result)
        
        retrieved = self.config.get_connection(conn.id)
        self.assertIsNone(retrieved)
    
    def test_search_connections(self):
        """Test searching connections."""
        self.config.create_connection("web1", "192.168.1.1", "admin")
        self.config.create_connection("web2", "192.168.1.2", "admin")
        self.config.create_connection("db1", "192.168.2.1", "root")
        
        results = self.config.search_connections("web")
        self.assertEqual(len(results), 2)
    
    def test_groups(self):
        """Test group management."""
        self.config.create_connection("s1", "192.168.1.1", "admin", group="production")
        self.config.create_connection("s2", "192.168.1.2", "admin", group="production")
        self.config.create_connection("s3", "192.168.2.1", "root", group="staging")
        
        prod_conns = self.config.get_connections_by_group("production")
        self.assertEqual(len(prod_conns), 2)
        
        groups = self.config.get_groups()
        self.assertIn("production", groups)
        self.assertIn("staging", groups)


class TestSSHConnection(unittest.TestCase):
    """Tests for SSHConnection dataclass."""
    
    def test_connection_string(self):
        """Test connection string generation."""
        conn = SSHConnection(
            id="test-id",
            name="test",
            host="192.168.1.1",
            port=2222,
            username="admin",
            auth_type="password",
        )
        
        self.assertEqual(conn.get_connection_string(), "admin@192.168.1.1:2222")
    
    def test_to_dict(self):
        """Test conversion to dictionary."""
        conn = SSHConnection(
            id="test-id",
            name="test",
            host="192.168.1.1",
            port=22,
            username="admin",
            auth_type="key",
            key_path="/path/to/key",
        )
        
        data = conn.to_dict()
        self.assertEqual(data["name"], "test")
        self.assertEqual(data["key_path"], "/path/to/key")
    
    def test_from_dict(self):
        """Test creation from dictionary."""
        data = {
            "id": "test-id",
            "name": "test",
            "host": "192.168.1.1",
            "port": 22,
            "username": "admin",
            "auth_type": "password",
            "password": None,
            "key_path": None,
            "group": "default",
            "description": "",
            "created_at": "2024-01-01T00:00:00",
            "last_connected": "",
            "tags": [],
        }
        
        conn = SSHConnection.from_dict(data)
        self.assertEqual(conn.name, "test")
        self.assertEqual(conn.host, "192.168.1.1")


class TestExecutionResult(unittest.TestCase):
    """Tests for ExecutionResult."""
    
    def test_result_creation(self):
        """Test creating an execution result."""
        result = ExecutionResult(
            connection_id="test-id",
            connection_name="test",
            host="192.168.1.1",
            command="uptime",
            success=True,
            exit_code=0,
            stdout="up 10 days",
            stderr="",
            duration_ms=150,
            timestamp="2024-01-01T00:00:00",
        )
        
        self.assertTrue(result.success)
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.duration_ms, 150)


class TestRecordingManager(unittest.TestCase):
    """Tests for RecordingManager."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.manager = RecordingManager(Path(self.temp_dir))
    
    def test_list_recordings_empty(self):
        """Test listing when no recordings exist."""
        recordings = self.manager.list_recordings()
        self.assertEqual(len(recordings), 0)
    
    def test_get_total_size(self):
        """Test getting total size."""
        size = self.manager.get_total_size()
        self.assertEqual(size, 0)


if __name__ == "__main__":
    unittest.main()
