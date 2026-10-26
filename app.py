# Import Flask and the function used to display HTML templates.
from flask import Flask, render_template

# Creating the Flask application.
app = Flask(__name__)


# Display the public landing page at the root URL.
@app.route("/")
def landing_page():
    return render_template("index.html")


# Start Flask's local development server when this file is run directly.
if __name__ == "__main__":
    app.run(debug=True)