# Task 3: Two completely independent counters using closure

def make_counter(start):
    count = start

    def increment():
        nonlocal count
        count += 1
        return count

    return increment

counter_a = make_counter(0)
counter_b = make_counter(100)

# Call counter_a 3 times
print("Counter A:", counter_a())
print("Counter A:", counter_a())
print("Counter A:", counter_a())

# Call counter_b 1 time
print("Counter B:", counter_b())

# Call counter_a again to show counter_b did not affect it
print("Counter A:", counter_a())
