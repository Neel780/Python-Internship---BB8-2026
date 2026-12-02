# Task 6: Closure-based validator make_validator(min_value)

def make_validator(min_value):
    def is_valid(number):
        return number >= min_value

    return is_valid

adult_validator = make_validator(18)
passing_score_validator = make_validator(40)

print("Adult check (15):", adult_validator(15))
print("Adult check (20):", adult_validator(20))

print("Score check (35):", passing_score_validator(35))
print("Score check (40):", passing_score_validator(40))
print("Score check (85):", passing_score_validator(85))
