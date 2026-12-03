"""yaml_block：在 YAML 顶层/某键下写入一段文本块（DSH agent.cordis.yml 类）。

不引第三方 yaml：用行级 upsert，保留原缩进与注释。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional

from .base import Shape


class YamlBlock(Shape):
    name = "yaml_block"

    def __init__(self, path: Path, params: dict = None):
        super().__init__(path, params)
        self.key = self.params.get("key", "system_prompt")

    def _block(self, body: str) -> List[str]:
        from ._eng import _engine
        eng = _engine()
        return [f"{eng.MARK_BEGIN}", body.rstrip(), eng.MARK_END]

    def plan(self, body: str) -> dict:
        old = self.path.read_text(encoding="utf-8") if self.path.is_file() else ""
        return {"path": str(self.path), "shape": self.name, "key": self.key,
                "changed": True, "old_size": len(old)}

    def apply(self, body: str, cfg) -> bool:
        from ._eng import _engine
        eng = _engine()
        old = self.path.read_text(encoding="utf-8") if self.path.is_file() else ""
        lines = old.splitlines()
        block = self._block(body)
        # 找现有键
        pat = re.compile(rf"^(\s*){re.escape(self.key)}:\s*\|?\s*$")
        out: List[str] = []
        replaced = False
        i = 0
        while i < len(lines):
            m = pat.match(lines[i])
            if m:
                indent = m.group(1) + "  "
                out.append(lines[i])
                out.extend(indent + b for b in block)
                # 跳过旧的同键后续行（直到下一个同级/更浅键）
                i += 1
                while i < len(lines) and (lines[i].startswith(" ") or lines[i].strip() == ""):
                    i += 1
                replaced = True
                continue
            out.append(lines[i])
            i += 1
        if not replaced:
            out.append(f"{self.key}: |")
            out.extend("  " + b for b in block)
        new = "\n".join(out).rstrip("\n") + "\n"
        if new == old:
            cfg.note(f"{self.path.name}：已是最新，跳过", "skip")
            return False
        backup = eng.backup(self.path, cfg)
        if eng.write_text(self.path, new, cfg):
            cfg.record_manifest(self.path, self.name, cfg.current_adapter,
                                sha_before=eng.file_hash(self.path), backup_path=backup)
            cfg.note(f"{self.path.name}：YAML 块已写入", "ok")
            return True
        return False

    def revert(self, cfg) -> bool:
        from ._eng import _engine
        eng = _engine()
        return eng.restore(self.path, cfg)
