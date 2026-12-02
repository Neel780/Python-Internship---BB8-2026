# Task 3: Average Maths marks and Maths topper using idxmax()

import pandas as pd

df = pd.read_csv("marks.csv")

avg_maths = df["Maths"].mean()
print("Average Maths Marks:", avg_maths)

topper_index = df["Maths"].idxmax()
topper = df.loc[topper_index]
print(f"Maths Topper: {topper['Student']} with {topper['Maths']} marks")
