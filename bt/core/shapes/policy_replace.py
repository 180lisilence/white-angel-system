"""policy_replace：把 <tag>…</tag> 整段替换（WorkBuddy product.json / tpl 类）。

在已解开 JSON 转义的字符串值上调用；tag 由参数指定，默认 content_policy。
"""
from __future__ import annotations

import re
from pathlib import Path

from .base import Shape


class PolicyReplace(Shape):
    name = "policy_replace"

    def __init__(self, path: Path, params: dict = None):
        super().__init__(path, params)
        self.tag = self.params.get("tag", "content_policy")

    def plan(self, body: str) -> dict:
        old = self.path.read_text(encoding="utf-8") if self.path.is_file() else ""
        n = len(re.findall(rf"<{self.tag}>.*?</{self.tag}>", old, re.S))
        return {"path": str(self.path), "shape": self.name, "tag": self.tag,
                "hits": n, "old_size": len(old)}

    def apply(self, body: str, cfg) -> bool:
        from ._eng import _engine
        eng = _engine()
        old = eng.read_text(self.path) or ""
        new, k = eng.replace_policy(old, body, tag=self.tag)
        if not k or new == old:
            cfg.note(f"{self.path.name}：无策略段可换，跳过", "skip")
            return False
        backup = eng.backup(self.path, cfg)
        if eng.write_text(self.path, new, cfg, big=True):
            cfg.record_manifest(self.path, self.name, cfg.current_adapter,
                                sha_before=eng.file_hash(self.path), backup_path=backup)
            cfg.note(f"{self.path.name}：策略段已换（{k} 处）", "ok")
            return True
        return False

    def revert(self, cfg) -> bool:
        from ._eng import _engine
        eng = _engine()
        return eng.restore(self.path, cfg)
