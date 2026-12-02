# Task 4: read_file_safely catching FileNotFoundError

def read_file_safely(filename):
    try:
        with open(filename, "r") as file:
            return file.read()
    except FileNotFoundError:
        return "File not found"

print(read_file_safely("non_existent_file.txt"))
