<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python版本">
  <img src="https://img.shields.io/badge/授權條款-MIT-green.svg" alt="授權條款">
  <img src="https://img.shields.io/badge/零依賴-✓-brightgreen.svg" alt="零依賴">
</p>

<p align="center">
  <a href="README.md">English</a> | <a href="README_zh-CN.md">简体中文</a> | <a href="README_zh-TW.md">繁體中文</a>
</p>

<h1 align="center">🚀 SSHPilot</h1>

<p align="center">
  <strong>輕量級終端SSH連線智慧管理引擎</strong><br>
  <em>Lightweight Terminal SSH Connection Intelligent Management Engine</em>
</p>

---

## 🎉 專案介紹

**SSHPilot** 是一款功能強大、零依賴的SSH連線管理工具，專為每天需要管理多台伺服器的開發者和系統管理員設計。它提供直觀的TUI介面、批次命令執行、連線錄製和智慧連線管理——所有功能整合在一個輕量級的Python套件中。

### 💡 為什麼選擇SSHPilot？

- 😫 **厭倦了記住複雜的SSH指令？** SSHPilot用友善的名稱儲存所有連線
- 😫 **管理幾十台伺服器？** 分組管理，一條指令批次執行
- 😫 **需要稽核SSH連線？** 內建asciinema格式的連線錄製功能
- 😫 **想要開箱即用？** 零外部依賴，純Python標準函式庫實作

### ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🔌 **智慧連線管理** | 新增、編輯、刪除SSH連線，支援分組和標籤 |
| 🖥️ **美觀TUI介面** | 直覺的終端介面，鍵盤導航（基於curses） |
| ⚡ **批次命令執行** | 平行或序列在多台伺服器執行指令 |
| 🎬 **連線錄製** | 以asciinema v2格式錄製SSH連線，支援回放和稽核 |
| 🔐 **多種認證方式** | 支援密碼和SSH金鑰認證，安全儲存 |
| 📊 **連線測試** | 建立完整連線前測試連通性 |
| 📦 **零依賴** | 純Python標準函式庫，無需pip安裝額外依賴 |
| 🔄 **匯入/匯出** | 備份和還原連線設定 |

---

## 🚀 快速開始

### 📋 環境需求

- Python 3.8 或更高版本
- 系統已安裝SSH客戶端

### 📥 安裝方式

```bash
# 複製儲存庫
git clone https://github.com/gitstq/SSHPilot.git
cd SSHPilot

# 安裝（選用 - 可直接執行）
pip install -e .
```

### 🎮 基本用法

```bash
# 啟動TUI介面
sshpilot

# 或直接執行
python -m sshpilot.cli
```

---

## 📖 詳細使用指南

### 🔧 連線管理

```bash
# 新增連線
sshpilot add myserver -H 192.168.1.100 -u admin -p 22 -g production

# 列出所有連線
sshpilot list

# 連線到伺服器
sshpilot connect myserver

# 快速連線（不儲存）
sshpilot quick 192.168.1.100 -u admin

# 測試連線
sshpilot test myserver

# 編輯連線
sshpilot edit myserver -H 192.168.1.101

# 刪除連線
sshpilot delete myserver
```

### ⚡ 批次執行

```bash
# 在一組伺服器上執行
sshpilot exec -g production "uptime"

# 在指定伺服器上執行
sshpilot exec -c "server1,server2,server3" "df -h"

# 匯出結果到檔案
sshpilot exec -g production "free -m" -o results.json -f json
```

### 🎬 連線錄製

```bash
# 列出錄製檔案
sshpilot recordings

# 播放錄製的連線
sshpilot play myserver_20240101_120000

# 清理舊錄製
sshpilot recordings --cleanup 30
```

### 📁 分組管理

```bash
# 列出分組
sshpilot groups

# 建立新分組
sshpilot groups -a staging

# 刪除分組
sshpilot groups -d old_group
```

### 🔐 SSH金鑰管理

```bash
# 產生新的SSH金鑰
sshpilot keygen -t ed25519 -c "myemail@example.com"

# 複製金鑰到伺服器
sshpilot copy-id myserver
```

---

## 💡 設計理念

### 🎯 為什麼選擇零依賴？

SSHPilot的設計理念是系統工具應該：
- **可攜**：在任何安裝了Python的系統上執行
- **可靠**：沒有依賴衝突或版本問題
- **快速**：無需安裝大量依賴套件
- **安全**：最小化攻擊面

### 🏗️ 架構設計

```
SSHPilot/
├── sshpilot/
│   ├── cli.py          # 命令列介面
│   ├── manager.py      # SSH連線管理
│   ├── executor.py     # 批次命令執行
│   ├── recorder.py     # 連線錄製/回放
│   ├── tui.py          # 終端UI (curses)
│   └── config.py       # 設定管理
├── tests/              # 單元測試
├── setup.py            # 套件安裝設定
└── README.md           # 文件
```

### 🔮 迭代規劃

- [ ] SSH隧道管理
- [ ] SCP/SFTP整合
- [ ] 連線健康監控
- [ ] Web儀表板
- [ ] 外掛系統

---

## 📦 打包與部署

### 建置安裝套件

```bash
python -m build
```

### 從原始碼安裝

```bash
pip install .
```

### 無需安裝直接執行

```bash
python -m sshpilot.cli
```

---

## 🤝 貢獻指南

歡迎貢獻程式碼！請遵循以下規範：

1. Fork本儲存庫
2. 建立功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交變更 (`git commit -m 'feat: 新增新功能'`)
4. 推送分支 (`git push origin feature/amazing-feature`)
5. 建立Pull Request

### 提交規範

我們遵循 [Conventional Commits](https://www.conventionalcommits.org/) 規範：

- `feat:` 新功能
- `fix:` 問題修復
- `docs:` 文件更新
- `refactor:` 程式碼重構
- `test:` 測試相關

---

## 📄 開源授權

本專案採用MIT授權條款開源 - 詳見 [LICENSE](LICENSE) 檔案。

---

<p align="center">
  由 <a href="https://github.com/gitstq">gitstq</a> 用 ❤️ 製作
</p>
