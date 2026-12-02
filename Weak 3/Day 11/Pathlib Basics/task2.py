# Task 2: Print file size and suffix of notes.txt

from pathlib import Path

notes_file = Path("notes.txt")
if not notes_file.exists():
    notes_file.write_text("Sample notes content.")

print("File size (bytes):", notes_file.stat().st_size)
print("File suffix:", notes_file.suffix)
