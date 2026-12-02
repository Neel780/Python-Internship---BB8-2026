# Task 3: Circle class with computed area and circumference properties

import math

class Circle:
    def __init__(self, radius):
        self.radius = radius

    @property
    def area(self):
        return math.pi * (self.radius ** 2)

    @property
    def circumference(self):
        return 2 * math.pi * self.radius

circle = Circle(5)
print(f"Area: {circle.area:.2f}")
print(f"Circumference: {circle.circumference:.2f}")
