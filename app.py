# I need datetime so I can convert the date submitted by the 
# HTML form into a date that Python and SQLite understand.
from datetime import datetime

# These Flask tools let me create the application, display templates,
# read submitted forms, and move users between pages.
from flask import (Flask,redirect,render_template,request,url_for,)

# This adds SQLAlchemy's database functionality to Flask.
from flask_sqlalchemy import SQLAlchemy


# This creates the main Flask application.
app = Flask(__name__)


# I want to use a local SQLite database named production_desk.db.
# Flask will place it inside the project's instance folder.
app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///production_desk.db"
)

# I do not need SQLAlchemy's older modification-tracking system,
# so I am turning it off.
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False


# This connects SQLAlchemy to my Flask application so I can create,
# save, and retrieve information from the database.
db = SQLAlchemy(app)


class Project(db.Model):
    """
    This class describes what one Production Desk project looks like.

    Every Project object I create will become one row in the
    project table inside the SQLite database.
    """

    # Every project needs its own unique identification number or it'll
    # get very messy.
    id = db.Column(
        db.Integer,
        primary_key=True,
    )

    # This stores the project's title. A project cannot exist
    # without a title, so nullable is set to False.
    title = db.Column(
        db.String(150),
        nullable=False,
    )

    # This stores the project's main purpose or objective. Once again,
    # the project needs a objective, or it's null.
    objective = db.Column(
        db.Text,
        nullable=False,
    )

    # This stores the current step in the production process.
    # New projects begin in Planning unless another stage is selected.
    stage = db.Column(
        db.String(50),
        nullable=False,
        default="Planning",
    )

    # This stores the project's target completion date.
    # It is optional, so it is allowed to be empty.
    due_date = db.Column(
        db.Date,
        nullable=True,
    )

    # This stores the completion percentage.
    # Every new project starts at zero percent.
    progress = db.Column(
        db.Integer,
        nullable=False,
        default=0,
    )

    # This keeps track of whether the project is active or archived.
    # Projects begin as active, so archived starts as False.
    archived = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
    )

    # This automatically records when the project was created.
    # I use this later to display the newest projects first.
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.now,
    )


# I need to make sure the database contains tables for all of
# the models I defined above. Existing tables will not be deleted.
with app.app_context():
    db.create_all()


# When someone visits the root URL, I want to display
# the public landing page.
@app.route("/")
def landing_page():
    return render_template("index.html")


# When someone visits the dashboard, I need to retrieve their
# active and archived projects from the database. Will come back to
# when getting profiles set up.
@app.route("/dashboard")
def dashboard():
    # First, I'm building a request for projects that have not
    # been archived. The newest projects should appear first.
    active_statement = (
        db.select(Project)
        .where(Project.archived.is_(False))
        .order_by(Project.created_at.desc())
    )

    # This is a separate request for archived projects.
    archived_statement = (
        db.select(Project)
        .where(Project.archived.is_(True))
        .order_by(Project.created_at.desc())
    )

    # Now I am actually running the active-project request and
    # collecting all of the matching Project objects.
    active_projects = db.session.execute(
        active_statement
    ).scalars().all()

    # I'm doing the same thing for the archived projects.
    archived_projects = db.session.execute(
        archived_statement
    ).scalars().all()

    # I am giving both project lists to dashboard.html so Jinja
    # can use them to generate the project cards.
    return render_template(
        "dashboard.html",
        active_projects=active_projects,
        archived_projects=archived_projects,
    )


# This route has two jobs:
# GET displays the New Project page, while POST processes its form.
@app.route("/projects/new", methods=["GET", "POST"])
def create_project():
    # I am starting without an error. If something goes wrong
    # during validation, I will store an error message here.
    error = None

    # I only need to process form information after the user
    # submits the form with a POST request.
    if request.method == "POST":
        # I am collecting each form value by using its HTML name.
        # (strip() removes unnecessary spaces around typed text)
        title = request.form.get("title", "").strip()
        objective = request.form.get("objective", "").strip()
        stage = request.form.get("stage", "Planning")
        due_date_text = request.form.get("due_date", "")

        # These are the only production stages the application should accept.
        valid_stages = {"Planning","Research","Writing","Production","Editing",}

        # Someone could alter the form through their browser, so
        # I am checking that the submitted stage is actually valid.
        if stage not in valid_stages:
            stage = "Planning"

        # The browser already marks these fields as required, but
        # I still need to validate them on the server.
        if not title or not objective:
            error = (
                "Please enter a project title and objective."
            )
        else:
            # The project does not have a date yet. If the user
            # submitted one, I will convert it below.
            due_date = None

            if due_date_text:
                try:
                    # HTML sends the date as text in YYYY-MM-DD format.
                    # I need to convert it into a Python date object.
                    due_date = datetime.strptime(
                        due_date_text,
                        "%Y-%m-%d",
                    ).date()
                except ValueError:
                    # If Python cannot interpret the submitted date for whatever reason,
                    # I will display this message instead of saving.
                    error = "Please enter a valid due date."

            # I should only create and save the project if none
            # of the validation steps produced an error.
            if error is None:
                # This creates a new Project object using the
                # information submitted through the form.
                # If everything goes right, this is the result:
                new_project = Project(
                    title=title,
                    objective=objective,
                    stage=stage,
                    due_date=due_date,
                    progress=0,
                )

                # Adding puts the new project into the current
                # database session. Committing saves it permanently.
                db.session.add(new_project)
                db.session.commit()

                # After saving, the user will return to the dashboard,
                # where the new project will now appear.
                return redirect(url_for("dashboard"))

    # If this is a normal GET request, I display the form.
    # If validation failed, I send the error back with the page.
    return render_template(
        "new_project.html",
        error=error,
    )


# I only want Flask's development server to start when I run
# this file directly, not when it is imported by another file.
if __name__ == "__main__":
    app.run(debug=True)