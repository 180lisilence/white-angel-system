"""Shape 基类：每种写入形态一个子类，实现 detect/plan/apply/revert。"""
from __future__ import annotations

from pathlib import Path
from typing import Optional


class Shape:
    """写入形态基类。子类必须实现 plan/apply/revert。"""
    name = "base"

    def __init__(self, path: Path, params: dict = None):
        self.path = path
        self.params = params or {}

    def detect(self) -> bool:
        """目标文件是否存在。"""
        return self.path.is_file()

    def plan(self, body: str) -> dict:
        """计算将要做什么，返回操作描述。"""
        raise NotImplementedError

    def apply(self, body: str, cfg) -> bool:
        """执行写入。"""
        raise NotImplementedError

    def revert(self, cfg) -> bool:
        """还原。"""
        raise NotImplementedError

    def diff(self, old: str, new: str) -> str:
        """返回 unified diff。"""
        import difflib
        lines = list(difflib.unified_diff(
            old.splitlines(keepends=True),
            new.splitlines(keepends=True),
            fromfile=str(self.path), tofile=str(self.path) + ".new",
            n=3,
        ))
        if len(lines) > 80:
            return "".join(lines[:40]) + f"\n...（共 {len(lines)} 行变化）\n"
        return "".join(lines)
