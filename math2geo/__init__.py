"""math2geo：把一道数学题变成能拖动、能复制的 GeoGebra 图形。

模型负责读懂题目，本地负责把点、线、圆算准，再导出 HTML、命令和报告。
"""

import os


def _read_version() -> str:
    """优先读取项目根目录 VERSION 的第一行，读不到时回退到内置版本。"""
    try:
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "VERSION")
        with open(path, encoding="utf-8-sig") as fh:
            first = fh.readline().strip()
        if first:
            return first
    except OSError:
        pass
    return "270101_beta"


__version__ = _read_version()

__all__ = ["__version__"]
