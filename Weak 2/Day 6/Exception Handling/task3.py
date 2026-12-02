# Task 3: Custom exception InvalidAgeError

class InvalidAgeError(Exception):
    pass

def register_user(age):
    if age < 0 or age > 120:
        raise InvalidAgeError(f"Invalid age: {age}. Age must be between 0 and 120.")
    print(f"User registered successfully with age {age}.")

try:
    register_user(20)
    register_user(150)
except InvalidAgeError as e:
    print("Registration failed:", e)
