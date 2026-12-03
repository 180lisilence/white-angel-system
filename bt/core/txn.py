"""事务：一次 apply 先收集全部 plan → 全部备份 → 逐个写入 → 失败全回滚。

被引擎在 do_apply 内以 ``with Txn(cfg) as txn:`` 使用；任一步写入失败抛异常，
``__exit__`` 会把本轮已写入的文件按备份逐个还原。
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Callable, Dict, List, Optional


class Txn:
    """简单事务：记录已写入的文件与对应备份，失败时逆序还原。"""

    def __init__(self, cfg):
        self.cfg = cfg
        self.written: List[Path] = []
        self.backups: Dict[Path, Optional[Path]] = {}
        self.failed: Optional[Path] = None

    def backup_and_record(self, p: Path, backup_fn: Callable) -> None:
        """备份并记录备份路径（backup_fn 签名同引擎 backup()）。"""
        bak = backup_fn(p, self.cfg)
        self.backups[p] = bak

    def mark_written(self, p: Path) -> None:
        self.written.append(p)

    def rollback(self) -> int:
        """逆序回滚所有已写入的文件。返回回滚成功数。"""
        n = 0
        for p in reversed(self.written):
            bak = self.backups.get(p)
            if not bak:
                continue
            try:
                shutil.copy2(bak, p)
                n += 1
                self.cfg.note(f"事务回滚：{p.name}", "warn")
            except OSError as e:
                self.cfg.note(f"事务回滚失败 {p.name}：{e}", "err")
        return n

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            n = self.rollback()
            self.cfg.note(f"事务失败（{exc_type.__name__}），已回滚 {n} 个文件", "err")
        return False  # 不吞异常，继续向上抛
