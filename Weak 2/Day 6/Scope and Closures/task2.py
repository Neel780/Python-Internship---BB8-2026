# Task 2: Closure function make_greeting(language)

def make_greeting(language):
    lang = language.lower()

    def greet(name):
        if lang == "hindi":
            print(f"Namaste, {name}")
        elif lang == "english":
            print(f"Hello, {name}")
        else:
            print(f"Hi, {name}")

    return greet

hindi_greet = make_greeting("hindi")
english_greet = make_greeting("english")

hindi_greet("Neel")
english_greet("Neel")
