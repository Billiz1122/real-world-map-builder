"""Compatibility entry point for the optional backends."""

import runpy
from pathlib import Path

if __name__ == "__main__":
    runpy.run_path(
        str(Path(__file__).parent / "real-world-map-builder/scripts/runtime_setup.py"),
        run_name="__main__",
    )
