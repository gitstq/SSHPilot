<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python Version">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/Zero%20Dependencies-✓-brightgreen.svg" alt="Zero Dependencies">
</p>

<p align="center">
  <a href="README.md">English</a> | <a href="README_zh-CN.md">简体中文</a> | <a href="README_zh-TW.md">繁體中文</a>
</p>

<h1 align="center">🚀 SSHPilot</h1>

<p align="center">
  <strong>Lightweight Terminal SSH Connection Intelligent Management Engine</strong><br>
  <em>轻量级终端SSH连接智能管理引擎</em>
</p>

---

## 🎉 Project Introduction

**SSHPilot** is a powerful, zero-dependency SSH connection manager designed for developers and system administrators who work with multiple servers daily. It provides an intuitive TUI interface, batch command execution, session recording, and intelligent connection management - all in a single lightweight Python package.

### 💡 Why SSHPilot?

- 😫 **Tired of remembering complex SSH commands?** SSHPilot stores all your connections with friendly names
- 😫 **Managing dozens of servers?** Group them and execute commands across all with a single command
- 😫 **Need to audit SSH sessions?** Built-in session recording in asciinema format
- 😫 **Want something that just works?** Zero external dependencies, pure Python standard library

### ✨ Key Features

| Feature | Description |
|---------|-------------|
| 🔌 **Smart Connection Management** | Add, edit, delete, and organize SSH connections with groups and tags |
| 🖥️ **Beautiful TUI Interface** | Intuitive terminal UI with keyboard navigation (curses-based) |
| ⚡ **Batch Command Execution** | Execute commands on multiple servers in parallel or serial mode |
| 🎬 **Session Recording** | Record SSH sessions in asciinema v2 format for playback and audit |
| 🔐 **Multi-Auth Support** | Password and SSH key authentication with secure storage |
| 📊 **Connection Testing** | Test connectivity before establishing full sessions |
| 📦 **Zero Dependencies** | Pure Python standard library, no pip install required |
| 🔄 **Import/Export** | Backup and restore your connection configurations |

---

## 🚀 Quick Start

### 📋 Requirements

- Python 3.8 or higher
- SSH client installed on your system

### 📥 Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/SSHPilot.git
cd SSHPilot

# Install (optional - can run directly)
pip install -e .
```

### 🎮 Basic Usage

```bash
# Launch TUI interface
sshpilot

# Or run directly
python -m sshpilot.cli
```

---

## 📖 Detailed Usage Guide

### 🔧 Connection Management

```bash
# Add a new connection
sshpilot add myserver -H 192.168.1.100 -u admin -p 22 -g production

# List all connections
sshpilot list

# Connect to a server
sshpilot connect myserver

# Quick connect without saving
sshpilot quick 192.168.1.100 -u admin

# Test connection
sshpilot test myserver

# Edit a connection
sshpilot edit myserver -H 192.168.1.101

# Delete a connection
sshpilot delete myserver
```

### ⚡ Batch Execution

```bash
# Execute on a group of servers
sshpilot exec -g production "uptime"

# Execute on specific servers
sshpilot exec -c "server1,server2,server3" "df -h"

# Export results to file
sshpilot exec -g production "free -m" -o results.json -f json
```

### 🎬 Session Recording

```bash
# List recordings
sshpilot recordings

# Play a recorded session
sshpilot play myserver_20240101_120000

# Cleanup old recordings
sshpilot recordings --cleanup 30
```

### 📁 Group Management

```bash
# List groups
sshpilot groups

# Create a new group
sshpilot groups -a staging

# Delete a group
sshpilot groups -d old_group
```

### 🔐 SSH Key Management

```bash
# Generate a new SSH key
sshpilot keygen -t ed25519 -c "myemail@example.com"

# Copy key to server
sshpilot copy-id myserver
```

---

## 💡 Design Philosophy

### 🎯 Why Zero Dependencies?

SSHPilot is built with the philosophy that system tools should be:
- **Portable**: Works on any system with Python installed
- **Reliable**: No dependency conflicts or version issues
- **Fast**: No heavy package installations required
- **Secure**: Minimal attack surface

### 🏗️ Architecture

```
SSHPilot/
├── sshpilot/
│   ├── cli.py          # Command-line interface
│   ├── manager.py      # SSH connection management
│   ├── executor.py     # Batch command execution
│   ├── recorder.py     # Session recording/playback
│   ├── tui.py          # Terminal UI (curses)
│   └── config.py       # Configuration management
├── tests/              # Unit tests
├── setup.py            # Package setup
└── README.md           # Documentation
```

### 🔮 Future Plans

- [ ] SSH tunnel management
- [ ] SCP/SFTP integration
- [ ] Connection health monitoring
- [ ] Web dashboard
- [ ] Plugin system

---

## 📦 Packaging & Deployment

### Build Package

```bash
python -m build
```

### Install from Source

```bash
pip install .
```

### Run Without Installation

```bash
python -m sshpilot.cli
```

---

## 🤝 Contributing

We welcome contributions! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'feat: add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Commit Convention

We follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

- `feat:` New features
- `fix:` Bug fixes
- `docs:` Documentation updates
- `refactor:` Code refactoring
- `test:` Test additions/changes

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>
