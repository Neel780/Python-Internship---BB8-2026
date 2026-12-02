# Task 4: Duck typing with Bird, Airplane, and Drone

class Bird:
    def fly(self):
        print("Bird flaps its wings and flies.")

class Airplane:
    def fly(self):
        print("Airplane accelerates down the runway and takes off.")

class Drone:
    def fly(self):
        print("Drone spins its four rotors and hovers upward.")

def make_it_fly(flying_object):
    flying_object.fly()

for obj in [Bird(), Airplane(), Drone()]:
    make_it_fly(obj)
