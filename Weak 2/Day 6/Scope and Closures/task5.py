# Task 5: Demonstrate LEGB lookup order

mode = "Global"

def outer_function():
    mode = "Enclosing"

    def inner_function():
        mode = "Local"
        print("Inside inner_function (Local):", mode)

    inner_function()
    print("Inside outer_function (Enclosing):", mode)

outer_function()
print("At top level (Global):", mode)
