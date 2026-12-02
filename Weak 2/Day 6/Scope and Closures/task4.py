# Task 4: Modify enclosing variable using nonlocal

def update_task():
    status = "pending"

    def complete_task():
        nonlocal status
        status = "completed"

    complete_task()
    print("Final status:", status)

update_task()
