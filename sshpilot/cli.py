"""
CLI Entry Point for SSHPilot
Command-line interface for SSH connection management.
"""

import argparse
import sys
import os
from pathlib import Path
from typing import Optional

from .config import ConfigManager, SSHConnection
from .manager import SSHConnectionManager
from .executor import BatchExecutor
from .recorder import RecordingManager, SessionPlayer
from .tui import run_tui
from . import __version__


def create_parser() -> argparse.ArgumentParser:
    """Create argument parser."""
    parser = argparse.ArgumentParser(
        prog="sshpilot",
        description="🚀 SSHPilot - Lightweight Terminal SSH Connection Intelligent Management Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  sshpilot                          Launch TUI interface
  sshpilot add myserver             Add a new connection interactively
  sshpilot connect myserver         Connect to 'myserver'
  sshpilot list                     List all connections
  sshpilot exec -g production "uptime"   Execute command on group
  sshpilot recordings               List session recordings
  sshpilot play recording.cast      Play a recorded session
        """,
    )
    
    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # TUI command (default)
    tui_parser = subparsers.add_parser("tui", help="Launch TUI interface")
    
    # Add command
    add_parser = subparsers.add_parser("add", help="Add a new SSH connection")
    add_parser.add_argument("name", help="Connection name")
    add_parser.add_argument("-H", "--host", required=True, help="Host address")
    add_parser.add_argument("-u", "--user", required=True, help="SSH username")
    add_parser.add_argument("-p", "--port", type=int, default=22, help="SSH port (default: 22)")
    add_parser.add_argument("-k", "--key", help="Path to private key file")
    add_parser.add_argument("-P", "--password", help="Password (will be stored)")
    add_parser.add_argument("-g", "--group", default="default", help="Connection group")
    add_parser.add_argument("-d", "--description", default="", help="Connection description")
    add_parser.add_argument("-t", "--tags", help="Comma-separated tags")
    
    # Connect command
    connect_parser = subparsers.add_parser("connect", help="Connect to an SSH server")
    connect_parser.add_argument("name", help="Connection name or ID")
    connect_parser.add_argument("--no-record", action="store_true", help="Disable session recording")
    
    # Quick connect command
    quick_parser = subparsers.add_parser("quick", help="Quick connect without saving")
    quick_parser.add_argument("host", help="Host address")
    quick_parser.add_argument("-u", "--user", required=True, help="SSH username")
    quick_parser.add_argument("-p", "--port", type=int, default=22, help="SSH port")
    quick_parser.add_argument("-k", "--key", help="Path to private key file")
    
    # List command
    list_parser = subparsers.add_parser("list", help="List all connections")
    list_parser.add_argument("-g", "--group", help="Filter by group")
    list_parser.add_argument("-f", "--format", choices=["table", "json", "simple"], 
                            default="table", help="Output format")
    
    # Edit command
    edit_parser = subparsers.add_parser("edit", help="Edit a connection")
    edit_parser.add_argument("name", help="Connection name or ID")
    edit_parser.add_argument("-H", "--host", help="New host address")
    edit_parser.add_argument("-u", "--user", help="New username")
    edit_parser.add_argument("-p", "--port", type=int, help="New port")
    edit_parser.add_argument("-g", "--group", help="New group")
    edit_parser.add_argument("-d", "--description", help="New description")
    
    # Delete command
    delete_parser = subparsers.add_parser("delete", help="Delete a connection")
    delete_parser.add_argument("name", help="Connection name or ID")
    delete_parser.add_argument("-f", "--force", action="store_true", help="Force delete without confirmation")
    
    # Exec command
    exec_parser = subparsers.add_parser("exec", help="Execute command on remote servers")
    exec_parser.add_argument("command", help="Command to execute")
    exec_parser.add_argument("-c", "--connections", help="Comma-separated connection names/IDs")
    exec_parser.add_argument("-g", "--group", help="Execute on all connections in group")
    exec_parser.add_argument("-t", "--timeout", type=int, default=60, help="Command timeout in seconds")
    exec_parser.add_argument("--parallel", action="store_true", default=True, help="Execute in parallel")
    exec_parser.add_argument("--serial", action="store_true", help="Execute serially")
    exec_parser.add_argument("-o", "--output", help="Output file for results")
    exec_parser.add_argument("-f", "--format", choices=["json", "csv", "txt"], default="txt", help="Output format")
    
    # Groups command
    groups_parser = subparsers.add_parser("groups", help="Manage connection groups")
    groups_parser.add_argument("-a", "--add", metavar="NAME", help="Add a new group")
    groups_parser.add_argument("-d", "--delete", metavar="NAME", help="Delete a group")
    
    # Recordings command
    recordings_parser = subparsers.add_parser("recordings", help="List session recordings")
    recordings_parser.add_argument("-d", "--delete", metavar="NAME", help="Delete a recording")
    recordings_parser.add_argument("--cleanup", type=int, metavar="DAYS", help="Delete recordings older than DAYS")
    
    # Play command
    play_parser = subparsers.add_parser("play", help="Play a recorded session")
    play_parser.add_argument("recording", help="Recording file name")
    play_parser.add_argument("-s", "--speed", type=float, default=1.0, help="Playback speed")
    
    # Test command
    test_parser = subparsers.add_parser("test", help="Test SSH connection")
    test_parser.add_argument("name", help="Connection name or ID")
    
    # Export/Import commands
    export_parser = subparsers.add_parser("export", help="Export connections to file")
    export_parser.add_argument("-o", "--output", default="sshpilot_export.json", help="Output file")
    
    import_parser = subparsers.add_parser("import", help="Import connections from file")
    import_parser.add_argument("file", help="Import file path")
    import_parser.add_argument("--replace", action="store_true", help="Replace existing connections")
    
    # Copy-id command
    copyid_parser = subparsers.add_parser("copy-id", help="Copy SSH public key to server")
    copyid_parser.add_argument("name", help="Connection name or ID")
    
    # Keygen command
    keygen_parser = subparsers.add_parser("keygen", help="Generate SSH key pair")
    keygen_parser.add_argument("-t", "--type", choices=["rsa", "ed25519", "ecdsa"], 
                               default="ed25519", help="Key type")
    keygen_parser.add_argument("-c", "--comment", help="Key comment")
    
    return parser


def cmd_add(args, config: ConfigManager) -> int:
    """Handle add command."""
    tags = args.tags.split(",") if args.tags else []
    
    connection = config.create_connection(
        name=args.name,
        host=args.host,
        username=args.user,
        port=args.port,
        auth_type="key" if args.key else "password",
        key_path=args.key,
        password=args.password,
        group=args.group,
        description=args.description,
        tags=tags,
    )
    
    print(f"✅ Connection '{args.name}' added successfully")
    print(f"   ID: {connection.id}")
    print(f"   Host: {connection.username}@{connection.host}:{connection.port}")
    return 0


def cmd_connect(args, config: ConfigManager) -> int:
    """Handle connect command."""
    manager = SSHConnectionManager(config)
    
    # Find connection
    connection = config.get_connection(args.name)
    if not connection:
        # Try by name
        for conn in config.get_all_connections():
            if conn.name == args.name:
                connection = conn
                break
    
    if not connection:
        print(f"❌ Connection not found: {args.name}", file=sys.stderr)
        return 1
    
    print(f"🔌 Connecting to {connection.name}...")
    return manager.connect(connection, record_session=not args.no_record)


def cmd_quick(args, config: ConfigManager) -> int:
    """Handle quick connect command."""
    manager = SSHConnectionManager(config)
    return manager.quick_connect(
        host=args.host,
        username=args.user,
        port=args.port,
        key_path=args.key,
    )


def cmd_list(args, config: ConfigManager) -> int:
    """Handle list command."""
    if args.group:
        connections = config.get_connections_by_group(args.group)
    else:
        connections = config.get_all_connections()
    
    if not connections:
        print("No connections found")
        return 0
    
    if args.format == "json":
        import json
        data = [conn.to_dict() for conn in connections]
        print(json.dumps(data, indent=2))
    
    elif args.format == "simple":
        for conn in connections:
            print(f"{conn.name}\t{conn.username}@{conn.host}:{conn.port}")
    
    else:  # table
        print(f"{'Name':<20} {'Host':<30} {'User':<15} {'Port':<6} {'Group':<10}")
        print("-" * 85)
        for conn in connections:
            print(f"{conn.name:<20} {conn.host:<30} {conn.username:<15} {conn.port:<6} {conn.group:<10}")
    
    return 0


def cmd_edit(args, config: ConfigManager) -> int:
    """Handle edit command."""
    connection = config.get_connection(args.name)
    if not connection:
        for conn in config.get_all_connections():
            if conn.name == args.name:
                connection = conn
                break
    
    if not connection:
        print(f"❌ Connection not found: {args.name}", file=sys.stderr)
        return 1
    
    # Update fields
    if args.host:
        connection.host = args.host
    if args.user:
        connection.username = args.user
    if args.port:
        connection.port = args.port
    if args.group:
        connection.group = args.group
    if args.description is not None:
        connection.description = args.description
    
    config.update_connection(connection)
    print(f"✅ Connection '{args.name}' updated successfully")
    return 0


def cmd_delete(args, config: ConfigManager) -> int:
    """Handle delete command."""
    connection = config.get_connection(args.name)
    if not connection:
        for conn in config.get_all_connections():
            if conn.name == args.name:
                connection = conn
                break
    
    if not connection:
        print(f"❌ Connection not found: {args.name}", file=sys.stderr)
        return 1
    
    if not args.force:
        confirm = input(f"Delete connection '{connection.name}'? [y/N] ")
        if confirm.lower() != 'y':
            print("Cancelled")
            return 0
    
    config.delete_connection(connection.id)
    print(f"✅ Connection '{connection.name}' deleted")
    return 0


def cmd_exec(args, config: ConfigManager) -> int:
    """Handle exec command."""
    executor = BatchExecutor(config)
    
    # Get connections
    if args.group:
        connections = config.get_connections_by_group(args.group)
    elif args.connections:
        conn_names = [c.strip() for c in args.connections.split(",")]
        connections = []
        for name in conn_names:
            conn = config.get_connection(name)
            if not conn:
                for c in config.get_all_connections():
                    if c.name == name:
                        conn = c
                        break
            if conn:
                connections.append(conn)
    else:
        print("❌ Specify --connections or --group", file=sys.stderr)
        return 1
    
    if not connections:
        print("No connections found", file=sys.stderr)
        return 1
    
    print(f"🚀 Executing on {len(connections)} server(s): {args.command}")
    print("-" * 60)
    
    def progress_callback(completed, total, result):
        status = "✅" if result.success else "❌"
        print(f"[{completed}/{total}] {status} {result.connection_name}: {result.duration_ms}ms")
    
    results = executor.execute_batch(
        connections,
        args.command,
        timeout=args.timeout,
        parallel=not args.serial,
        progress_callback=progress_callback,
    )
    
    # Print summary
    summary = executor.get_results_summary(results)
    print("-" * 60)
    print(f"Total: {summary['total']} | Success: {summary['successful']} | Failed: {summary['failed']}")
    print(f"Success rate: {summary['success_rate']:.1f}%")
    
    # Export if requested
    if args.output:
        executor.export_results(results, Path(args.output), args.format)
        print(f"Results exported to: {args.output}")
    
    return 0 if summary['failed'] == 0 else 1


def cmd_groups(args, config: ConfigManager) -> int:
    """Handle groups command."""
    if args.add:
        config.add_group(args.add)
        print(f"✅ Group '{args.add}' created")
        return 0
    
    if args.delete:
        if config.delete_group(args.delete):
            print(f"✅ Group '{args.delete}' deleted")
            return 0
        else:
            print(f"❌ Cannot delete group '{args.delete}'", file=sys.stderr)
            return 1
    
    # List groups
    groups = config.get_groups()
    print("Connection Groups:")
    print("-" * 40)
    for group in groups:
        count = len(config.get_connections_by_group(group))
        print(f"  {group:<20} ({count} connections)")
    
    return 0


def cmd_recordings(args, config: ConfigManager) -> int:
    """Handle recordings command."""
    recording_dir = Path(config.settings.get("recording_dir", ""))
    manager = RecordingManager(recording_dir)
    
    if args.delete:
        recording_path = manager.get_recording(args.delete)
        if recording_path:
            manager.delete_recording(recording_path)
            print(f"✅ Recording '{args.delete}' deleted")
            return 0
        else:
            print(f"❌ Recording not found: {args.delete}", file=sys.stderr)
            return 1
    
    if args.cleanup:
        deleted = manager.cleanup_old_recordings(args.cleanup)
        print(f"✅ Deleted {deleted} old recording(s)")
        return 0
    
    # List recordings
    recordings = manager.list_recordings()
    
    if not recordings:
        print("No recordings found")
        return 0
    
    print(f"{'Name':<40} {'Duration':<12} {'Size':<12}")
    print("-" * 70)
    
    for rec in recordings:
        duration = rec.get("duration_seconds", 0)
        size = rec.get("size_bytes", 0)
        print(f"{rec['name']:<40} {duration:.1f}s{'':<6} {size / 1024:.1f} KB")
    
    total_size = manager.get_total_size()
    print("-" * 70)
    print(f"Total: {len(recordings)} recordings, {total_size / 1024 / 1024:.2f} MB")
    
    return 0


def cmd_play(args, config: ConfigManager) -> int:
    """Handle play command."""
    recording_dir = Path(config.settings.get("recording_dir", ""))
    manager = RecordingManager(recording_dir)
    
    recording_path = manager.get_recording(args.recording)
    if not recording_path:
        # Try as direct path
        recording_path = Path(args.recording)
        if not recording_path.exists():
            print(f"❌ Recording not found: {args.recording}", file=sys.stderr)
            return 1
    
    player = SessionPlayer(recording_path)
    
    if not player.load():
        print(f"❌ Failed to load recording: {args.recording}", file=sys.stderr)
        return 1
    
    info = player.get_info()
    print(f"🎬 Playing: {args.recording}")
    print(f"   Duration: {info['duration_seconds']:.1f}s")
    print(f"   Speed: {args.speed}x")
    print("-" * 40)
    
    player.play(speed=args.speed)
    
    return 0


def cmd_test(args, config: ConfigManager) -> int:
    """Handle test command."""
    manager = SSHConnectionManager(config)
    
    connection = config.get_connection(args.name)
    if not connection:
        for conn in config.get_all_connections():
            if conn.name == args.name:
                connection = conn
                break
    
    if not connection:
        print(f"❌ Connection not found: {args.name}", file=sys.stderr)
        return 1
    
    print(f"🔍 Testing connection to {connection.name}...")
    result = manager.test_connection(connection)
    
    if result["success"]:
        print(f"✅ Connection successful ({result['time_ms']}ms)")
        return 0
    else:
        print(f"❌ Connection failed: {result['message']}")
        return 1


def cmd_export(args, config: ConfigManager) -> int:
    """Handle export command."""
    output_path = Path(args.output)
    config.export_config(output_path)
    print(f"✅ Configuration exported to: {output_path}")
    return 0


def cmd_import(args, config: ConfigManager) -> int:
    """Handle import command."""
    import_path = Path(args.file)
    if not import_path.exists():
        print(f"❌ File not found: {args.file}", file=sys.stderr)
        return 1
    
    count = config.import_config(import_path, merge=not args.replace)
    print(f"✅ Imported {count} connection(s)")
    return 0


def cmd_copy_id(args, config: ConfigManager) -> int:
    """Handle copy-id command."""
    manager = SSHConnectionManager(config)
    
    connection = config.get_connection(args.name)
    if not connection:
        for conn in config.get_all_connections():
            if conn.name == args.name:
                connection = conn
                break
    
    if not connection:
        print(f"❌ Connection not found: {args.name}", file=sys.stderr)
        return 1
    
    print(f"🔑 Copying SSH key to {connection.name}...")
    result = manager.copy_id(connection)
    
    if result["success"]:
        print(f"✅ {result['message']}")
        return 0
    else:
        print(f"❌ {result['message']}")
        return 1


def cmd_keygen(args, config: ConfigManager) -> int:
    """Handle keygen command."""
    manager = SSHConnectionManager(config)
    
    print(f"🔑 Generating {args.type} SSH key...")
    result = manager.generate_ssh_key(key_type=args.type, comment=args.comment)
    
    if result["success"]:
        print(f"✅ {result['message']}")
        return 0
    else:
        print(f"❌ {result['message']}")
        return 1


def main() -> int:
    """Main entry point."""
    parser = create_parser()
    args = parser.parse_args()
    
    config = ConfigManager()
    
    # No command - launch TUI
    if not args.command:
        try:
            run_tui()
            return 0
        except RuntimeError as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1
    
    # Route to command handlers
    commands = {
        "tui": lambda: (run_tui(), 0)[1],
        "add": lambda: cmd_add(args, config),
        "connect": lambda: cmd_connect(args, config),
        "quick": lambda: cmd_quick(args, config),
        "list": lambda: cmd_list(args, config),
        "edit": lambda: cmd_edit(args, config),
        "delete": lambda: cmd_delete(args, config),
        "exec": lambda: cmd_exec(args, config),
        "groups": lambda: cmd_groups(args, config),
        "recordings": lambda: cmd_recordings(args, config),
        "play": lambda: cmd_play(args, config),
        "test": lambda: cmd_test(args, config),
        "export": lambda: cmd_export(args, config),
        "import": lambda: cmd_import(args, config),
        "copy-id": lambda: cmd_copy_id(args, config),
        "keygen": lambda: cmd_keygen(args, config),
    }
    
    if args.command in commands:
        return commands[args.command]()
    else:
        parser.print_help()
        return 0


if __name__ == "__main__":
    sys.exit(main())
