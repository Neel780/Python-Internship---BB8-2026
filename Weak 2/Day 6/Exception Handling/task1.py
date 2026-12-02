# Task 1: safe_division handling ZeroDivisionError and TypeError separately

def safe_division(a, b):
    try:
        return a / b
    except ZeroDivisionError:
        print("Error: Cannot divide by zero.")
    except TypeError:
        print("Error: Both inputs must be numbers.")

print(safe_division(10, 2))
safe_division(10, 0)
safe_division(10, "5")
