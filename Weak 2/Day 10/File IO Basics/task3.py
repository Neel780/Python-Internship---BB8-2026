# Task 3: Append date line to my_story.txt without overwriting

with open("my_story.txt", "a") as file:
    file.write("2026-07-22\n")

with open("my_story.txt", "r") as file:
    print(file.read())
