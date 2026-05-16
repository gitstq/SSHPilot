<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python版本">
  <img src="https://img.shields.io/badge/许可证-MIT-green.svg" alt="许可证">
  <img src="https://img.shields.io/badge/零依赖-✓-brightgreen.svg" alt="零依赖">
</p>

<p align="center">
  <a href="README.md">English</a> | <a href="README_zh-CN.md">简体中文</a> | <a href="README_zh-TW.md">繁體中文</a>
</p>

<h1 align="center">🚀 SSHPilot</h1>

<p align="center">
  <strong>轻量级终端SSH连接智能管理引擎</strong><br>
  <em>Lightweight Terminal SSH Connection Intelligent Management Engine</em>
</p>

---

## 🎉 项目介绍

**SSHPilot** 是一款功能强大、零依赖的SSH连接管理工具，专为每天需要管理多台服务器的开发者和系统管理员设计。它提供直观的TUI界面、批量命令执行、会话录制和智能连接管理——所有功能集成在一个轻量级的Python包中。

### 💡 为什么选择SSHPilot？

- 😫 **厌倦了记住复杂的SSH命令？** SSHPilot用友好的名称存储所有连接
- 😫 **管理几十台服务器？** 分组管理，一条命令批量执行
- 😫 **需要审计SSH会话？** 内置asciinema格式的会话录制功能
- 😫 **想要开箱即用？** 零外部依赖，纯Python标准库实现

### ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🔌 **智能连接管理** | 添加、编辑、删除SSH连接，支持分组和标签 |
| 🖥️ **美观TUI界面** | 直观的终端界面，键盘导航（基于curses） |
| ⚡ **批量命令执行** | 并行或串行在多台服务器执行命令 |
| 🎬 **会话录制** | 以asciinema v2格式录制SSH会话，支持回放和审计 |
| 🔐 **多种认证方式** | 支持密码和SSH密钥认证，安全存储 |
| 📊 **连接测试** | 建立完整会话前测试连通性 |
| 📦 **零依赖** | 纯Python标准库，无需pip安装额外依赖 |
| 🔄 **导入/导出** | 备份和恢复连接配置 |

---

## 🚀 快速开始

### 📋 环境要求

- Python 3.8 或更高版本
- 系统已安装SSH客户端

### 📥 安装方式

```bash
# 克隆仓库
git clone https://github.com/gitstq/SSHPilot.git
cd SSHPilot

# 安装（可选 - 可直接运行）
pip install -e .
```

### 🎮 基本用法

```bash
# 启动TUI界面
sshpilot

# 或直接运行
python -m sshpilot.cli
```

---

## 📖 详细使用指南

### 🔧 连接管理

```bash
# 添加新连接
sshpilot add myserver -H 192.168.1.100 -u admin -p 22 -g production

# 列出所有连接
sshpilot list

# 连接到服务器
sshpilot connect myserver

# 快速连接（不保存）
sshpilot quick 192.168.1.100 -u admin

# 测试连接
sshpilot test myserver

# 编辑连接
sshpilot edit myserver -H 192.168.1.101

# 删除连接
sshpilot delete myserver
```

### ⚡ 批量执行

```bash
# 在一组服务器上执行
sshpilot exec -g production "uptime"

# 在指定服务器上执行
sshpilot exec -c "server1,server2,server3" "df -h"

# 导出结果到文件
sshpilot exec -g production "free -m" -o results.json -f json
```

### 🎬 会话录制

```bash
# 列出录制文件
sshpilot recordings

# 播放录制的会话
sshpilot play myserver_20240101_120000

# 清理旧录制
sshpilot recordings --cleanup 30
```

### 📁 分组管理

```bash
# 列出分组
sshpilot groups

# 创建新分组
sshpilot groups -a staging

# 删除分组
sshpilot groups -d old_group
```

### 🔐 SSH密钥管理

```bash
# 生成新的SSH密钥
sshpilot keygen -t ed25519 -c "myemail@example.com"

# 复制密钥到服务器
sshpilot copy-id myserver
```

---

## 💡 设计理念

### 🎯 为什么选择零依赖？

SSHPilot的设计理念是系统工具应该：
- **可移植**：在任何安装了Python的系统上运行
- **可靠**：没有依赖冲突或版本问题
- **快速**：无需安装大量依赖包
- **安全**：最小化攻击面

### 🏗️ 架构设计

```
SSHPilot/
├── sshpilot/
│   ├── cli.py          # 命令行接口
│   ├── manager.py      # SSH连接管理
│   ├── executor.py     # 批量命令执行
│   ├── recorder.py     # 会话录制/回放
│   ├── tui.py          # 终端UI (curses)
│   └── config.py       # 配置管理
├── tests/              # 单元测试
├── setup.py            # 包安装配置
└── README.md           # 文档
```

### 🔮 迭代规划

- [ ] SSH隧道管理
- [ ] SCP/SFTP集成
- [ ] 连接健康监控
- [ ] Web仪表板
- [ ] 插件系统

---

## 📦 打包与部署

### 构建安装包

```bash
python -m build
```

### 从源码安装

```bash
pip install .
```

### 无需安装直接运行

```bash
python -m sshpilot.cli
```

---

## 🤝 贡献指南

欢迎贡献代码！请遵循以下规范：

1. Fork本仓库
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'feat: 添加新功能'`)
4. 推送分支 (`git push origin feature/amazing-feature`)
5. 创建Pull Request

### 提交规范

我们遵循 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

- `feat:` 新功能
- `fix:` 问题修复
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关

---

## 📄 开源协议

本项目采用MIT协议开源 - 详见 [LICENSE](LICENSE) 文件。

---

<p align="center">
  由 <a href="https://github.com/gitstq">gitstq</a> 用 ❤️ 制作
</p>
