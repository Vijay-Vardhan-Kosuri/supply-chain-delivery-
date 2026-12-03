"""Local & CI verification runner for LogiSense Intelligence."""

import os
import subprocess
import sys


def main():
    env = os.environ.copy()
    env.setdefault("DB_ENGINE", "sqlite")
    steps = [
        [sys.executable, "backend/manage.py", "check"],
        [sys.executable, "backend/manage.py", "makemigrations", "--check", "--dry-run"],
        [sys.executable, "-m", "pytest", "tests/", "-v"],
    ]
    for cmd in steps:
        print(f"Running: {' '.join(cmd)}")
        subprocess.run(cmd, env=env, check=True)


if __name__ == "__main__":
    main()
