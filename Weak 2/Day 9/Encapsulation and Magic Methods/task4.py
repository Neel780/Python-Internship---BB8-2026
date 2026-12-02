# Task 4: Point class with __eq__ and __str__

class Point:
    def __init__(self, x, y):
        self.x = x
        self.y = y

    def __eq__(self, other):
        if isinstance(other, Point):
            return self.x == other.x and self.y == other.y
        return False

    def __str__(self):
        return f"({self.x}, {self.y})"

p1 = Point(2, 5)
p2 = Point(2, 5)
p3 = Point(3, 5)
print("Point 1:", p1)
print("p1 == p2:", p1 == p2)
print("p1 == p3:", p1 == p3)
