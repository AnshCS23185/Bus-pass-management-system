from flask import Flask, render_template, request, redirect, url_for, session, flash
from datetime import datetime, timedelta, date
from models import get_connection

app = Flask(__name__)
app.secret_key = "your_secret_key"


# ---------------------- ROUTES ----------------------

@app.route('/')
def index():
    return render_template('index.html')


# ---------------------- SIGNUP ----------------------
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        db = get_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        existing = cursor.fetchone()

        if existing:
            flash("Email already registered!", "danger")
            db.close()
            return redirect(url_for('signup'))

        cursor.execute("INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
                       (name, email, password))
        db.commit()
        db.close()

        flash("Signup successful! Please login.", "success")
        return redirect(url_for('login'))

    return render_template('signup.html')


# ---------------------- LOGIN ----------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        db = get_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT * FROM users WHERE email = %s AND password = %s", (email, password))
        user = cursor.fetchone()
        db.close()

        if user:
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_email'] = user['email']
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid email or password!", "danger")

    return render_template('login.html')


# ---------------------- DASHBOARD ----------------------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM users WHERE id = %s", (session['user_id'],))
    user = cursor.fetchone()

    cursor.execute("""
        SELECT issue_date, expiry_date, status 
        FROM passes 
        WHERE user_id = %s AND status = 'Active'
    """, (session['user_id'],))
    active_pass = cursor.fetchone()

    db.close()
    return render_template('dashboard.html', user=user, active_pass=active_pass)


# ---------------------- ISSUE PASS ----------------------
@app.route("/issue_pass", methods=["GET", "POST"])
def issue_pass():
    if "user_id" not in session:
        flash("Please login first!", "warning")
        return redirect(url_for("login"))

    user_id = session["user_id"]

    if request.method == "POST":
        conn = get_connection()
        cursor = conn.cursor()

        # Business logic
        issue_date = date.today()
        expiry_date = issue_date + timedelta(days=30)   # 1 month validity
        status = "Active"

        # Insert new pass
        cursor.execute(
            "INSERT INTO passes (user_id, issue_date, expiry_date, status) VALUES (%s, %s, %s, %s)",
            (user_id, issue_date, expiry_date, status)
        )

        # Log history
        cursor.execute(
            "INSERT INTO history (user_id, action, action_date) VALUES (%s, %s, %s)",
            (user_id, "Issued New Pass", datetime.now())
        )

        conn.commit()
        cursor.close()
        conn.close()

        flash("New bus pass issued successfully!", "success")
        return redirect(url_for("dashboard"))

    return render_template("issue_pass.html")


# ---------------------- RENEW PASS ----------------------
@app.route("/renew_pass", methods=["GET", "POST"])
def renew_pass():
    if "user_id" not in session:
        flash("Please login first!", "warning")
        return redirect(url_for("login"))

    user_id = session["user_id"]

    if request.method == "POST":
        new_expiry = request.form.get("new_expiry")

        if not new_expiry:
            flash("Please select a new expiry date.", "danger")
            return redirect(url_for("renew_pass"))

        conn = get_connection()
        cursor = conn.cursor()

        # Update expiry date for active pass
        cursor.execute(
            "UPDATE passes SET expiry_date = %s WHERE user_id = %s AND status = 'Active'",
            (new_expiry, user_id)
        )

        # Log history
        cursor.execute(
            "INSERT INTO history (user_id, action, action_date) VALUES (%s, %s, %s)",
            (user_id, "Renewed Pass", datetime.now())
        )

        conn.commit()
        cursor.close()
        conn.close()

        flash("Pass renewed successfully!", "success")
        return redirect(url_for("dashboard"))

    return render_template("renew_pass.html")


# ---------------------- HISTORY ----------------------
@app.route('/history')
def history():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM history WHERE user_id = %s ORDER BY action_date DESC", (session['user_id'],))
    history_records = cursor.fetchall()
    db.close()

    # pass as "history" (to match template)
    return render_template('history.html', history=history_records)


# ---------------------- LOGOUT ----------------------
@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully!", "info")
    return redirect(url_for('login'))


# ---------------------- MAIN ----------------------
if __name__ == '__main__':
    app.run(debug=True)
