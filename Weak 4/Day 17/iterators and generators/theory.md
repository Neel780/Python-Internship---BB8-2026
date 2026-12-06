# Day 17 - Task 1: Iterators and Generators (Theory)

## 1. What is the difference between a normal function that uses `return` and a generator function that uses `yield`?
A normal function with `return` computes a result, sends it back, and completely exits, discarding its local state. A generator function with `yield` pauses execution when it produces a value, preserves its local state, and resumes right where it left off on the next request.

## 2. Why are generators more memory-efficient than lists when working with large data?
Lists store every element in memory simultaneously, which can consume a lot of RAM for large datasets. Generators use lazy evaluation—they compute and yield only one value at a time on demand, keeping memory usage minimal regardless of data size.
