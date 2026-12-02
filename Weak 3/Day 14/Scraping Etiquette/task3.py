# Task 3: Send custom User-Agent to httpbin.org/headers

import requests

url = "https://httpbin.org/headers"
headers = {
    "User-Agent": "MyStudyBot/1.0"
}

response = requests.get(url, headers=headers)

if response.status_code == 200:
    data = response.json()
    received_agent = data["headers"]["User-Agent"]
    print("Server received User-Agent:", received_agent)
else:
    print("Request failed with status:", response.status_code)
