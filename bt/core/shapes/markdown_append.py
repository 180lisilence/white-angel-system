"""markdown_append：文件尾追加标记块。"""
from __future__ import annotations

import sys
from pathlib import Path

from .base import Shape

# 从引擎借常量（避免循环 import，延迟加载）
def _engine():
    import importlib.util
    root = Path(__file__).resolve().parent.parent.parent.parent
    spec = importlib.util.spec_from_file_location("bt_engine", root / "白天使.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class MarkdownAppend(Shape):
    name = "markdown_append"

    def plan(self, body: str) -> dict:
        eng = _engine()
        old = eng.read_text(self.path) or ""
        new = eng.apply_mark(old, body)
        changed = new != old
        return {
            "path": str(self.path),
            "shape": self.name,
            "changed": changed,
            "old_size": len(old),
            "new_size": len(new),
        }

    def apply(self, body: str, cfg) -> bool:
        eng = _engine()
        old = eng.read_text(self.path) or ""
        new = eng.apply_mark(old, body)
        if new == old:
            cfg.note(f"{self.path.name}：已是最新，跳过", "skip")
            return False
        eng.backup(self.path, cfg)
        ok = eng.write_text(self.path, new, cfg)
        if ok:
            cfg.note(f"{self.path.name}：已注入（{len(old)}→{len(new)} 字符）", "ok")
        return ok

    def revert(self, cfg) -> bool:
        eng = _engine()
        if eng.restore(self.path, cfg):
            cfg.note(f"{self.path.name}：已还原", "ok")
            return True
        t = eng.read_text(self.path)
        if t and eng.has_mark(t):
            new = eng.strip_mark(t).rstrip("\n") + "\n"
            if eng.write_text(self.path, new, cfg):
                cfg.note(f"{self.path.name}：无可用原文备份，已剥离注入块", "ok")
                return True
        return False
