"""cache_purge：删掉运行时缓存文件，让客户端从已放宽配置重建。

还原时不主动重建；若缓存仍带注入痕迹则删除（绝不留注入版）。
"""
from __future__ import annotations

from pathlib import Path

from .base import Shape


class CachePurge(Shape):
    name = "cache_purge"

    def plan(self, body: str) -> dict:
        exists = self.path.is_file()
        return {"path": str(self.path), "shape": self.name, "exists": exists,
                "changed": exists}

    def apply(self, body: str, cfg) -> bool:
        from ._eng import _engine
        eng = _engine()
        if not self.path.exists():
            cfg.note(f"缓存 {self.path.name} 不存在，跳过", "skip")
            return False
        if cfg.dry:
            cfg.note(f"预演：会删运行时缓存 {self.path.name}")
            return True
        try:
            self.path.unlink()
            cfg.note(f"已清运行时缓存 {self.path.name}", "ok")
            cfg.record_manifest(self.path, self.name, cfg.current_adapter,
                                sha_after="")
            return True
        except OSError as e:
            cfg.note(f"缓存删不掉（客户端在跑？）{e}", "warn")
            return False

    def revert(self, cfg) -> bool:
        from ._eng import _engine
        eng = _engine()
        if not self.path.exists():
            return False
        t = eng.read_text(self.path) or ""
        if eng.looks_injected(t):
            try:
                self.path.unlink()
                cfg.note(f"缓存 {self.path.name} 残留注入痕迹，已删除", "warn")
                return True
            except OSError:
                return False
        return False
