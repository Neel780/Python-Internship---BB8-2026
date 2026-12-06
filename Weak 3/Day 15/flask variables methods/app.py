from flask import Flask

app = Flask(__name__)


# Task 1: Dynamic integer route for squaring a number
@app.route("/square/<int:number>")
def square(number):
    return f"The square of {number} is {number ** 2}"


# Task 2: Return server status as JSON
@app.route("/api/status")
def api_status():
    return {
        "status": "active",
        "uptime": "24h",
        "version": 1.0
    }


# Task 3: Accept two integers and return their sum
@app.route("/add/<int:num1>/<int:num2>")
def add_numbers(num1, num2):
    return f"{num1} + {num2} = {num1 + num2}"


if __name__ == "__main__":
    app.run(debug=True)
