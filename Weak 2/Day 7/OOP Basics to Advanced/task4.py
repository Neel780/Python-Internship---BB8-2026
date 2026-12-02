# Task 4: Employee class with private salary and increase-only setter

class Employee:
    def __init__(self, salary):
        self.__salary = salary

    def get_salary(self):
        return self.__salary

    def set_salary(self, new_salary):
        if new_salary > self.__salary:
            self.__salary = new_salary
            print(f"Salary increased to {self.__salary}.")
        else:
            print("Invalid update: Salary can only be increased, not decreased.")

emp = Employee(50000)
print("Initial salary:", emp.get_salary())
emp.set_salary(60000)  # Valid increase
emp.set_salary(55000)  # Invalid decrease
print("Final salary:", emp.get_salary())
