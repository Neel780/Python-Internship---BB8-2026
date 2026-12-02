# Task 1: Fetch todos and print the first 5

import requests

url = "https://jsonplaceholder.typicode.com/todos"
response = requests.get(url)

if response.status_code == 200:
    todos = response.json()
    for todo in todos[:5]:
        print(f"ID: {todo['id']} | Title: {todo['title']} | Completed: {todo['completed']}")
