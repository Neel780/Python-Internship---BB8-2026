# Day 15 - Task 1: Introduction to Flask and Routing (Theory)

## 1. What does a web server do?
A web server listens for incoming HTTP requests from clients (such as a web browser), processes those requests, and sends back an appropriate response like HTML pages, JSON data, or files. It acts as the bridge between the user's browser and your backend application.

## 2. What is the purpose of `@app.route("/")` in a Flask application?
`@app.route("/")` is a decorator that maps a specific URL path (the root/homepage `/`) to a Python function. Whenever a user visits that URL in their browser, Flask automatically executes the linked function and returns its result as the HTTP response.
