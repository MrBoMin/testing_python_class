# ==========================================================
#  To-Do List  -  Back-end API (Flask + SQLite)
# ----------------------------------------------------------
#  This program does NOT show any web page.
#  It only receives requests and answers with JSON data.
#  The front-end (index.html) talks to it using fetch().
#
#  The tasks are saved in a SQLite database file: todos.db
#  (sqlite3 comes with Python - nothing extra to install.)
#
#  How to run:
#     pip install flask
#     python server.py
#  Then open index.html in your browser.
# ==========================================================

import sqlite3
from flask import Flask, jsonify, request

app = Flask(__name__)

DATABASE = "todos.db"   # the file where our data lives


# ----------------------------------------------------------
# Database helpers
# ----------------------------------------------------------
def get_db():
    """Open a connection to the database file."""
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row   # lets us use row["text"] instead of row[1]
    return connection


def create_table():
    """Create the 'todos' table the first time the server starts."""
    connection = get_db()
    connection.execute("""
        CREATE TABLE IF NOT EXISTS todos (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT    NOT NULL,
            done INTEGER NOT NULL DEFAULT 0
        )
    """)
    connection.commit()
    connection.close()


def row_to_dict(row):
    """Turn one database row into a dictionary for JSON."""
    return {"id": row["id"], "text": row["text"], "done": bool(row["done"])}


# ----------------------------------------------------------
# Allow the browser to call this API from index.html.
# (Browsers block requests between different "origins"
#  unless the server says it is OK. This is called CORS.)
# ----------------------------------------------------------
@app.after_request
def allow_browser(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE"
    return response


# 1) READ - get all tasks
#    GET /api/todos
#    SQL: SELECT
@app.route("/api/todos", methods=["GET"])
def get_todos():
    connection = get_db()
    rows = connection.execute("SELECT * FROM todos ORDER BY id").fetchall()
    connection.close()

    todos = [row_to_dict(row) for row in rows]
    return jsonify(todos)


# 2) CREATE - add a new task
#    POST /api/todos      body: {"text": "Buy milk"}
#    SQL: INSERT
@app.route("/api/todos", methods=["POST"])
def add_todo():
    data = request.get_json()
    text = (data or {}).get("text", "").strip()

    if text == "":
        return jsonify({"error": "Task text is required"}), 400

    connection = get_db()
    # The ? is a placeholder: sqlite3 safely puts the value in for us.
    # (Never build SQL by joining strings - that allows "SQL injection".)
    cursor = connection.execute("INSERT INTO todos (text) VALUES (?)", (text,))
    connection.commit()
    new_id = cursor.lastrowid
    row = connection.execute("SELECT * FROM todos WHERE id = ?", (new_id,)).fetchone()
    connection.close()

    return jsonify(row_to_dict(row)), 201


# 3) UPDATE - mark a task done / not done
#    PUT /api/todos/1     body: {"done": true}
#    SQL: UPDATE
@app.route("/api/todos/<int:todo_id>", methods=["PUT"])
def update_todo(todo_id):
    data = request.get_json()
    done = bool((data or {}).get("done", False))

    connection = get_db()
    connection.execute("UPDATE todos SET done = ? WHERE id = ?", (int(done), todo_id))
    connection.commit()
    row = connection.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    connection.close()

    if row is None:
        return jsonify({"error": "Task not found"}), 404
    return jsonify(row_to_dict(row))


# 4) DELETE - remove a task
#    DELETE /api/todos/1
#    SQL: DELETE
@app.route("/api/todos/<int:todo_id>", methods=["DELETE"])
def delete_todo(todo_id):
    connection = get_db()
    cursor = connection.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    connection.commit()
    connection.close()

    if cursor.rowcount == 0:
        return jsonify({"error": "Task not found"}), 404
    return jsonify({"message": "Task deleted"})


# Make sure the table exists before we handle any request
create_table()

if __name__ == "__main__":
    # debug=True: auto-restart when you save the file + helpful errors
    app.run(port=5001, debug=True)
