# Day 16 - Task 1: Serving HTML Templates and Jinja2 (Theory)

## 1. Why do we use HTML templates instead of returning raw HTML strings inside Python functions?
HTML templates separate the presentation layer (HTML/CSS) from the backend Python logic, making the project cleaner, easier to maintain, and less error-prone. They also allow you to dynamically inject data and reuse layouts without messy string concatenation.

## 2. What is the difference between `{{ variable }}` and `{% statement %}` in Jinja2 syntax?
`{{ variable }}` is used to evaluate and output a value or expression directly into the rendered HTML. `{% statement %}` is used for control flow and logic (such as `if/else` conditions, `for` loops, and template blocks) without printing anything directly.
