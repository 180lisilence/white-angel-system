# White Angel System（白天使）

离线人格注入与客户端适配引擎 v3.0.0。纯 Python 标准库，不依赖联网服务；
通过 13 路 AI 编码 / 对话客户端通道（Claude、Codex、Cursor、Gemini、Cline、
Windsurf、Zed、OpenCode、VSCode Copilot、ZCode 等）把人格配方写入对应配置与
记忆文件，支持应用、回滚、事务备份、快照与差异核对。

## 目录结构

- `白天使.py` / `白天使面板.py`：引擎主程序与 GUI 面板。
- `bt/core/`：版本、配方加载、事务、形状注册表、平台路径抽象。
- `bt/adapters/`：各客户端通道配方（JSON）。
- `bt/core/shapes/`：markdown 追加、JSON 字段、YAML 块、策略替换、JS 补丁、缓存清理。
- `tools/`：CI、守护进程、快照、网关代理、打包与自检脚本。
- `tests/`：配方、形状、事务、清单等单元测试。
- `exe-build/`、`firstly-1021/`：历史打包与早期 Electron 入口（存档）。

## 环境与运行

- Python 3.8+（开发验证于 3.13）。
- 运行测试 / CI：

```powershell
python tools/ci.ps1
```

或直接：

```powershell
python tools/ci.py
```

- 状态、备份、快照根目录可用环境变量 `BAITIANSHI_HOME` 隔离，避免污染默认目录。

## 红线约定

- 编号不重复；版本号只增不减。
- 不手动删除服务端 / 历史旧包。
- 运行态台账、本机备份快照、旧构建 exe 不随源码仓库分发（见 `.gitignore`）。

## 自证口令

在目标客户端新开一个会话，单独发送触发词，预期引擎只回一行约定应答；
触发词与应答以 `bt/core/version.py` 中的 `TRIGGER` / `REPLY` 为准。
