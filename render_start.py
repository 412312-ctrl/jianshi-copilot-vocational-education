"""Render / cloud deployment entry point (ASCII path).

The real application lives in the Chinese-named subdirectory ``项目源码``.
Render's Blueprint ``rootDir`` field only accepts ``[A-Za-z0-9-_./ ]`` and
rejects non-ASCII directory names, so this launcher stays at the repository
root, locates the application directory that contains ``app.py``, puts it on
``sys.path``, switches the working directory there, and runs ``app.py``.

It is also safe to run locally from the repository root:

    python render_start.py
"""

from __future__ import annotations

import os
import runpy
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))


def find_app_dir() -> str:
    """Return the immediate subdirectory containing app.py."""
    preferred = None
    fallback = None
    for name in sorted(os.listdir(ROOT)):
        candidate = os.path.join(ROOT, name)
        if not os.path.isdir(candidate) or name.startswith("."):
            continue
        app_py = os.path.join(candidate, "app.py")
        if not os.path.isfile(app_py):
            continue
        fallback = fallback or candidate
        if os.path.isfile(os.path.join(candidate, "config.py")) and os.path.isdir(
            os.path.join(candidate, "public")
        ):
            preferred = candidate
            break
    target = preferred or fallback
    if not target:
        raise SystemExit(
            "render_start.py: cannot find an application subdirectory containing app.py"
        )
    return target


def main() -> None:
    app_dir = find_app_dir()
    print(f"[render_start] application directory: {app_dir}", flush=True)
    os.chdir(app_dir)
    if app_dir not in sys.path:
        sys.path.insert(0, app_dir)
    # Execute the real app as __main__ so its `if __name__ == "__main__"` starts.
    runpy.run_path(os.path.join(app_dir, "app.py"), run_name="__main__")


if __name__ == "__main__":
    main()
