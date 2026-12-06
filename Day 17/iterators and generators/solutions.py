# Day 17 - Task 1: Iterators and Generators

# Task 2: Custom Iterator Class (EvenNumbers)
print("--- Task 2: EvenNumbers Iterator ---")
class EvenNumbers:
    def __init__(self, n):
        self.n = n
        self.count = 0
        self.current = 2

    def __iter__(self):
        return self

    def __next__(self):
        if self.count < self.n:
            value = self.current
            self.current += 2
            self.count += 1
            return value
        else:
            raise StopIteration


for num in EvenNumbers(4):
    print(num)


# Task 3: Generator Function (filter_positive)
print("\n--- Task 3: filter_positive Generator ---")
def filter_positive(numbers):
    for num in numbers:
        if num > 0:
            yield num


test_list = [3, -1, 7, -9, 0, 5, -2]
for val in filter_positive(test_list):
    print(val)


# Task 4: Generator Expression for First 5 Cubes
print("\n--- Task 4: Cubes Generator Expression ---")
cubes_gen = (x ** 3 for x in range(1, 6))
cubes_list = list(cubes_gen)
print(cubes_list)


# Task 5: Infinite Generator (natural_numbers)
print("\n--- Task 5: Infinite natural_numbers Generator ---")
def natural_numbers():
    n = 1
    while True:
        yield n
        n += 1


gen = natural_numbers()
for _ in range(8):
    print(next(gen))
