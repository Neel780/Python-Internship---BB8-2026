# Day 18 - Task 1: Decorators (Theory)

## 1. What problem do decorators solve, and why are they better than editing every function manually?
Decorators allow you to add reusable behavior (such as logging, input validation, or call counting) to existing functions without modifying their internal code. This avoids repetitive edits across multiple functions and keeps your codebase clean and easy to maintain.

## 2. What is the difference between `@decorator` and writing `func = decorator(func)`?
Functionally, both do the exact same thing: they pass `func` into `decorator` and reassign the returned wrapper function back to `func`. `@decorator` is simply cleaner, more readable syntactic sugar placed directly above the function definition.
