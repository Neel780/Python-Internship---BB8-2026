# Task 2: Safe list index access returning None on IndexError

def get_element(items, index):
    try:
        return items[index]
    except IndexError:
        return None

fruits = ["apple", "banana", "cherry"]
print(get_element(fruits, 1))
print(get_element(fruits, 10))
