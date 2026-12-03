# I need os so I can eventually load private settings from the
# computer instead of writing them directly into the code.
import os

# I need datetime so I can convert dates submitted by HTML forms
# into dates that Python and SQLite understand.
from datetime import datetime

# These Flask tools let me create the application, display templates,
# read submitted forms, and move users between pages.
from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

# These tools manage the current user's login session.
# UserMixin also gives my User model the features Flask-Login expects.
from flask_login import (
    LoginManager,
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)

# This adds SQLAlchemy's database functionality to Flask.
from flask_sqlalchemy import SQLAlchemy

# These functions let me secure passwords without ever saving
# the actual readable password inside the database.
from werkzeug.security import (
    check_password_hash,
    generate_password_hash,
)

from secrets import compare_digest, token_urlsafe


# This creates the main Flask application.
app = Flask(__name__)


# Flask needs a secret key to protect login-session cookies.
# This fallback is fine while developing locally, but I should
# replace it with an environment variable before deployment.
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "production-desk-development-key",
)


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


# This connects Flask-Login to the application.
login_manager = LoginManager(app)

# If someone tries to visit a protected page without being logged in,
# Flask-Login should send them to the login page.
login_manager.login_view = "login"

# This labels Flask-Login's automatic messages as information.
login_manager.login_message_category = "info"


class User(UserMixin, db.Model):
    """
    This class describes what one Production Desk account looks like.

    Every User object becomes one row in the user table.
    UserMixin adds the account features Flask-Login needs.
    """

    # Every user needs a unique identification number so Flask-Login
    # and the database know exactly which account is active.
    id = db.Column(
        db.Integer,
        primary_key=True,
    )

    # This is the name displayed on the user's profile.
    # An account needs a name, so it cannot be null.
    name = db.Column(
        db.String(100),
        nullable=False,
    )

    # This email will be used to log in. It has to be unique so
    # multiple people cannot register with the same email.
    email = db.Column(
        db.String(150),
        unique=True,
        nullable=False,
        index=True,
    )

    # I am not saving the user's actual password here.
    # This only stores the protected version created by hashing it.
    password_hash = db.Column(
        db.String(255),
        nullable=False,
    )

    # This automatically records when the account was created.
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.now,
    )

    # One user can have multiple projects.
    # If an account is deleted later, its projects will also be deleted.
    projects = db.relationship(
        "Project",
        backref="owner",
        lazy=True,
        cascade="all, delete-orphan",
    )


class Project(db.Model):
    """
    This class describes what one Production Desk project looks like.

    Every Project object becomes one row in the project table.
    Every project now also belongs to one User account.
    """

    # Every project needs its own unique identification number or
    # everything would get very messy.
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

    # This stores the project's main purpose or objective.
    # The project needs an objective, so it cannot be null.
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

    # This stores the ID of the user who owns this project.
    # A project cannot exist without being connected to an account.
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False,
    )

        # One project can contain multiple research notes.
    # If the project is deleted later, its research notes should
    # also be removed instead of being left behind.
    research_notes = db.relationship(
        "ResearchNote",
        backref="project",
        lazy=True,
        cascade="all, delete-orphan",
    )

    # One project can contain multiple script sections.
    # Deleting a project should also remove its script sections.
    script_sections = db.relationship(
        "ScriptSection",
        backref="project",
        lazy=True,
        cascade="all, delete-orphan",
    )

    # One project can contain multiple production tasks.
    # Deleting a project should also remove its tasks.
    production_tasks = db.relationship(
        "ProductionTask",
        backref="project",
        lazy=True,
        cascade="all, delete-orphan",
    )

# Flask-Login saves the current user's ID inside the session.
# This function uses that ID to find the full User object again.
@login_manager.user_loader
def load_user(user_id):
    try:
        # Flask-Login gives me the ID as text, but the database
        # stores it as an integer, so I need to convert it.
        numeric_user_id = int(user_id)

    except (TypeError, ValueError):
        # If the ID cannot be converted, there is no valid user
        # for Flask-Login to load.
        return None

    # This returns the account matching the saved user ID.
    return db.session.get(User, numeric_user_id)


class ResearchNote(db.Model):
    """
    This class describes one research note saved inside a project.

    Each note can contain a title, written information, and an
    optional link to the original source.
    """

    # Every research note needs its own unique ID.
    id = db.Column(
        db.Integer,
        primary_key=True,
    )

    # This gives the note a short recognizable heading.
    title = db.Column(
        db.String(150),
        nullable=False,
    )

    # This stores the actual research information.
    content = db.Column(
        db.Text,
        nullable=False,
    )

    # A source link is useful but not every note will need one,
    # so this field is allowed to be empty.
    source_url = db.Column(
        db.String(500),
        nullable=True,
    )

    # This records when the note was originally saved.
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.now,
    )

    # This connects the note to the project it belongs to.
    project_id = db.Column(
        db.Integer,
        db.ForeignKey("project.id"),
        nullable=False,
    )


class ScriptSection(db.Model):
    """
    This class describes one section of a project's script.

    Every ScriptSection object becomes one row in the database.
    Each section belongs to one Project.
    """

    # Every script section needs a unique ID.
    id = db.Column(
        db.Integer,
        primary_key=True,
    )

    # This stores the section's heading.
    title = db.Column(
        db.String(150),
        nullable=False,
    )

    # This stores the actual written script.
    content = db.Column(
        db.Text,
        nullable=False,
    )

    # This tracks whether the section has been completed.
    # New sections begin as incomplete.
    completed = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
    )

    # This records when the section was created.
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.now,
    )

    # This connects the section to its project.
    project_id = db.Column(
        db.Integer,
        db.ForeignKey("project.id"),
        nullable=False,
    )

class ProductionTask(db.Model):
    """
    This class describes one production task inside a project.

    Production tasks help the user organize work that happens
    outside Production Desk, such as recording or editing video.
    """

    # Every production task needs a unique ID.
    id = db.Column(
        db.Integer,
        primary_key=True,
    )

    # This stores a short description of the work that needs
    # to be completed.
    title = db.Column(
        db.String(150),
        nullable=False,
    )

    # This decides which column the task appears inside.
    # The current categories are Recording, Editing, and
    # Review & Publish.
    category = db.Column(
        db.String(50),
        nullable=False,
        default="Recording",
    )

    # This helps the user decide which tasks need attention first.
    # New tasks begin with Normal priority.
    priority = db.Column(
        db.String(20),
        nullable=False,
        default="Normal",
    )

    # A task can have its own deadline, but the deadline is optional.
    due_date = db.Column(
        db.Date,
        nullable=True,
    )

    # This tracks whether the user has finished the task.
    # Every new task begins as incomplete.
    completed = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
    )

    # This records when the task was originally created.
    # I can use this to display older tasks before newer ones.
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.now,
    )

    # This connects the task to the project it belongs to.
    project_id = db.Column(
        db.Integer,
        db.ForeignKey("project.id"),
        nullable=False,
    )

# Make sure the database contains tables for all application models.
# New model tables will be created without deleting existing information.
with app.app_context():
    db.create_all()

# Several pages need to retrieve one of the current user's projects.
# Keeping that check here prevents me from repeating the same query
# every time I add another project feature.
def get_current_user_project(project_id):
    project_statement = db.select(Project).where(
        Project.id == project_id,
        Project.user_id == current_user.id,
    )

    project = db.session.execute(
        project_statement
    ).scalar_one_or_none()

    # A missing project and another user's project should both
    # appear unavailable to the person making the request.
    if project is None:
        abort(404)

    return project


# When someone visits the root URL, I want to display
# the public landing page.
@app.route("/")
def landing_page():
    return render_template("index.html")


# This route has two jobs:
# GET displays the registration page.
# POST processes the registration form.
@app.route("/register", methods=["GET", "POST"])
def register():
    # Someone who is already logged in does not need to
    # create another account right now.
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    # I am starting without an error. If validation fails,
    # I will store the explanation here.
    error = None

    if request.method == "POST":
        # I am collecting the registration information using
        # the name values from the HTML form.
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        password_confirmation = request.form.get(
            "password_confirmation",
            "",
        )

        # The account cannot be created if any field is empty.
        if (
            not name
            or not email
            or not password
            or not password_confirmation
        ):
            error = "Please complete every field."

        # This is a basic email check for the current version.
        elif "@" not in email or "." not in email:
            error = "Please enter a valid email address."

        # I want passwords to contain at least eight characters
        # instead of allowing extremely short passwords.
        elif len(password) < 8:
            error = (
                "Your password must contain at least 8 characters."
            )

        # The confirmation needs to match the original password.
        elif password != password_confirmation:
            error = "The passwords do not match."

        else:
            # I need to check if this email already belongs
            # to an existing account.
            existing_statement = db.select(User).where(
                User.email == email
            )

            existing_user = db.session.execute(
                existing_statement
            ).scalar_one_or_none()

            if existing_user is not None:
                error = (
                    "An account with that email already exists."
                )

        # I should only create the account if validation
        # did not produce an error.
        if error is None:
            # generate_password_hash changes the readable password
            # into a protected value before I save anything.
            new_user = User(
                name=name,
                email=email,
                password_hash=generate_password_hash(password),
            )

            # I am adding the account to the current session
            # and then saving it permanently.
            db.session.add(new_user)
            db.session.commit()

            # After registration, I want to log the person in
            # immediately instead of making them enter everything again.
            login_user(new_user)

            return redirect(url_for("dashboard"))

    # A GET request displays the registration form.
    # A failed POST request displays it again with an error.
    return render_template(
        "register.html",
        error=error,
    )


# This route also has two jobs:
# GET displays the login page.
# POST checks the submitted login information.
@app.route("/login", methods=["GET", "POST"])
def login():
    # If someone is already logged in, I can send them
    # directly to their dashboard.
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    error = None

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        # I need to search for the account connected to this email.
        user_statement = db.select(User).where(
            User.email == email
        )

        user = db.session.execute(
            user_statement
        ).scalar_one_or_none()

        # If the account does not exist or the password does not
        # match its saved hash, the login should fail.
        if (
            user is None
            or not check_password_hash(
                user.password_hash,
                password,
            )
        ):
            # I am keeping the message general so the page does not
            # reveal whether a specific email address is registered.
            error = "The email or password is incorrect."

        else:
            # This saves the user's ID in the login session.
            login_user(user)

            return redirect(url_for("dashboard"))

    return render_template(
        "login.html",
        error=error,
    )


# Logging out removes the current user's ID from the session.
# I am using POST so a normal link cannot log someone out by accident.
@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return redirect(url_for("landing_page"))


# A user must be logged in before they can view their profile.
@app.route("/profile")
@login_required
def profile():
    return render_template("profile.html")

# A user must be logged in before they can view the dashboard.
@app.route("/dashboard")
@login_required
def dashboard():
    # I am building a request for active projects that belong
    # specifically to the currently logged-in user.
    active_statement = (
        db.select(Project)
        .where(
            Project.user_id == current_user.id,
            Project.archived.is_(False),
        )
        .order_by(Project.created_at.desc())
    )

    # This is a separate request for this user's archived projects.
    archived_statement = (
        db.select(Project)
        .where(
            Project.user_id == current_user.id,
            Project.archived.is_(True),
        )
        .order_by(Project.created_at.desc())
    )

    # Now I am running the active-project request and collecting
    # all of the matching Project objects.
    active_projects = db.session.execute(
        active_statement
    ).scalars().all()

    # I am doing the same thing for archived projects.
    archived_projects = db.session.execute(
        archived_statement
    ).scalars().all()

        # Calculate production progress for each active project.
    progress_by_project = {}

    for project in active_projects:
        task_statement = db.select(ProductionTask).where(
            ProductionTask.project_id == project.id
        )
        tasks = db.session.execute(task_statement).scalars().all()

        completed_count = sum(1 for task in tasks if task.completed)

        progress_by_project[project.id] = (
            round(completed_count / len(tasks) * 100) if tasks else 0
        )

    # I am giving both project lists to dashboard.html so Jinja
    # can generate only this user's project cards.
    return render_template(
        "dashboard.html",
        active_projects=active_projects,
        archived_projects=archived_projects,
        progress_by_project=progress_by_project,
    )

# This page displays one individual project.
# The project ID in the URL tells me which project to retrieve.
@app.route("/projects/<int:project_id>")
@login_required
def project_detail(project_id):
    # First, I need to verify that this project belongs
    # to the currently logged-in user.
    project = get_current_user_project(project_id)

    # Retrieve all research notes connected to this project.
    research_statement = (
        db.select(ResearchNote)
        .where(ResearchNote.project_id == project.id)
        .order_by(ResearchNote.created_at.asc())
    )

    research_notes = db.session.execute(
        research_statement
    ).scalars().all()

    # Retrieve all script sections connected to this project.
    script_statement = (
        db.select(ScriptSection)
        .where(ScriptSection.project_id == project.id)
        .order_by(ScriptSection.created_at.asc())
    )

    script_sections = db.session.execute(
        script_statement
    ).scalars().all()

    # Retrieve all production tasks connected to this project.
    # Incomplete tasks appear before completed tasks.
    production_statement = (
        db.select(ProductionTask)
        .where(ProductionTask.project_id == project.id)
        .order_by(
            ProductionTask.completed.asc(),
            ProductionTask.created_at.asc(),
        )
    )

    production_tasks = db.session.execute(
        production_statement
    ).scalars().all()

        # I calculate progress from the saved tasks whenever the page loads.
    total_tasks = len(production_tasks)
    completed_tasks = sum(1 for task in production_tasks if task.completed)

    production_progress = (
        round(completed_tasks * 100 / total_tasks) if total_tasks else 0
    )

# I only show unfinished tasks that have a due date.
    today = datetime.now().date()
    upcoming_tasks = sorted(
        (task for task in production_tasks if not task.completed and task.due_date is not None),
        key=lambda task: (task.due_date, task.id),
    )[:3]


    if "script_form_token" not in session:
        session["script_form_token"] = token_urlsafe(32)

    # Give the project and all three workspace collections
    # to the project-detail template.
    return render_template(
        "project_detail.html",
        project=project,
        research_notes=research_notes,
        script_sections=script_sections,
        production_tasks=production_tasks,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        production_progress=production_progress,
        upcoming_tasks=upcoming_tasks,
        today=today,
    )


# This route allows users to add sections to their project scripts.

@app.route(
    "/projects/<int:project_id>/script",
    methods=["POST"]
)
@login_required
def add_script_section(project_id):

    # Verify that the project belongs to the current user.
    project = get_current_user_project(project_id)

    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()

    # Both fields are required.
    if not title or not content:

        flash(
            "Please enter a title and script content.",
            "error"
        )

    else:

        # Create a new section connected to this project.
        new_section = ScriptSection(
            title=title,
            content=content,
            project_id=project.id,
        )

        db.session.add(new_section)
        db.session.commit()

        flash("Script section saved.", "success")

    return redirect(
        url_for(
            "project_detail",
            project_id=project.id
        ) + "#script-workspace"
    )

def get_script_section_for_save(project_id, section_id):
    # I only accept forms that came from this user's session.
    expected_token = session.get("script_form_token", "")
    submitted_token = request.form.get("script_form_token", "")

    if not expected_token or not compare_digest(
        expected_token.encode(), submitted_token.encode()
    ):
        abort(400)

    # I check who owns the project, then make sure the section is inside it.
    project = get_current_user_project(project_id)
    statement = db.select(ScriptSection).where(
        ScriptSection.id == section_id,
        ScriptSection.project_id == project.id,
    )
    section = db.session.execute(statement).scalar_one_or_none()

    if section is None:
        abort(404)

    return project, section


@app.route("/projects/<int:project_id>/script/<int:section_id>/edit", methods=["POST"])
@login_required
def edit_script_section(project_id, section_id):
    project, section = get_script_section_for_save(project_id, section_id)
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "")

    # I check for empty text without stripping the writer's formatting.
    if not title or len(title) > 150 or not content.strip():
        flash("Enter a title of 150 characters or fewer and some script content.", "error")
    else:
        # I update the existing section instead of creating a second copy.
        section.title = title
        section.content = content
        db.session.commit()
        flash("Script section updated.", "success")

    return redirect(url_for("project_detail", project_id=project.id) + "#script-workspace")


@app.route("/projects/<int:project_id>/script/<int:section_id>/delete", methods=["POST"])
@login_required
def delete_script_section(project_id, section_id):
    project, section = get_script_section_for_save(project_id, section_id)

    db.session.delete(section)
    db.session.commit()
    flash("Script section deleted.", "success")

    return redirect(url_for("project_detail", project_id=project.id) + "#script-workspace")

# This route processes the form used to create production tasks.
# It only accepts POST because it saves new database information.
@app.route(
    "/projects/<int:project_id>/production",
    methods=["POST"],
)
@login_required
def add_production_task(project_id):
    # Confirm that the selected project belongs to the
    # currently logged-in user.
    project = get_current_user_project(project_id)

    # Collect the task information from the production form.
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "Recording")
    priority = request.form.get("priority", "Normal")
    due_date_text = request.form.get("due_date", "")

    # These are the only production categories the application
    # should currently accept.
    valid_categories = {
        "Recording",
        "Editing",
        "Review & Publish",
    }

    # These are the only priority values the application
    # should currently accept.
    valid_priorities = {
        "Low",
        "Normal",
        "High",
    }

    # Someone could alter the HTML form, so I still need to
    # check the submitted category and priority on the server.
    if category not in valid_categories:
        category = "Recording"

    if priority not in valid_priorities:
        priority = "Normal"

    # Every production task needs a title.
    if not title:
        flash(
            "Please enter a production task title.",
            "error",
        )

    else:
        # The task begins without a deadline unless the user
        # selected one in the form.
        due_date = None

        if due_date_text:
            try:
                # HTML sends the date as YYYY-MM-DD text.
                # I need to turn it into a Python date object.
                due_date = datetime.strptime(
                    due_date_text,
                    "%Y-%m-%d",
                ).date()

            except ValueError:
                flash(
                    "Please enter a valid task due date.",
                    "error",
                )

                return redirect(
                    url_for(
                        "project_detail",
                        project_id=project.id,
                    ) + "#production-workspace"
                )

        # Create the task and connect it to this project.
        new_task = ProductionTask(
            title=title,
            category=category,
            priority=priority,
            due_date=due_date,
            completed=False,
            project_id=project.id,
        )

        # Save the task permanently.
        db.session.add(new_task)
        db.session.commit()

        flash("Production task saved.", "success")

    # Return to the Production workspace after processing the form.
    return redirect(
        url_for(
            "project_detail",
            project_id=project.id,
        ) + "#production-workspace"
    )

# This route processes the form for adding research to a project.
# It only accepts POST because it changes information in the database.
@app.route("/projects/<int:project_id>/research", methods=["POST"])
@login_required
def add_research_note(project_id):
    # Find the project and confirm that it belongs to
    # the currently logged-in user.
    project = get_current_user_project(project_id)

    # These names match the name attributes used
    # inside the research form.
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()
    source_url = request.form.get("source_url", "").strip()

    # A research note needs a title and written information.
    if not title or not content:
        flash(
            "Please enter a title and information for the note.",
            "error",
        )

    else:
        # Create a new research note connected to this project.
        new_note = ResearchNote(
            title=title,
            content=content,
            source_url=source_url or None,
            project_id=project.id,
        )

        # Save the new note permanently.
        db.session.add(new_note)
        db.session.commit()

        flash("Research note saved.", "success")

    # Return to the research workspace after processing the form.
    return redirect(
        url_for(
            "project_detail",
            project_id=project.id,
        ) + "#research-workspace"
    )

# Editing existing research notes.

@app.route(
    "/projects/<int:project_id>/research/<int:note_id>/edit",
    methods=["GET", "POST"]
)
@login_required
def edit_research_note(project_id, note_id):

    # First, let's verify that the project belongs to the logged-in user.
    project = get_current_user_project(project_id)

    # Find the research note inside that specific project.
    note_statement = db.select(ResearchNote).where(
        ResearchNote.id == note_id,
        ResearchNote.project_id == project.id
    )

    note = db.session.execute(
        note_statement
    ).scalar_one_or_none()

    # Do not allow someone to edit a note that does not belong
    # to the selected project.
    if note is None:
        abort(404)

    error = None

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        source_url = request.form.get("source_url", "").strip()

        # The title and content are required.
        if not title or not content:

            error = "Please complete the title and research information."

        else:

            # Update the existing note instead of creating another one.
            note.title = title
            note.content = content
            note.source_url = source_url or None

            db.session.commit()

            flash("Research note updated.", "success")

            return redirect(
                url_for(
                    "project_detail",
                    project_id=project.id
                ) + "#research-workspace"
            )

    return render_template(
        "edit_research_note.html",
        project=project,
        note=note,
        error=error
    )


# This route allows users to delete an existing research note.

@app.route(
    "/projects/<int:project_id>/research/<int:note_id>/delete",
    methods=["POST"]
)
@login_required
def delete_research_note(project_id, note_id):

    # Verify that the project belongs to the logged-in user.
    project = get_current_user_project(project_id)

    # Find the research note inside the selected project.
    note_statement = db.select(ResearchNote).where(
        ResearchNote.id == note_id,
        ResearchNote.project_id == project.id
    )

    note = db.session.execute(
        note_statement
    ).scalar_one_or_none()

    # Prevent deletion if the note does not belong to this project.
    if note is None:
        abort(404)

    # Delete the note from the database.
    db.session.delete(note)
    db.session.commit()

    flash("Research note deleted.", "success")

    return redirect(
        url_for(
            "project_detail",
            project_id=project.id
        ) + "#research-workspace"
    )


# GET displays the New Project page.
# POST processes the New Project form.
@app.route("/projects/new", methods=["GET", "POST"])
@login_required
def create_project():
    error = None

    if request.method == "POST":
        # I am collecting each form value using its HTML name.
        # strip() removes unnecessary spaces around typed text.
        title = request.form.get("title", "").strip()
        objective = request.form.get("objective", "").strip()
        stage = request.form.get("stage", "Planning")
        due_date_text = request.form.get("due_date", "")

        # These are the only stages the application should accept.
        valid_stages = {
            "Planning",
            "Research",
            "Writing",
            "Production",
            "Editing",
        }

        # Someone could alter the HTML, so I still need to check
        # that the submitted stage is valid.
        if stage not in valid_stages:
            stage = "Planning"

        # The browser marks these as required, but the server
        # still needs to validate the information itself.
        if not title or not objective:
            error = (
                "Please enter a project title and objective."
            )

        else:
            # The project starts without a deadline unless the
            # user submitted a date.
            due_date = None

            if due_date_text:
                try:
                    # HTML sends the date as YYYY-MM-DD text.
                    # I need to turn it into a Python date.
                    due_date = datetime.strptime(
                        due_date_text,
                        "%Y-%m-%d",
                    ).date()

                except ValueError:
                    error = "Please enter a valid due date."

            # I should only create the project if no error occurred.
            if error is None:
                new_project = Project(
                    title=title,
                    objective=objective,
                    stage=stage,
                    due_date=due_date,
                    progress=0,

                    # This is what connects the project to
                    # the currently logged-in account.
                    user_id=current_user.id,
                )

                db.session.add(new_project)
                db.session.commit()

                return redirect(url_for("dashboard"))

    return render_template(
        "new_project.html",
        error=error,
    )

@app.route(
    "/projects/<int:project_id>/production/<int:task_id>/completion",
    methods=["POST"],
)
@login_required
def set_production_task_completion(project_id, task_id):
    expected_token = session.get("script_form_token", "")
    submitted_token = request.form.get("script_form_token", "")

    if not expected_token or not compare_digest(
        expected_token.encode(), submitted_token.encode()
    ):
        abort(400)

    # I check that the user owns the project and that the task belongs to it.
    project = get_current_user_project(project_id)
    statement = db.select(ProductionTask).where(
        ProductionTask.id == task_id,
        ProductionTask.project_id == project.id,
    )
    task = db.session.execute(statement).scalar_one_or_none()

    if task is None:
        abort(404)

    # I save the specific state the button requested.
    completed = request.form.get("completed")
    if completed not in {"yes", "no"}:
        abort(400)

    task.completed = completed == "yes"
    db.session.commit()

    return redirect(
        url_for("project_detail", project_id=project.id) + "#production-workspace"
    )

@app.route(
    "/projects/<int:project_id>/production/<int:task_id>/edit",
    methods=["POST"],
)
@login_required
def edit_production_task(project_id, task_id):
    expected_token = session.get("script_form_token", "")
    submitted_token = request.form.get("script_form_token", "")

    if not expected_token or not compare_digest(
        expected_token.encode(), submitted_token.encode()
    ):
        abort(400)

    # I check that the user owns the project and that the task belongs to it.
    project = get_current_user_project(project_id)
    statement = db.select(ProductionTask).where(
        ProductionTask.id == task_id,
        ProductionTask.project_id == project.id,
    )
    task = db.session.execute(statement).scalar_one_or_none()

    if task is None:
        abort(404)

    title = request.form.get("title", "").strip()
    category = request.form.get("category", "")
    priority = request.form.get("priority", "")
    due_date_text = request.form.get("due_date", "").strip()

    return_url = url_for(
        "project_detail", project_id=project.id
    ) + "#production-workspace"

    if not title or len(title) > 150:
        flash("Enter a task title of 150 characters or fewer.", "error")
        return redirect(return_url)

    if category not in {"Recording", "Editing", "Review & Publish"}:
        flash("Choose a valid task category.", "error")
        return redirect(return_url)

    if priority not in {"Low", "Normal", "High"}:
        flash("Choose a valid priority.", "error")
        return redirect(return_url)

    try:
        due_date = (
            datetime.strptime(due_date_text, "%Y-%m-%d").date()
            if due_date_text else None
        )
    except ValueError:
        flash("Enter a valid task due date.", "error")
        return redirect(return_url)

    # I update the existing task and leave its completion status alone.
    task.title = title
    task.category = category
    task.priority = priority
    task.due_date = due_date
    db.session.commit()

    flash("Production task updated.", "success")
    return redirect(return_url)

# I only want Flask's development server to start when I run
# this file directly, not when another file imports it.
if __name__ == "__main__":
    app.run(debug=True)

