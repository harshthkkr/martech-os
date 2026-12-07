"""Stage B: best-effort headless Claude analysis appended to the brief.

Runs `claude -p "/outreach-brief <client> <date>"`. If the CLI is missing,
unauthenticated (cron may not see your keychain), or times out, the deterministic
Stage A brief stands on its own: this never blocks the morning run.
"""

import shutil
import subprocess

from .config import REPO_ROOT


def run(slug: str, day: str, timeout: int = 420) -> bool:
    claude = shutil.which("claude")
    if not claude:
        print(f"brief_runner[{slug}]: claude CLI not found, Stage A brief only")
        return False
    try:
        proc = subprocess.run(
            [claude, "-p", f"/outreach-brief {slug} {day}",
             "--allowedTools", "Read,Edit,Write,Glob,Grep"],
            cwd=REPO_ROOT,
            capture_output=True, text=True, timeout=timeout,
        )
        if proc.returncode != 0:
            print(f"brief_runner[{slug}]: claude exited {proc.returncode}: {proc.stderr[:200]}")
            return False
        return True
    except subprocess.TimeoutExpired:
        print(f"brief_runner[{slug}]: timed out after {timeout}s, Stage A brief only")
        return False
    except OSError as e:
        print(f"brief_runner[{slug}]: {e}, Stage A brief only")
        return False
