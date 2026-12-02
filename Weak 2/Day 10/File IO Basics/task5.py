# Task 5: Count total number of words in a text file

filename = "my_story.txt"

with open(filename, "r") as file:
    text = file.read()
    words = text.split()
    print(f"Total words in {filename}: {len(words)}")
