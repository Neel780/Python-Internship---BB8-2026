# Task 3: Inventory class with __len__ and __getitem__

class Inventory:
    def __init__(self, items):
        self._items = items

    def __len__(self):
        return len(self._items)

    def __getitem__(self, index):
        return self._items[index]

inv = Inventory(["Sword", "Shield", "Potion"])
print("Total items:", len(inv))
print("First item:", inv[0])
print("Last item:", inv[-1])
