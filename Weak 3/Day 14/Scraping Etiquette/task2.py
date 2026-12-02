# Task 2: Request 3 URLs with a 2-second delay between requests

import time
import requests

urls = [
    "https://jsonplaceholder.typicode.com/posts/1",
    "https://jsonplaceholder.typicode.com/posts/2",
    "https://jsonplaceholder.typicode.com/posts/3",
]

for index, url in enumerate(urls):
    response = requests.get(url)
    print(f"URL: {url} | Status Code: {response.status_code}")
    
    if index < len(urls) - 1:
        time.sleep(2)
