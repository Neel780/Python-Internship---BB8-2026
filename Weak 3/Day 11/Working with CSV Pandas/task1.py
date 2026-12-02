# Task 1: Read products.csv and display first 2 rows and shape

import pandas as pd

df = pd.read_csv("products.csv")
print("First 2 rows:")
print(df.head(2))
print("\nDimensions (shape):", df.shape)
