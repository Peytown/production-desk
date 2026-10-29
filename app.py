# Import Flask and the function used to display HTML templates.
from flask import Flask, render_template

# Create the Flask application.
app = Flask(__name__)


# Display the public landing page at the root URL.
@app.route("/")
def landing_page():
    return render_template("index.html")


# Display the main project dashboard.
@app.route("/dashboard")
def dashboard():
    """
    These projects are temporary sample data.

    Later, this list will be replaced with projects retrieved
    from the SQLite database for the logged-in user.
    """
    active_projects = [
        {
            "title": "Deep Dive into Basketball History",
            "stage": "Writing",
            "due_date": "Nov 12",
            "progress": 62,
        },
        {
            "title": "The 73-9 Warriors",
            "stage": "Research",
            "due_date": "Dec 1",
            "progress": 28,
        },
    ]

    # No archived projects exist yet, so it will show blank.
    archived_projects = []

    return render_template(
        "dashboard.html",
        active_projects=active_projects,
        archived_projects=archived_projects,
    )


# Start Flask's local development server when this file is run directly.
if __name__ == "__main__":
    app.run(debug=True)