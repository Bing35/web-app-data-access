from flask import Flask, render_template, g, request, session, redirect, url_for
import psycopg2
from dotenv import load_dotenv
import os
from urllib.parse import quote_plus
import json
import hashlib
import uuid

load_dotenv()
# Initialize the Flask application
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "your-secret-key-here")
sessionRam = {}

DB_URL = os.getenv("DATABASE_URL", "")
print('db url', DB_URL)


@app.before_request
def require_login():
    public_endpoints = ['login', 'static', 'index']
    if request.endpoint not in public_endpoints:
        if "id" not in session or session["id"] not in sessionRam:
            return redirect(url_for('login', next=request.url))


@app.teardown_appcontext
def close_db(error):
    """Closes the database again at the end of the request."""
    db = g.pop('db', None)
    if db is not None:
        db.close()


@app.route("/")
def index():
    return render_template("index.html", user="users sat")

@app.route("/data")
def data():
    dbUrl = get_session_db_url()

    try:
        dbCon = get_db(dbUrl)
        sqlIn450a = DatabaseHelper("in450a", dbCon).getData()
        sqlIn450b = DatabaseHelper("in450b", dbCon).getData()
        return render_template("data.html", a=sqlIn450a, b=sqlIn450b)
    except Exception as e:
        return render_template("error.html", errorMessage=str(e))

@app.route("/stats")
def stats():
    table = request.args.get("table")
    
    dbUrl = get_session_db_url()

    try:
        dbCon = get_db(dbUrl)
        tableObject = DatabaseHelper(table, dbCon)
        count = tableObject.getCount()
        rows = tableObject.getData()
        
        return render_template("stats.html", table=table, count=count, rows=rows)
    except Exception as e:
        return render_template("error.html", errorMessage=str(e))

@app.route("/in450bnames")
def in450bnames():
    dbUrl = get_session_db_url()

    try:
        dbCon = get_db(dbUrl)
        names = DatabaseHelper("in450b", dbCon).getNames()
        
        return render_template("in450bnames.html", names=names)
    except Exception as e:
        return render_template("error.html", errorMessage=str(e))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    elif request.method == "POST":
        server_ip = request.form.get("server_ip")
        server_port = request.form.get("server_port")
        database_name = request.form.get("database_name")
        username = request.form.get("username")
        password = request.form.get("password")

        try:
            with open('password.json', 'r') as f:
                users = json.load(f)

            if username in users:
                inputHash = hashlib.sha256(password.encode()).hexdigest()

                if inputHash != users[username]['password']:
                    return render_template("login.html", error="wrong username or password")
            else:
                return render_template("login.html", error="wrong username or password")
        except Exception as e:
            return render_template("login.html", error=f"Verification error: {str(e)}")
        
        
        
        # Try to connect to verify credentials
        try:
            conn = psycopg2.connect(
                host=server_ip,
                port=server_port,
                dbname=database_name,
                user=username,
                password=password
            )
            conn.close()

            sessionId = str(uuid.uuid4())
            session["id"] = sessionId

            sessionRam[sessionId] = {
                "host": server_ip,
                "port": server_port,
                "dbname": database_name,
                "user": username,
                "password": password
            }
            
            next_url = request.args.get("next")
            return redirect(next_url or url_for("index"))
        except Exception as e:
            return render_template("login.html", error=str(e))
    
@app.route("/logout")
def logout():
    if "id" in session and session["id"] in sessionRam:
        del sessionRam[session["id"]]
    session.clear()
    return redirect(url_for("index"))




def get_session_db_url():
    if "id" in session and session["id"] in sessionRam:
        cfg = sessionRam[session["id"]]
        return f"postgresql://{quote_plus(cfg['user'])}:{quote_plus(cfg['password'])}@{quote_plus(cfg['host'])}:{quote_plus(cfg['port'])}/{quote_plus(cfg['dbname'])}"
    return None

def get_db(dbUrl=None):
    """Opens a new database connection if there is none yet for the current application context."""
    if 'db' not in g:
        if dbUrl:
            g.db = psycopg2.connect(dbUrl)
        else:
            g.db = psycopg2.connect(DB_URL)

    return g.db

class DatabaseHelper:
    # db_url = DB_URL
    table = None
    dbCon = None

    def __init__(self, table, dbCon):
        if table not in ["in450a", "in450b", 'in450c']:
            raise ValueError("invalid table")

        self.table = table
        self.dbCon = dbCon
    
    def getData(self):
        conn = self.dbCon
        sql = conn.cursor()

        sql.execute(f"select * from {self.table}")
        sqlRows = sql.fetchall()

        sql.close()

        return sqlRows
    
    def getCount(self):
        conn = self.dbCon
        sql = conn.cursor()

        sql.execute(f"select count(*) from {self.table}")
        count = sql.fetchone()[0]

        sql.close()

        return count
    
    def getNames(self):
        if self.table not in ["in450b"]:
            raise ValueError("invalid table")

        conn = self.dbCon
        sql = conn.cursor()

        sql.execute(f"select first_name, last_name from {self.table}")
        sqlRows = sql.fetchall()

        sql.close()

        return sqlRows


# Run the app if this file is executed directly
if __name__ == "__main__":
    app.run(debug=True)



