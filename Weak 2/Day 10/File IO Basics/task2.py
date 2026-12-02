# Task 2: Read my_story.txt line by line and print character count

with open("my_story.txt", "r") as file:
    for line in file:
        clean_line = line.strip()
        print(f"{clean_line} (Length: {len(clean_line)})")
