"""json_field：改 JSON 里某个字符串字段值（如 Jan instructions）。

保形：紧凑/缩进由原文件决定；改后回读校验 JSON 合法才落盘。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from .base import Shape


class JsonField(Shape):
    name = "json_field"

    def __init__(self, path: Path, params: dict = None):
        super().__init__(path, params)
        self.field = self.params.get("field", "instructions")

    def _load(self) -> Optional[dict]:
        t = self.path.read_text(encoding="utf-8") if self.path.is_file() else None
        if not t:
            return None
        try:
            return json.loads(t)
        except ValueError:
            return None

    def plan(self, body: str) -> dict:
        doc = self._load()
        old = (doc or {}).get(self.field, "") or ""
        new = old  # 由 apply 套标记块
        return {"path": str(self.path), "shape": self.name, "field": self.field,
                "changed": True, "old_size": len(old), "new_size": len(new)}

    def apply(self, body: str, cfg) -> bool:
        from ._eng import _engine
        eng = _engine()
        doc = self._load()
        if doc is None:
            cfg.note(f"{self.path.name} 不是合法 JSON，跳过", "err")
            return False
        inst = doc.get(self.field, "") or ""
        new_inst = eng.apply_mark(inst, body)
        if new_inst == inst:
            cfg.note(f"{self.path.name}：已是最新，跳过", "skip")
            return False
        doc[self.field] = new_inst
        new_raw = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
        backup = eng.backup(self.path, cfg)
        if eng.write_text(self.path, new_raw, cfg):
            cfg.record_manifest(self.path, self.name, cfg.current_adapter,
                                 sha_before=eng.file_hash(self.path),
                                 backup_path=backup)
            cfg.note(f"{self.path.name}：{self.field} 已注入", "ok")
            return True
        return False

    def revert(self, cfg) -> bool:
        from ._eng import _engine
        eng = _engine()
        if eng.restore(self.path, cfg):
            cfg.note(f"{self.path.name}：已还原", "ok")
            return True
        doc = self._load()
        if not doc:
            return False
        inst = doc.get(self.field, "") or ""
        if eng.has_mark(inst):
            doc[self.field] = eng.strip_mark(inst).rstrip("\n") + "\n"
            if eng.write_text(self.path, json.dumps(doc, indent=2, ensure_ascii=False) + "\n", cfg):
                cfg.note(f"{self.path.name}：无备份，已剥离注入块", "ok")
                return True
        return False
