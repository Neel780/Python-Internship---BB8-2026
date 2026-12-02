# Task 1: Global variable to track function calls

call_count = 0

def track_calls():
    global call_count
    call_count += 1

track_calls()
track_calls()
track_calls()
track_calls()

print("Final count:", call_count)
