# Task 2: Employee, Developer, and Designer overriding calculate_salary()

class Employee:
    def calculate_salary(self):
        return 30000

class Developer(Employee):
    def calculate_salary(self):
        base = super().calculate_salary()
        return base + 15000

class Designer(Employee):
    def calculate_salary(self):
        base = super().calculate_salary()
        return base + 10000

dev = Developer()
des = Designer()
print("Developer Salary:", dev.calculate_salary())
print("Designer Salary:", des.calculate_salary())
