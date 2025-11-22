from flask import Flask, render_template, request, redirect, session, flash, url_for
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash

app=Flask(__name__)
app.secret_key="mysecret123"

mydb=mysql.connector.connect(
    host="localhost",
    user="root",
    password="root",
    database="Notesproject"
)

@app.route('/')
def Home():
    if 'user_id' in session:
        return redirect('/viewall')
    return redirect('/login')

@app.route('/register',methods=['GET','POST'])
def Register():
    if request.method=='POST':
        username=request.form['username'].strip()
        email=request.form['email'].strip()
        password=request.form['password']

        if not username or not email or not password:
            flash("Please fill all fields.", "danger")
            return redirect('/register')
        hashed_pw = generate_password_hash(password)
        cursor = mydb.cursor()
        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        data = cursor.fetchone()
        if data:
            cursor.close()
            mydb.close()
            flash("Username already taken. Choose another.", "danger")
            return redirect('/register')
        
        cursor.execute("INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
                    (username, email, hashed_pw))
        mydb.commit()
        cursor.close()

        flash("Registration successful! You can now log in.", "success")
        return redirect('/login')
    
    return render_template('register.html')


@app.route('/login',methods=['GET','POST'])
def Login():
    if request.method=='POST':
        username=request.form['username']
        password=request.form['password']

        if not username or not password:
            flash("Please enter username and password.", "danger")
            return redirect('/login')
        
        cursor = mydb.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()
        cursor.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash(f"Welcome, {user['username']}!", "success")
            return redirect('/viewall')
        else:
            flash("Invalid username or password.", "danger")
            return redirect('/login')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash("You are logged out.", "info")
    return redirect('/login')

@app.route('/addnote', methods=['GET', 'POST'])
def addnote():
    if 'user_id' not in session:
        flash("Please login first.", "warning")
        return redirect('/login')

    if request.method == 'POST':
        title = request.form['title'].strip()
        content = request.form['content'].strip()
        user_id = session['user_id']

        if not title or not content:
            flash("please fill title and content.", "danger")
            return redirect('/addnote')

        cursor = mydb.cursor()
        cursor.execute("INSERT INTO notes (title, content, user_id) VALUES (%s, %s, %s)",(title, content, user_id))
        mydb.commit()
        cursor.close()

        flash("Note added successfully.", "success")
        return redirect('/viewall')
    return render_template('addnote.html')

@app.route('/viewall')
def viewall():
    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']
    cursor = mydb.cursor(dictionary=True)
    cursor.execute("SELECT id, title, content, created_at FROM notes WHERE user_id = %s ORDER BY created_at DESC", (user_id,))
    notes = cursor.fetchall()
    cursor.close()

    return render_template('viewnote.html', notes=notes)


@app.route('/viewnotes/<int:note_id>')
def viewnotes(note_id):
    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']
    cursor = mydb.cursor(dictionary=True)
    cursor.execute("SELECT id, title, content, created_at FROM notes WHERE id = %s AND user_id = %s", (note_id, user_id))
    note = cursor.fetchone()
    cursor.close()

    if not note:
        flash("You don't have access to this note.", "danger")
        return redirect('/viewall')

    return render_template('singlenote.html', note=note)

@app.route('/updatenote/<int:note_id>', methods=['GET', 'POST'])
def updatenote(note_id):
    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']
    cursor = mydb.cursor(dictionary=True)

    cursor.execute("SELECT id, title, content FROM notes WHERE id = %s AND user_id = %s", (note_id, user_id))
    note = cursor.fetchone()

    if not note:
        cursor.close()
        flash("You are not authorized to edit this note.", "danger")
        return redirect('/viewall')

    if request.method == 'POST':

        title = request.form['title'].strip()
        content = request.form['content'].strip()
        if not title or not content:
            flash("Title and content cannot be empty.", "danger")
            return redirect(url_for('updatenote', note_id=note_id))

        cursor.execute("UPDATE notes SET title = %s, content = %s WHERE id = %s AND user_id = %s",(title, content, note_id, user_id))
        mydb.commit()
        cursor.close()
        flash("Notes updated successfully.", "success")
        return redirect('/viewall')

    cursor.close()
    return render_template('updatenote.html', note=note)

@app.route('/deletenote/<int:note_id>', methods=['POST'])
def deletenote(note_id):
    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']
    cursor = mydb.cursor()
    cursor.execute("DELETE FROM notes WHERE id = %s AND user_id = %s", (note_id, user_id))
    mydb.commit()
    cursor.close()
    flash("Notes is deleted.", "info")
    return redirect('/viewall')


@app.route('/about')
def About():
    return render_template('about.html')


@app.route('/contact')
def Contact():
    return render_template('contact.html')

if __name__ == '__main__':
    app.run(debug=True)
