"""RAM readings for the benchmark.

`psutil` is optional on purpose: if it is not installed, these
functions return None instead of crashing, and the benchmark still
runs — it just reports no RAM numbers. The benchmark must work
without it.
"""

from __future__ import annotations


def get_memory_mb() -> float | None:
    """Total RAM used on this machine right now, in MB, or None."""
    try:
        import psutil
    except ImportError:
        return None
    return psutil.virtual_memory().used / (1024 * 1024)


def get_process_memory_mb() -> float | None:
    """RAM used by this Python process, in MB, or None."""
    try:
        import psutil
    except ImportError:
        return None
    return psutil.Process().memory_info().rss / (1024 * 1024)
