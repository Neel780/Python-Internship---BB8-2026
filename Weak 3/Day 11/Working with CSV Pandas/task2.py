# Task 2: Filter products.csv where Price > 5000

import pandas as pd

df = pd.read_csv("products.csv")
expensive_products = df[df["Price"] > 5000]
print("Products with Price > 5000:")
print(expensive_products)
