# Task 5: Input validation loop (1 to 10) with custom raised exception

class OutOfRangeError(Exception):
    pass

while True:
    try:
        user_input = int(input("Enter a number between 1 and 10: "))
        if user_input < 1 or user_input > 10:
            raise OutOfRangeError("Number must be between 1 and 10.")
        print("Valid number entered:", user_input)
        break
    except ValueError:
        print("Invalid input: Please enter a valid integer.")
    except OutOfRangeError as e:
        print("Range error:", e)
