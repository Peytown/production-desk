import os

from datetime import datetime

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

from flask_login import (
    LoginManager,
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)

from flask_sqlalchemy import SQLAlchemy

from werkzeug.security import (
    check_password_hash,
    generate_password_hash,
)

from secrets import compare_digest, token_urlsafe

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "production-desk-development-key",
)

app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///production_desk.db"
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

login_manager = LoginManager(app)

login_manager.login_view = "login"

login_manager.login_message_category = "info"


class User(UserMixin, db.Model):
    """
    This class describes what one Production Desk account looks like.

    Every User object becomes one row in the user table.
    UserMixin adds the account features Flask-Login needs.
    """
    id = db.Column(
        db.Integer,
        primary_key=True,
    )
    name = db.Column(
        db.String(100),
        nullable=False,
    )

    email = db.Column(
        db.String(150),
        unique=True,
        nullable=False,
        index=True,
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False,
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.now,
    )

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

    id = db.Column(
        db.Integer,
        primary_key=True,
    )

    title = db.Column(
        db.String(150),
        nullable=False,
    )

    objective = db.Column(
        db.Text,
        nullable=False,
    )

    stage = db.Column(
        db.String(50),
        nullable=False,
        default="Planning",
    )

    due_date = db.Column(
        db.Date,
        nullable=True,
    )

    progress = db.Column(
        db.Integer,
        nullable=False,
        default=0,
    )

    archived = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.now,
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False,
    )

    research_notes = db.relationship(
        "ResearchNote",
        backref="project",
        lazy=True,
        cascade="all, delete-orphan",
    )

    script_sections = db.relationship(
        "ScriptSection",
        backref="project",
        lazy=True,
        cascade="all, delete-orphan",
    )

    production_tasks = db.relationship(
        "ProductionTask",
        backref="project",
        lazy=True,
        cascade="all, delete-orphan",
    )

@login_manager.user_loader
def load_user(user_id):
    try:
        numeric_user_id = int(user_id)

    except (TypeError, ValueError):
        return None
    return db.session.get(User, numeric_user_id)


class ResearchNote(db.Model):
    """
    This class describes one research note saved inside a project.

    Each note can contain a title, written information, and an
    optional link to the original source.
    """

    id = db.Column(
        db.Integer,
        primary_key=True,
    )

    title = db.Column(
        db.String(150),
        nullable=False,
    )

    content = db.Column(
        db.Text,
        nullable=False,
    )

    source_url = db.Column(
        db.String(500),
        nullable=True,
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.now,
    )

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

    id = db.Column(
        db.Integer,
        primary_key=True,
    )

    title = db.Column(
        db.String(150),
        nullable=False,
    )

    content = db.Column(
        db.Text,
        nullable=False,
    )

    completed = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.now,
    )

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

    id = db.Column(
        db.Integer,
        primary_key=True,
    )

    title = db.Column(
        db.String(150),
        nullable=False,
    )

    category = db.Column(
        db.String(50),
        nullable=False,
        default="Recording",
    )

    priority = db.Column(
        db.String(20),
        nullable=False,
        default="Normal",
    )

    due_date = db.Column(
        db.Date,
        nullable=True,
    )

    completed = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.now,
    )

    project_id = db.Column(
        db.Integer,
        db.ForeignKey("project.id"),
        nullable=False,
    )

with app.app_context():
    db.create_all()

def get_current_user_project(project_id):
    project_statement = db.select(Project).where(
        Project.id == project_id,
        Project.user_id == current_user.id,
    )

    project = db.session.execute(
        project_statement
    ).scalar_one_or_none()
    if project is None:
        abort(404)
    return project

@app.route("/")
def landing_page():
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    error = None

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        password_confirmation = request.form.get(
            "password_confirmation",
            "",
        )

        if (
            not name
            or not email
            or not password
            or not password_confirmation
        ):
            error = "Please complete every field."
            error = "Please enter a valid email address."
        elif len(password) < 8:
            error = (
                "Your password must contain at least 8 characters."
            )

        elif password != password_confirmation:
            error = "The passwords do not match."

        else:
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

        if error is None:
            new_user = User(
                name=name,
                email=email,
                password_hash=generate_password_hash(password),
            )

            db.session.add(new_user)
            db.session.commit()
            login_user(new_user)

            return redirect(url_for("dashboard"))

    return render_template(
        "register.html",
        error=error,
    )

@app.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    error = None

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user_statement = db.select(User).where(
            User.email == email
        )

        user = db.session.execute(
            user_statement
        ).scalar_one_or_none()

        if (
            user is None
            or not check_password_hash(
                user.password_hash,
                password,
            )
        ):
            error = "The email or password is incorrect."

        else:
            login_user(user)

            return redirect(url_for("dashboard"))

    return render_template(
        "login.html",
        error=error,
    )

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return redirect(url_for("landing_page"))

@app.route("/profile")
@login_required
def profile():
    return render_template("profile.html")

@app.route("/dashboard")
@login_required
def dashboard():
    active_statement = (
        db.select(Project)
        .where(
            Project.user_id == current_user.id,
            Project.archived.is_(False),
        )
        .order_by(Project.created_at.desc())
    )

    archived_statement = (
        db.select(Project)
        .where(
            Project.user_id == current_user.id,
            Project.archived.is_(True),
        )
        .order_by(Project.created_at.desc())
    )

    active_projects = db.session.execute(
        active_statement
    ).scalars().all()

    archived_projects = db.session.execute(
        archived_statement
    ).scalars().all()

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

    return render_template(
        "dashboard.html",
        active_projects=active_projects,
        archived_projects=archived_projects,
        progress_by_project=progress_by_project,
    )

@app.route("/projects/<int:project_id>")
@login_required
def project_detail(project_id):
    project = get_current_user_project(project_id)

    research_statement = (
        db.select(ResearchNote)
        .where(ResearchNote.project_id == project.id)
        .order_by(ResearchNote.created_at.asc())
    )

    research_notes = db.session.execute(
        research_statement
    ).scalars().all()

    script_statement = (
        db.select(ScriptSection)
        .where(ScriptSection.project_id == project.id)
        .order_by(ScriptSection.created_at.asc())
    )

    script_sections = db.session.execute(
        script_statement
    ).scalars().all()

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

    total_tasks = len(production_tasks)
    completed_tasks = sum(1 for task in production_tasks if task.completed)

    production_progress = (
        round(completed_tasks * 100 / total_tasks) if total_tasks else 0
    )

    today = datetime.now().date()
    upcoming_tasks = sorted(
        (task for task in production_tasks if not task.completed and task.due_date is not None),
        key=lambda task: (task.due_date, task.id),
    )[:3]


    if "script_form_token" not in session:
        session["script_form_token"] = token_urlsafe(32)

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

@app.route(
    "/projects/<int:project_id>/script",
    methods=["POST"]
)
@login_required
def add_script_section(project_id):

    project = get_current_user_project(project_id)

    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()

    if not title or not content:

        flash(
            "Please enter a title and script content.",
            "error"
        )

    else:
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
    expected_token = session.get("script_form_token", "")
    submitted_token = request.form.get("script_form_token", "")

    if not expected_token or not compare_digest(
        expected_token.encode(), submitted_token.encode()
    ):
        abort(400)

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

    if not title or len(title) > 150 or not content.strip():
        flash("Enter a title of 150 characters or fewer and some script content.", "error")
    else:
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

@app.route(
    "/projects/<int:project_id>/production",
    methods=["POST"],
)
@login_required
def add_production_task(project_id):
    project = get_current_user_project(project_id)
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "Recording")
    priority = request.form.get("priority", "Normal")
    due_date_text = request.form.get("due_date", "")

    valid_categories = {
        "Recording",
        "Editing",
        "Review & Publish",
    }

    valid_priorities = {
        "Low",
        "Normal",
        "High",
    }

    if category not in valid_categories:
        category = "Recording"

    if priority not in valid_priorities:
        priority = "Normal"

    if not title:
        flash(
            "Please enter a production task title.",
            "error",
        )

    else:
        due_date = None

        if due_date_text:
            try:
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

        new_task = ProductionTask(
            title=title,
            category=category,
            priority=priority,
            due_date=due_date,
            completed=False,
            project_id=project.id,
        )

        db.session.add(new_task)
        db.session.commit()

        flash("Production task saved.", "success")

    return redirect(
        url_for(
            "project_detail",
            project_id=project.id,
        ) + "#production-workspace"
    )

@app.route("/projects/<int:project_id>/research", methods=["POST"])
@login_required
def add_research_note(project_id):
    project = get_current_user_project(project_id)
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()
    source_url = request.form.get("source_url", "").strip()

    if not title or not content:
        flash(
            "Please enter a title and information for the note.",
            "error",
        )

    else:
        new_note = ResearchNote(
            title=title,
            content=content,
            source_url=source_url or None,
            project_id=project.id,
        )

        db.session.add(new_note)
        db.session.commit()

        flash("Research note saved.", "success")

    return redirect(
        url_for(
            "project_detail",
            project_id=project.id,
        ) + "#research-workspace"
    )

@app.route(
    "/projects/<int:project_id>/research/<int:note_id>/edit",
    methods=["GET", "POST"]
)
@login_required
def edit_research_note(project_id, note_id):

    project = get_current_user_project(project_id)
    note_statement = db.select(ResearchNote).where(
        ResearchNote.id == note_id,
        ResearchNote.project_id == project.id
    )

    note = db.session.execute(
        note_statement
    ).scalar_one_or_none()

    if note is None:
        abort(404)

    error = None

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        source_url = request.form.get("source_url", "").strip()

        if not title or not content:

            error = "Please complete the title and research information."

        else:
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

@app.route(
    "/projects/<int:project_id>/research/<int:note_id>/delete",
    methods=["POST"]
)
@login_required
def delete_research_note(project_id, note_id):

    project = get_current_user_project(project_id)
    note_statement = db.select(ResearchNote).where(
        ResearchNote.id == note_id,
        ResearchNote.project_id == project.id
    )

    note = db.session.execute(
        note_statement
    ).scalar_one_or_none()

    if note is None:
        abort(404)

    db.session.delete(note)
    db.session.commit()

    flash("Research note deleted.", "success")

    return redirect(
        url_for(
            "project_detail",
            project_id=project.id
        ) + "#research-workspace"
    )

@app.route("/projects/new", methods=["GET", "POST"])
@login_required
def create_project():
    error = None

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        objective = request.form.get("objective", "").strip()
        stage = request.form.get("stage", "Planning")
        due_date_text = request.form.get("due_date", "")

        valid_stages = {
            "Planning",
            "Research",
            "Writing",
            "Production",
            "Editing",
        }

        if stage not in valid_stages:
            stage = "Planning"

        if not title or not objective:
            error = (
                "Please enter a project title and objective."
            )

        else:
            due_date = None

            if due_date_text:
                try:
                    due_date = datetime.strptime(
                        due_date_text,
                        "%Y-%m-%d",
                    ).date()

                except ValueError:
                    error = "Please enter a valid due date."

            if error is None:
                new_project = Project(
                    title=title,
                    objective=objective,
                    stage=stage,
                    due_date=due_date,
                    progress=0,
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

    project = get_current_user_project(project_id)
    statement = db.select(ProductionTask).where(
        ProductionTask.id == task_id,
        ProductionTask.project_id == project.id,
    )
    task = db.session.execute(statement).scalar_one_or_none()

    if task is None:
        abort(404)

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

    task.title = title
    task.category = category
    task.priority = priority
    task.due_date = due_date
    db.session.commit()

    flash("Production task updated.", "success")
    return redirect(return_url)

if __name__ == "__main__":
    app.run(debug=True)

