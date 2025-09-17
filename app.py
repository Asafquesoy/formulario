# app.py
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
import os
import psycopg2
from psycopg2.errors import UniqueViolation
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from functools import wraps
import traceback
import unicodedata

# ---------------------------------------
# Cargar .env
# ---------------------------------------
load_dotenv()

# ---------------------------------------
# Config Flask
# ---------------------------------------
app = Flask(__name__, static_folder='static', static_url_path='/static')
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0  # evita caché en desarrollo
app.secret_key = os.getenv("SECRET_KEY", "devsecret")

# ---------------------------------------
# Config DB
# ---------------------------------------
DB_NAME = os.getenv("PGDATABASE", "formulario")
DB_USER = os.getenv("PGUSER", "postgres")
DB_PASS = os.getenv("PGPASSWORD", "postgres")
DB_HOST = os.getenv("PGHOST", "localhost")
DB_PORT = os.getenv("PGPORT", "5432")

def get_conn():
    return psycopg2.connect(
        dbname=DB_NAME, user=DB_USER, password=DB_PASS,
        host=DB_HOST, port=DB_PORT
    )

# ---------------------------------------
# Auth helper
# ---------------------------------------
def login_required(view_func):
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Primero inicia sesión.", "warning")
            return redirect(url_for("home"))
        return view_func(*args, **kwargs)
    return wrapper

# ---------------------------------------
# DDL
# ---------------------------------------
def create_tables():
    ddl_users = """
    CREATE TABLE IF NOT EXISTS users (
        id SERIAL PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT NOW()
    );
    """
    ddl_movie = """
    CREATE TABLE IF NOT EXISTS movie_responses (
        id SERIAL PRIMARY KEY,
        user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        q1 TEXT, q2 TEXT, q3 TEXT, q4 TEXT, q5 TEXT,
        q6 TEXT, q7 TEXT, q8 TEXT, q9 TEXT, q10 TEXT,
        created_at TIMESTAMP DEFAULT NOW()
    );
    """
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(ddl_users)
        cur.execute(ddl_movie)

# ---------------------------------------
# Títulos y opciones REALES del formulario
# ---------------------------------------
QUESTION_TITLES = {
    "q1":  "¿Cuál es tu película favorita?",
    "q2":  "¿Qué género de películas prefieres?",
    "q3":  "¿Cuál fue la última película que viste?",
    "q4":  "¿Qué actor o actriz te gusta más?",
    "q5":  "¿Prefieres ver películas en…?",
    "q6":  "¿Qué director de cine prefieres?",
    "q7":  "¿Qué película te hizo llorar?",
    "q8":  "¿Qué película has visto más veces?",
    "q9":  "¿Qué película recomendarías a un amigo?",
    "q10": "¿Qué saga de películas es tu favorita?",
}

CHOICES = {
    "q1":  ["El Padrino", "El Señor de los Anillos", "Titanic", "Star Wars", "Avengers: Endgame"],
    "q2":  ["Acción", "Comedia", "Drama", "Ciencia Ficción", "Terror", "Animación"],
    "q3":  ["Oppenheimer", "Barbie", "Spider-Man: No Way Home", "Avatar: The Way of Water", "Otra"],
    "q4":  ["Leonardo DiCaprio", "Scarlett Johansson", "Robert Downey Jr.", "Jennifer Lawrence", "Denzel Washington"],
    "q5":  ["Cine", "Casa", "Streaming (Netflix, Disney+, etc.)"],
    "q6":  ["Christopher Nolan", "Steven Spielberg", "Martin Scorsese", "James Cameron", "Quentin Tarantino"],
    "q7":  ["La Vida es Bella", "Titanic", "En busca de la felicidad", "Coco", "Otra"],
    "q8":  ["Harry Potter", "El Señor de los Anillos", "Avengers", "Star Wars", "Otra"],
    "q9":  ["Inception", "Forrest Gump", "Matrix", "El Padrino", "Otra"],
    "q10": ["Harry Potter", "Star Wars", "Marvel (UCM)", "El Señor de los Anillos", "Rápidos y Furiosos"],
}

def _norm(s: str) -> str:
    return unicodedata.normalize("NFKC", (s or "").strip()).casefold()

LETTER_INDEX = {"A": 0, "B": 1, "C": 2, "D": 3}

def group_counts_for(column_name: str):
    """
    Cuenta por opción REAL del formulario.
    Soporta datos legados 'A/B/C/D' mapeándolos al índice 0..3.
    Ignora valores fuera de catálogo (si quieres sumarlos en 'Otra', descomenta abajo).
    """
    allowed = {f"q{i}" for i in range(1, 11)}
    if column_name not in allowed:
        return [], []

    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(f"""
            SELECT TRIM({column_name}) AS answer, COUNT(*) AS total
            FROM movie_responses
            WHERE {column_name} IS NOT NULL AND {column_name} <> ''
            GROUP BY TRIM({column_name});
        """)
        rows = cur.fetchall()

    opts = CHOICES.get(column_name, [])
    if not opts:
        labels = [r[0] for r in rows]
        values = [int(r[1]) for r in rows]
        return labels, values

    norm_to_idx = {_norm(opt): i for i, opt in enumerate(opts)}
    counts = [0] * len(opts)

    for raw_ans, cnt in rows:
        ans = (raw_ans or "").strip()
        if not ans:
            continue

        # Compatibilidad con A/B/C/D
        u = ans.upper()
        if u in LETTER_INDEX:
            idx = LETTER_INDEX[u]
            if idx < len(counts):
                counts[idx] += int(cnt)
            continue

        # Match por texto normalizado
        idx = norm_to_idx.get(_norm(ans))
        if idx is not None:
            counts[idx] += int(cnt)
        # else:
        #     if "Otra" in opts:
        #         counts[opts.index("Otra")] += int(cnt)

    return opts, counts

# ---------------------------------------
# Rutas
# ---------------------------------------
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "GET":
        return render_template("register.html")

    name = (request.form.get("name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""
    confirm = request.form.get("confirm") or ""

    if not name or not email or not password:
        flash("Completa todos los campos.", "warning")
        return redirect(url_for("registro"))
    if password != confirm:
        flash("Las contraseñas no coinciden.", "warning")
        return redirect(url_for("registro"))

    pw_hash = generate_password_hash(password)

    try:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute("""
                INSERT INTO users (name, email, password_hash)
                VALUES (%s, %s, %s)
                RETURNING id;
            """, (name, email, pw_hash))
            uid = cur.fetchone()[0]

        session["user_id"] = uid
        session["user_email"] = email
        session["user_name"] = name

        flash("Cuenta creada correctamente.", "success")
        return redirect(url_for("formulario"))
    except UniqueViolation:
        flash("Ese correo ya está registrado.", "error")
        return redirect(url_for("registro"))
    except Exception:
        traceback.print_exc()
        flash("No fue posible registrar.", "error")
        return redirect(url_for("registro"))

@app.route("/login", methods=["POST"])
def login():
    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""

    if not email or not password:
        flash("Ingresa correo y contraseña.", "warning")
        return redirect(url_for("home"))

    try:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT id, name, password_hash FROM users WHERE email=%s;", (email,))
            row = cur.fetchone()
            if not row:
                flash("Correo no encontrado.", "warning")
                return redirect(url_for("home"))

            uid, name, pw_hash = row
            if not check_password_hash(pw_hash, password):
                flash("Contraseña incorrecta.", "warning")
                return redirect(url_for("home"))

        session["user_id"] = uid
        session["user_email"] = email
        session["user_name"] = name

        flash(f"Bienvenido, {name}.", "success")
        return redirect(url_for("formulario"))
    except Exception:
        traceback.print_exc()
        flash("No fue posible iniciar sesión.", "error")
        return redirect(url_for("home"))

@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada.", "info")
    return redirect(url_for("home"))

@app.route("/formulario", methods=["GET", "POST"])
@login_required
def formulario():
    if request.method == "GET":
        return render_template("formulario.html", nombre=session.get("user_name"))

    values = {f"q{i}": request.form.get(f"q{i}") or None for i in range(1, 11)}
    values["user_id"] = session.get("user_id")

    try:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute("""
                INSERT INTO movie_responses
                (user_id, q1,q2,q3,q4,q5,q6,q7,q8,q9,q10)
                VALUES (%(user_id)s,%(q1)s,%(q2)s,%(q3)s,%(q4)s,%(q5)s,%(q6)s,%(q7)s,%(q8)s,%(q9)s,%(q10)s);
            """, values)
        flash("Respuestas guardadas.", "success")
        return redirect(url_for("formulario"))
    except Exception:
        traceback.print_exc()
        flash("No fue posible guardar.", "error")
        return redirect(url_for("formulario"))

@app.route("/respuestas")
@login_required
def respuestas():
    try:
        uid = session.get("user_id")
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute("""
                SELECT id, created_at, q1,q2,q3,q4,q5,q6,q7,q8,q9,q10
                FROM movie_responses
                WHERE user_id = %s
                ORDER BY created_at DESC;
            """, (uid,))
            rows = cur.fetchall()
        return render_template("respuestas.html", rows=rows)
    except Exception:
        traceback.print_exc()
        flash("No se pudieron cargar tus respuestas.", "error")
        return redirect(url_for("formulario"))

# ---------------------------------------
# Gráficas (global, todos los usuarios)
# ---------------------------------------
@app.route("/graficas")
@login_required
def graficas():
    chart_data = {}
    for i in range(1, 11):
        q = f"q{i}"
        labels, values = group_counts_for(q)
        chart_data[q] = {"labels": labels, "values": values}

    # Hay datos si alguna suma es > 0
    has_data = any(sum(d["values"]) > 0 for d in chart_data.values())
    return render_template(
        "graficas.html",
        chart_data=chart_data,
        has_data=has_data,
        question_titles=QUESTION_TITLES
    )

@app.route("/graficas_data.json")
@login_required
def graficas_data_json():
    chart_data = {}
    for i in range(1, 11):
        q = f"q{i}"
        labels, values = group_counts_for(q)
        chart_data[q] = {"labels": labels, "values": values}
    return jsonify(chart_data)

# ---------------------------------------
# Errores
# ---------------------------------------
@app.errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404, msg="Recurso no encontrado"), 404

@app.errorhandler(500)
def server_err(e):
    return render_template("error.html", code=500, msg="Error interno del servidor"), 500

# ---------------------------------------
# Crear tablas al iniciar
# ---------------------------------------
with app.app_context():
    try:
        create_tables()
    except Exception:
        traceback.print_exc()
        print("⚠️ No se pudieron crear/verificar las tablas. Revisa conexión y credenciales.")

if __name__ == "__main__":
    app.run(debug=True)
