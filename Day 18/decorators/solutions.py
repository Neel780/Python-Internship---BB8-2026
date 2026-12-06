# Day 18 - Task 1: Decorators
import io
from contextlib import redirect_stdout

# Task 2: shout Decorator
print("--- Task 2: shout Decorator ---")
def shout(func):
    def wrapper(*args, **kwargs):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            func(*args, **kwargs)
        output = buffer.getvalue()
        print(output.upper(), end="")
    return wrapper


@shout
def greet():
    print("hello world")


greet()


# Task 3: count_calls Decorator
print("\n--- Task 3: count_calls Decorator ---")
def count_calls(func):
    calls = 0

    def wrapper(*args, **kwargs):
        nonlocal calls
        calls += 1
        print(calls)
        return func(*args, **kwargs)

    return wrapper


@count_calls
def display_menu():
    print("--- Menu ---")


display_menu()
display_menu()
display_menu()


# Task 4: only_positive Decorator
print("\n--- Task 4: only_positive Decorator ---")
def only_positive(func):
    def wrapper(a, b):
        if a < 0 or b < 0:
            print("Negative input not allowed")
            return None
        return func(a, b)
    return wrapper


@only_positive
def add(a, b):
    return a + b


print("add(5, 10):", add(5, 10))
print("add(-3, 7):", add(-3, 7))


# Task 5: greet_with(name) Decorator Factory
print("\n--- Task 5: greet_with Decorator Factory ---")
def greet_with(name):
    def decorator(func):
        def wrapper(*args, **kwargs):
            print(f"Hello, {name}! Before execution")
            result = func(*args, **kwargs)
            print(f"Goodbye, {name}! After execution")
            return result
        return wrapper
    return decorator


@greet_with("Student")
def show_report():
    print("Generating report...")


show_report()
