# Task 1: Check if backup folder exists; create it if not

from pathlib import Path

backup_dir = Path("backup")
if not backup_dir.exists():
    backup_dir.mkdir()
    print("'backup' folder created.")
else:
    print("'backup' folder already exists.")
