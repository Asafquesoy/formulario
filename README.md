# Proyecto: Formulario de Películas — Flask + PostgreSQL

Este documento explica cómo clonar, configurar y ejecutar la app **Flask + PostgreSQL** con las vistas de **formulario**, **respuestas** y **gráficas globales**.

---

## 🧰 Requisitos

- **Python 3.10+**
- **PostgreSQL 13+** (con pgAdmin o consola `psql`)
- Acceso a internet (Chart.js por CDN)

> **Windows + PowerShell**: si al activar el entorno virtual ves que “la ejecución de scripts está deshabilitada”, revisa el paso 6.

---

## 📦 Clonar el repositorio

```bash
git clone https://github.com/Asafquesoy/formulario.git
cd <tu-repo>
```

Estructura sugerida (resumen):
```
<tu-repo>/
  app.py
  .env                 (lo crearás en el paso 4)
  requirements.txt     (opcional)
  /templates
    index.html
    register.html
    formulario.html
    respuestas.html
    graficas.html
    error.html
  /static/css
    style.css
```

---

## 🗄️ Crear la base de datos en PostgreSQL

Abre **pgAdmin** o `psql` y crea la base:

```sql
CREATE DATABASE formulario;
```

(🔐 Opcional) Crea un usuario dedicado:

```sql
CREATE USER form_user WITH PASSWORD 'form_pass';
GRANT ALL PRIVILEGES ON DATABASE formulario TO form_user;
```

> La app crea/verifica automáticamente las tablas `users` y `movie_responses` al iniciar (`create_tables()`).

---

## 🔑 Configurar variables de entorno (.env)

Crea un archivo **.env** en la raíz del proyecto con:

```env
# Flask
SECRET_KEY=devsecret

# PostgreSQL
PGDATABASE=formulario
PGUSER=postgres         # o form_user
PGPASSWORD=postgres     # o form_pass
PGHOST=localhost
PGPORT=5432
```

> No subas este archivo al repositorio público (contiene credenciales).

---

## 🐍 Crear y activar el entorno virtual

### Windows (CMD)
```bat
python -m venv .venv
.\.venv\Scripts\activate.bat
```

### Windows (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Linux / macOS
```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

## ⚠️ (Solo si PowerShell bloquea scripts)

Si al activar ves “la ejecución de scripts está deshabilitada”, habilita para **CurrentUser**:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
# Cierra y vuelve a abrir PowerShell, luego:
.\.venv\Scripts\Activate.ps1
```

---

## 📥 Instalar dependencias (uno por uno)

Con el *venv* activo:

```powershell
python -m pip install --upgrade pip
python -m pip install Flask
python -m pip install psycopg2-binary
python -m pip install python-dotenv
```

> **Producción (opcional):**  
> `python -m pip install waitress`

(💡) Para guardar las versiones exactas: `pip freeze > requirements.txt`

---

## ▶️ Ejecutar la app

```powershell
python app.py
```

- App: `http://127.0.0.1:5000/`
- Formulario: `/formulario`
- Respuestas del usuario activo: `/respuestas`
- **Gráficas globales**: `/graficas`

> Si ves error de conexión a DB, revisa el `.env`.  
> Al iniciar, la app crea/verifica las tablas necesarias.

---

## 🧪 (Opcional) Insertar datos de prueba

En **pgAdmin** (con la DB `formulario` seleccionada), ejecuta:

```sql
-- Usuarios ficticios
INSERT INTO users (name, email, password_hash) VALUES
('Ana López','ana@example.com','hash1'),
('Luis Pérez','luis@example.com','hash2'),
('María Gómez','maria@example.com','hash3'),
('Carlos Sánchez','carlos@example.com','hash4'),
('Lucía Torres','lucia@example.com','hash5');

-- Respuestas de ejemplo (coinciden con las opciones del formulario)
INSERT INTO movie_responses (user_id,q1,q2,q3,q4,q5,q6,q7,q8,q9,q10) VALUES
(1,'El Padrino','Acción','Oppenheimer','Leonardo DiCaprio','Cine','Christopher Nolan','Titanic','Harry Potter','Inception','Harry Potter'),
(2,'El Señor de los Anillos','Comedia','Barbie','Scarlett Johansson','Streaming (Netflix, Disney+, etc.)','Steven Spielberg','Coco','El Señor de los Anillos','Forrest Gump','Star Wars'),
(3,'Titanic','Drama','Spider-Man: No Way Home','Robert Downey Jr.','Casa','Martin Scorsese','La Vida es Bella','Avengers','Matrix','Marvel (UCM)'),
(4,'Star Wars','Ciencia Ficción','Avatar: The Way of Water','Jennifer Lawrence','Cine','James Cameron','En busca de la felicidad','Star Wars','El Padrino','El Señor de los Anillos'),
(5,'Avengers: Endgame','Terror','Otra','Denzel Washington','Streaming (Netflix, Disney+, etc.)','Quentin Tarantino','Otra','Otra','Otra','Rápidos y Furiosos');
```

Luego visita `/graficas` para ver los conteos globales.

---

## 🧩 Personalización rápida

- Cambia los **títulos** y **opciones** de preguntas en `app.py`:
  - `QUESTION_TITLES` (texto mostrado encima de cada gráfica)
  - `CHOICES` (orden y etiquetas de las opciones como en el formulario)
- Las gráficas usan **Chart.js** por CDN: no requiere instalación adicional.

---

## 🛠️ Solución de problemas comunes

- **PowerShell bloquea el venv** → ver paso 6 (ExecutionPolicy).
- **`UnicodeDecodeError` con `psycopg2`** en Windows:
  - Evita contraseñas con acentos o `ñ` en la DB.
  - Fuerza UTF-8 en la sesión:
    ```powershell
    $env:PYTHONUTF8="1"
    $env:PGCLIENTENCODING="UTF8"
    ```
  - Usa `psycopg2-binary`.
- **“No hay datos para graficar”** pero sí hay filas:
  - Confirma que la app conecta a la **misma DB** que llenaste (ver `.env`).
  - Reinicia el servidor tras cambios.
  - Si añadiste la ruta de diagnóstico `/graficas_diag`, revisa sus conteos.
- **Puerto en uso**:
  - Cambia el puerto en `app.py`:
    ```python
    app.run(host="127.0.0.1", port=5050, debug=True)
    ```

---

## 🚀 (Opcional) Servir en “producción” con Waitress

```powershell
waitress-serve --listen=0.0.0.0:8000 app:app
```
Abre: `http://<IP-de-tu-PC>:8000/`

---

## 📚 Rutas principales

- `GET /` — portada
- `GET/POST /registro` — registro de usuarios
- `POST /login` — iniciar sesión
- `GET /formulario` — formulario de encuesta (protegido)
- `GET /respuestas` — respuestas del usuario autenticado
- `GET /graficas` — **gráficas globales** (todas las respuestas)

---

¡Listo! Si necesitas que agregue capturas o gifs de referencia, los integro en este README.
