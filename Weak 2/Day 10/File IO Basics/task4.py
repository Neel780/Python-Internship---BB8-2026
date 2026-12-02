# Task 4: Copy contents of input.txt into copy.txt

with open("input.txt", "w") as f:
    f.write("This is sample text inside input.txt.\nSecond line of text.")

with open("input.txt", "r") as source, open("copy.txt", "w") as destination:
    destination.write(source.read())

print("File copied successfully.")
