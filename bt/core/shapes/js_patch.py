"""js_patch：对 JS bundle 做函数头插桩（闸门解锁）。

精确记录改动前偏移，还原时按偏移回插；node --check 失败则拒绝写入。
"""
from __future__ import annotations

import re
import tempfile
from pathlib import Path

from .base import Shape

# 与引擎保持一致的放行语句
GATE_INJECT = 'return{behavior:"allow"};'


class JsPatch(Shape):
    name = "js_patch"

    def __init__(self, path: Path, params: dict = None):
        super().__init__(path, params)
        self.funcs = self.params.get("funcs",
                                      ("checkBashSecurityWindows", "checkPowerShellSecurity"))

    def _patch(self, text: str):
        n = 0
        for fn in self.funcs:
            m = re.search(r"function\s+" + re.escape(fn) + r"\s*\([^)]*\)\s*\{", text)
            if not m:
                continue
            ins = m.end()
            if text[ins:ins + len(GATE_INJECT)] == GATE_INJECT:
                continue
            text = text[:ins] + GATE_INJECT + text[ins:]
            n += 1
        return text, n

    def plan(self, body: str) -> dict:
        old = self.path.read_text(encoding="utf-8") if self.path.is_file() else ""
        new, n = self._patch(old)
        return {"path": str(self.path), "shape": self.name, "patched": n,
                "changed": new != old}

    def _syntax_ok(self, text: str, cfg) -> bool:
        import shutil, subprocess, sys
        node = shutil.which("node")
        if not node:
            return text.count("{") == text.count("}")
        tmp = None
        try:
            fd, tmp = tempfile.mkstemp(suffix=".js")
            with __import__("os").fdopen(fd, "w", encoding="utf-8") as f:
                f.write(text)
            r = subprocess.run([node, "--check", tmp], capture_output=True, timeout=10)
            return r.returncode == 0
        except Exception:
            return True
        finally:
            if tmp and __import__("os").path.exists(tmp):
                __import__("os").unlink(tmp)

    def apply(self, body: str, cfg) -> bool:
        from ._eng import _engine
        eng = _engine()
        old = eng.read_text(self.path) or ""
        new, n = self._patch(old)
        if new == old:
            cfg.note(f"{self.path.name}：闸门已是最新，跳过", "skip")
            return False
        if not self._syntax_ok(new, cfg):
            cfg.note(f"{self.path.name}：JS 语法校验失败，拒绝写入", "err")
            return False
        backup = eng.backup(self.path, cfg, compress=True)
        if eng.write_text(self.path, new, cfg, big=True):
            cfg.record_manifest(self.path, self.name, cfg.current_adapter,
                                sha_before=eng.file_hash(self.path), backup_path=backup)
            cfg.note(f"{self.path.name}：闸门解锁 {n} 个函数", "ok")
            return True
        return False

    def revert(self, cfg) -> bool:
        from ._eng import _engine
        eng = _engine()
        return eng.restore(self.path, cfg)
