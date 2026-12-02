# Task 3: Print absolute path from a relative path

from pathlib import Path

relative_path = Path("data/raw_data.txt")
print("Absolute path:", relative_path.resolve())
