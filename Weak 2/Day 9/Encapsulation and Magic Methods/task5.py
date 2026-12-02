# Task 5: Stack class with private list, push, pop, and __str__

class Stack:
    def __init__(self):
        self.__items = []

    def push(self, item):
        self.__items.append(item)

    def pop(self):
        if not self.__items:
            return None
        return self.__items.pop()

    def __str__(self):
        return f"Stack(bottom -> top): {self.__items}"

s = Stack()
s.push(10)
s.push(20)
s.push(30)
print(s)
print("Popped:", s.pop())
print(s)
