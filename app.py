#!/usr/bin/env python3
import os
from datetime import datetime, date
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, current_user, login_required
from flask_wtf import FlaskForm, CSRFProtect, csrf
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, SelectField, DateField
from wtforms.validators import DataRequired, Email, Length
from werkzeug.security import generate_password_hash, check_password_hash

# -------------------- App & Config --------------------
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///todo.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

csrf_protect = CSRFProtect(app)

# -------------------- Models --------------------
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    todos = db.relationship("Todo", backref="owner", lazy=True, cascade="all, delete-orphan")

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


class Todo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=True)

    category = db.Column(db.String(60), default="General")
    priority = db.Column(db.String(10), default="Medium")  # Low / Medium / High
    due_date = db.Column(db.Date, nullable=True)

    is_done = db.Column(db.Boolean, default=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# -------------------- Forms --------------------
class RegisterForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(min=2, max=80)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6)])
    submit = SubmitField("Create Account")

class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Sign In")

class TodoForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(min=1, max=160)])
    description = TextAreaField("Description")
    category = StringField("Category", default="General")
    priority = SelectField("Priority", choices=[("Low", "Low"), ("Medium", "Medium"), ("High", "High")], default="Medium")
    due_date = DateField("Due Date", format="%Y-%m-%d", validators=[], default=None)
    submit = SubmitField("Add Task")

# -------------------- Login Loader --------------------
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# -------------------- CLI Helper --------------------
@app.cli.command("init-db")
def init_db():
    """Initialize the database."""
    db.create_all()
    print("✅ Database initialized")

# -------------------- Routes (Auth) --------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data.lower()).first():
            flash("Email already registered. Please log in.", "warning")
            return redirect(url_for("login"))
        u = User(name=form.name.data.strip(), email=form.email.data.lower())
        u.set_password(form.password.data)
        db.session.add(u)
        db.session.commit()
        flash("Account created. Please sign in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html", form=form)

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            flash("Welcome back!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid credentials.", "danger")
    return render_template("login.html", form=form)

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Signed out.", "info")
    return redirect(url_for("login"))

# -------------------- Routes (App) --------------------
@app.route("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/dashboard", methods=["GET", "POST"])
@login_required
def dashboard():
    form = TodoForm()
    if form.validate_on_submit():
        todo = Todo(
            user_id=current_user.id,
            title=form.title.data.strip(),
            description=form.description.data.strip() if form.description.data else None,
            category=form.category.data.strip() if form.category.data else "General",
            priority=form.priority.data,
            due_date=form.due_date.data,
        )
        db.session.add(todo)
        db.session.commit()
        flash("Task added!", "success")
        return redirect(url_for("dashboard"))

    # Filters & search
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "all")  # all/active/completed
    sort = request.args.get("sort", "created_desc")  # created_desc, due_asc, priority_desc

    todos = Todo.query.filter_by(user_id=current_user.id)

    if q:
        like = f"%{q.lower()}%"
        todos = todos.filter(
            db.or_(
                db.func.lower(Todo.title).like(like),
                db.func.lower(Todo.description).like(like),
                db.func.lower(Todo.category).like(like),
            )
        )

    if status == "active":
        todos = todos.filter_by(is_done=False)
    elif status == "completed":
        todos = todos.filter_by(is_done=True)

    if sort == "created_desc":
        todos = todos.order_by(Todo.created_at.desc())
    elif sort == "due_asc":
        todos = todos.order_by(Todo.due_date.asc().nulls_last(), Todo.created_at.desc())
    elif sort == "priority_desc":
        # Map priority to weight for ordering (High > Medium > Low)
        priority_weight = db.case(
            (Todo.priority == "High", 3),
            (Todo.priority == "Medium", 2),
            else_=1
        )
        todos = todos.order_by(priority_weight.desc(), Todo.created_at.desc())

    todo_items = todos.all()

    # Stats
    total = Todo.query.filter_by(user_id=current_user.id).count()
    done = Todo.query.filter_by(user_id=current_user.id, is_done=True).count()
    active = total - done

    return render_template("dashboard.html", form=form, todos=todo_items, q=q, status=status, sort=sort,
                           total=total, done=done, active=active)

# -------------------- API (JSON) --------------------
@app.post("/api/todos")
@login_required
@csrf_protect.exempt
def api_create_todo():
    data = request.get_json(force=True, silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Title is required"}), 400
    todo = Todo(
        user_id=current_user.id,
        title=title,
        description=(data.get("description") or "").strip() or None,
        category=(data.get("category") or "General").strip() or "General",
        priority=(data.get("priority") or "Medium"),
        due_date=(datetime.strptime(data["due_date"], "%Y-%m-%d").date() if data.get("due_date") else None),
    )
    db.session.add(todo)
    db.session.commit()
    return jsonify({"id": todo.id, "ok": True})

@app.post("/api/todos/<int:todo_id>/toggle")
@login_required
@csrf_protect.exempt
def api_toggle(todo_id):
    todo = Todo.query.filter_by(id=todo_id, user_id=current_user.id).first_or_404()
    todo.is_done = not todo.is_done
    db.session.commit()
    return jsonify({"ok": True, "is_done": todo.is_done})

@app.post("/api/todos/<int:todo_id>")
@login_required
@csrf_protect.exempt
def api_update(todo_id):
    todo = Todo.query.filter_by(id=todo_id, user_id=current_user.id).first_or_404()
    data = request.get_json(force=True, silent=True) or {}
    if "title" in data:
        title = (data.get("title") or "").strip()
        if not title:
            return jsonify({"error": "Title is required"}), 400
        todo.title = title
    if "description" in data:
        todo.description = (data.get("description") or "").strip() or None
    if "category" in data:
        todo.category = (data.get("category") or "General").strip() or "General"
    if "priority" in data:
        todo.priority = data.get("priority") or "Medium"
    if "due_date" in data:
        todo.due_date = (datetime.strptime(data["due_date"], "%Y-%m-%d").date() if data.get("due_date") else None)
    db.session.commit()
    return jsonify({"ok": True})

@app.delete("/api/todos/<int:todo_id>")
@login_required
@csrf_protect.exempt
def api_delete(todo_id):
    todo = Todo.query.filter_by(id=todo_id, user_id=current_user.id).first_or_404()
    db.session.delete(todo)
    db.session.commit()
    return jsonify({"ok": True})

# -------------------- Error Handlers --------------------
@app.errorhandler(404)
def not_found(e):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Not found"}), 404
    return render_template("404.html"), 404

@app.errorhandler(400)
def bad_request(e):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Bad request"}), 400
    flash("Bad request.", "danger")
    return redirect(url_for("dashboard"))

# -------------------- Main --------------------
def ensure_db():
    """Create DB tables on first run."""
    with app.app_context():
        db.create_all()

if __name__ == "__main__":
    ensure_db()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
