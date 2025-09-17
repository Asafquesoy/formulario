import bcrypt
from db import get_conn, put_conn

# ===== Usuarios =====
def crear_usuario(nombre: str, email: str, password: str) -> int:
    conn = get_conn()
    try:
        with conn, conn.cursor() as cur:
            password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
            cur.execute(
                """
                INSERT INTO system_users (nombre, email, password_hash)
                VALUES (%s, %s, %s)
                RETURNING id
                """,
                (nombre, email, password_hash)
            )
            (user_id,) = cur.fetchone()
            return user_id
    finally:
        put_conn(conn)

def autenticar(email: str, password: str) -> int | None:
    conn = get_conn()
    try:
        with conn, conn.cursor() as cur:
            cur.execute("SELECT id, password_hash FROM system_users WHERE email=%s", (email,))
            row = cur.fetchone()
            if not row:
                return None
            user_id, password_hash = row
            if bcrypt.checkpw(password.encode(), password_hash.encode()):
                return user_id
            return None
    finally:
        put_conn(conn)

# ===== Formulario películas (q1..q10) =====
def guardar_movie_survey(user_id: int, data: dict) -> int:
    """data espera llaves 'q1'..'q10'. Devuelve id de la respuesta."""
    fields = [f"q{i}" for i in range(1, 11)]
    values = [data.get(f) for f in fields]

    conn = get_conn()
    try:
        with conn, conn.cursor() as cur:
            cur.execute(
                f"""
                INSERT INTO movie_survey_responses (user_id, {', '.join(fields)})
                VALUES (%s, {', '.join(['%s'] * len(fields))})
                RETURNING id
                """,
                (user_id, *values)
            )
            (rid,) = cur.fetchone()
            return rid
    finally:
        put_conn(conn)
