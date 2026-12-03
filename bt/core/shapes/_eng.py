"""Shape 共享引擎引用：延迟加载引擎模块，避免循环 import。"""
from __future__ import annotations

import importlib.util
from pathlib import Path


def _engine():
    root = Path(__file__).resolve().parent.parent.parent.parent
    spec = importlib.util.spec_from_file_location("bt_engine", root / "白天使.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
