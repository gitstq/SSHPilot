"""
Batch Executor for SSHPilot
Handles batch command execution across multiple SSH connections.
"""

import subprocess
import threading
import queue
from typing import Dict, List, Any, Optional, Callable
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

from .config import SSHConnection, ConfigManager


@dataclass
class ExecutionResult:
    """Result of a command execution."""
    connection_id: str
    connection_name: str
    host: str
    command: str
    success: bool
    exit_code: int
    stdout: str
    stderr: str
    duration_ms: int
    timestamp: str


class BatchExecutor:
    """
    Batch Command Executor for SSH connections.
    
    Features:
    - Execute commands on multiple servers
    - Parallel execution support
    - Result aggregation
    - Progress callbacks
    """
    
    def __init__(
        self,
        config_manager: Optional[ConfigManager] = None,
        max_workers: int = 10,
    ):
        """
        Initialize Batch Executor.
        
        Args:
            config_manager: ConfigManager instance
            max_workers: Maximum parallel workers
        """
        self.config_manager = config_manager or ConfigManager()
        self.max_workers = max_workers
        self._stop_flag = threading.Event()
    
    def execute_on_connection(
        self,
        connection: SSHConnection,
        command: str,
        timeout: int = 60,
    ) -> ExecutionResult:
        """
        Execute a command on a single connection.
        
        Args:
            connection: SSHConnection object
            command: Command to execute
            timeout: Command timeout in seconds
            
        Returns:
            ExecutionResult object
        """
        start_time = datetime.now()
        
        # Build SSH command
        ssh_cmd = [
            "ssh",
            "-p", str(connection.port),
            "-o", "BatchMode=yes",
            "-o", "StrictHostKeyChecking=accept-new",
            "-o", f"ConnectTimeout={timeout}",
        ]
        
        if connection.auth_type == "key" and connection.key_path:
            ssh_cmd.extend(["-i", str(Path(connection.key_path).expanduser())])
        
        ssh_cmd.append(f"{connection.username}@{connection.host}")
        ssh_cmd.append(command)
        
        result = ExecutionResult(
            connection_id=connection.id,
            connection_name=connection.name,
            host=connection.host,
            command=command,
            success=False,
            exit_code=-1,
            stdout="",
            stderr="",
            duration_ms=0,
            timestamp=datetime.now().isoformat(),
        )
        
        try:
            proc = subprocess.run(
                ssh_cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            
            elapsed = (datetime.now() - start_time).total_seconds() * 1000
            
            result.exit_code = proc.returncode
            result.success = proc.returncode == 0
            result.stdout = proc.stdout
            result.stderr = proc.stderr
            result.duration_ms = int(elapsed)
        
        except subprocess.TimeoutExpired:
            result.stderr = f"Command timed out after {timeout} seconds"
            result.duration_ms = timeout * 1000
        except Exception as e:
            result.stderr = f"Execution error: {str(e)}"
        
        return result
    
    def execute_batch(
        self,
        connections: List[SSHConnection],
        command: str,
        timeout: int = 60,
        parallel: bool = True,
        progress_callback: Optional[Callable[[int, int, ExecutionResult], None]] = None,
    ) -> List[ExecutionResult]:
        """
        Execute a command on multiple connections.
        
        Args:
            connections: List of SSHConnection objects
            command: Command to execute
            timeout: Command timeout in seconds
            parallel: Execute in parallel
            progress_callback: Callback for progress updates
            
        Returns:
            List of ExecutionResult objects
        """
        self._stop_flag.clear()
        results: List[ExecutionResult] = []
        total = len(connections)
        completed = 0
        
        if parallel:
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                futures = {
                    executor.submit(
                        self.execute_on_connection,
                        conn,
                        command,
                        timeout,
                    ): conn
                    for conn in connections
                }
                
                for future in as_completed(futures):
                    if self._stop_flag.is_set():
                        executor.shutdown(wait=False)
                        break
                    
                    result = future.result()
                    results.append(result)
                    completed += 1
                    
                    if progress_callback:
                        progress_callback(completed, total, result)
        else:
            for conn in connections:
                if self._stop_flag.is_set():
                    break
                
                result = self.execute_on_connection(conn, command, timeout)
                results.append(result)
                completed += 1
                
                if progress_callback:
                    progress_callback(completed, total, result)
        
        return results
    
    def execute_batch_by_ids(
        self,
        connection_ids: List[str],
        command: str,
        timeout: int = 60,
        parallel: bool = True,
        progress_callback: Optional[Callable[[int, int, ExecutionResult], None]] = None,
    ) -> List[ExecutionResult]:
        """
        Execute a command on connections by IDs.
        
        Args:
            connection_ids: List of connection IDs
            command: Command to execute
            timeout: Command timeout in seconds
            parallel: Execute in parallel
            progress_callback: Callback for progress updates
            
        Returns:
            List of ExecutionResult objects
        """
        connections = []
        for conn_id in connection_ids:
            conn = self.config_manager.get_connection(conn_id)
            if conn:
                connections.append(conn)
        
        return self.execute_batch(
            connections,
            command,
            timeout,
            parallel,
            progress_callback,
        )
    
    def execute_batch_by_group(
        self,
        group: str,
        command: str,
        timeout: int = 60,
        parallel: bool = True,
        progress_callback: Optional[Callable[[int, int, ExecutionResult], None]] = None,
    ) -> List[ExecutionResult]:
        """
        Execute a command on all connections in a group.
        
        Args:
            group: Group name
            command: Command to execute
            timeout: Command timeout in seconds
            parallel: Execute in parallel
            progress_callback: Callback for progress updates
            
        Returns:
            List of ExecutionResult objects
        """
        connections = self.config_manager.get_connections_by_group(group)
        return self.execute_batch(
            connections,
            command,
            timeout,
            parallel,
            progress_callback,
        )
    
    def execute_script(
        self,
        connection: SSHConnection,
        script_path: Path,
        timeout: int = 300,
    ) -> ExecutionResult:
        """
        Execute a local script on a remote server.
        
        Args:
            connection: SSHConnection object
            script_path: Path to local script
            timeout: Execution timeout in seconds
            
        Returns:
            ExecutionResult object
        """
        if not script_path.exists():
            return ExecutionResult(
                connection_id=connection.id,
                connection_name=connection.name,
                host=connection.host,
                command=f"script:{script_path}",
                success=False,
                exit_code=-1,
                stdout="",
                stderr=f"Script not found: {script_path}",
                duration_ms=0,
                timestamp=datetime.now().isoformat(),
            )
        
        # Read script content
        with open(script_path, 'r') as f:
            script_content = f.read()
        
        return self.execute_on_connection(connection, script_content, timeout)
    
    def stop(self) -> None:
        """Stop all running executions."""
        self._stop_flag.set()
    
    def get_results_summary(
        self,
        results: List[ExecutionResult],
    ) -> Dict[str, Any]:
        """
        Get summary of execution results.
        
        Args:
            results: List of ExecutionResult objects
            
        Returns:
            Summary dictionary
        """
        total = len(results)
        successful = sum(1 for r in results if r.success)
        failed = total - successful
        total_duration = sum(r.duration_ms for r in results)
        
        return {
            "total": total,
            "successful": successful,
            "failed": failed,
            "success_rate": (successful / total * 100) if total > 0 else 0,
            "total_duration_ms": total_duration,
            "average_duration_ms": total_duration // total if total > 0 else 0,
            "hosts": {
                "successful": [r.host for r in results if r.success],
                "failed": [r.host for r in results if not r.success],
            },
        }
    
    def export_results(
        self,
        results: List[ExecutionResult],
        output_path: Path,
        format: str = "json",
    ) -> None:
        """
        Export results to a file.
        
        Args:
            results: List of ExecutionResult objects
            output_path: Output file path
            format: Output format (json, csv, txt)
        """
        import json
        import csv
        
        output_path = Path(output_path)
        
        if format == "json":
            data = {
                "timestamp": datetime.now().isoformat(),
                "summary": self.get_results_summary(results),
                "results": [
                    {
                        "connection_id": r.connection_id,
                        "connection_name": r.connection_name,
                        "host": r.host,
                        "command": r.command,
                        "success": r.success,
                        "exit_code": r.exit_code,
                        "stdout": r.stdout,
                        "stderr": r.stderr,
                        "duration_ms": r.duration_ms,
                        "timestamp": r.timestamp,
                    }
                    for r in results
                ],
            }
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        
        elif format == "csv":
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    "connection_name", "host", "command", "success",
                    "exit_code", "duration_ms", "timestamp"
                ])
                for r in results:
                    writer.writerow([
                        r.connection_name,
                        r.host,
                        r.command,
                        r.success,
                        r.exit_code,
                        r.duration_ms,
                        r.timestamp,
                    ])
        
        elif format == "txt":
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(f"Batch Execution Results - {datetime.now().isoformat()}\n")
                f.write("=" * 60 + "\n\n")
                
                summary = self.get_results_summary(results)
                f.write(f"Total: {summary['total']}\n")
                f.write(f"Successful: {summary['successful']}\n")
                f.write(f"Failed: {summary['failed']}\n")
                f.write(f"Success Rate: {summary['success_rate']:.1f}%\n\n")
                
                for r in results:
                    status = "✓" if r.success else "✗"
                    f.write(f"[{status}] {r.connection_name} ({r.host})\n")
                    f.write(f"    Command: {r.command}\n")
                    f.write(f"    Duration: {r.duration_ms}ms\n")
                    if r.stdout:
                        f.write(f"    Output: {r.stdout[:200]}...\n" if len(r.stdout) > 200 else f"    Output: {r.stdout}\n")
                    if r.stderr:
                        f.write(f"    Error: {r.stderr[:200]}...\n" if len(r.stderr) > 200 else f"    Error: {r.stderr}\n")
                    f.write("\n")
