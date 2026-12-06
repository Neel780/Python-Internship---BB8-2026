from flask import Flask, render_template

app = Flask(__name__)


@app.route("/profile")
def profile():
    user_name = "Neel"
    user_age = 20
    fav_languages = ["Python", "Java", "JavaScript"]
    return render_template(
        "profile.html",
        name=user_name,
        age=user_age,
        languages=fav_languages
    )


if __name__ == "__main__":
    app.run(debug=True)
