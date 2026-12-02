# Task 3: get_post_details(post_id) function tested with post_id = 12

import requests

def get_post_details(post_id):
    url = f"https://jsonplaceholder.typicode.com/posts/{post_id}"
    response = requests.get(url)
    if response.status_code == 200:
        return response.json()
    return None

post_12 = get_post_details(12)
print(post_12)
