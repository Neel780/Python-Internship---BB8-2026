# Task 2: Fetch user ID 5 and print Name and Company Name

import requests

url = "https://jsonplaceholder.typicode.com/users/5"
response = requests.get(url)

if response.status_code == 200:
    user = response.json()
    print("User's Name:", user["name"])
    print("Company Name:", user["company"]["name"])
