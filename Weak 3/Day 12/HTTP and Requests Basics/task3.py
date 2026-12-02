# Task 3: Website online checker with try-except

import requests

url = input("Enter a website URL (e.g., https://www.github.com): ").strip()

try:
    response = requests.get(url, timeout=5)
    if response.status_code == 200:
        print("Website is Online")
    else:
        print("Website is Offline")
except requests.exceptions.RequestException:
    print("Website is Offline (Connection failed or invalid URL).")
