import sqlite3
import hashlib
import json

DB_FILE = 'app_data.db'

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password_hash TEXT,
            spotify_client_id TEXT,
            spotify_client_secret TEXT,
            genius_token TEXT,
            song_list_json TEXT,
            spotify_token_info TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            song_title TEXT,
            artist TEXT,
            custom_genre TEXT,
            rating INTEGER,
            ai_score REAL
        )
    ''')
    conn.commit()
    conn.close()

def save_feedback(username, song_title, artist, custom_genre, rating, ai_score):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        INSERT INTO feedback (username, song_title, artist, custom_genre, rating, ai_score)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (username, song_title, artist, custom_genre, rating, ai_score))
    conn.commit()
    conn.close()

def get_feedback_for_genre(username, custom_genre):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        SELECT song_title, artist, rating FROM feedback 
        WHERE username = ? AND custom_genre = ?
    ''', (username, custom_genre))
    rows = c.fetchall()
    conn.close()
    
    feedback_dict = {}
    for r in rows:
        # Save the latest rating since they might have rated it multiple times
        feedback_dict[f"{r[0]} - {r[1]}"] = r[2]
    return feedback_dict

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def create_user(username, password):
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute('INSERT INTO users (username, password_hash, song_list_json) VALUES (?, ?, ?)',
                  (username, hash_password(password), "[]"))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def verify_user(username, password):
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT password_hash FROM users WHERE username = ?', (username,))
    row = c.fetchone()
    conn.close()
    if row and row[0] == hash_password(password):
        return True
    return False

def get_user_data(username):
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT spotify_client_id, spotify_client_secret, genius_token, song_list_json, spotify_token_info FROM users WHERE username = ?', (username,))
    row = c.fetchone()
    conn.close()
    if row:
        return {
            'spotify_client_id': row[0] or "",
            'spotify_client_secret': row[1] or "",
            'genius_token': row[2] or "",
            'song_list': json.loads(row[3] if row[3] else "[]"),
            'spotify_token_info': json.loads(row[4]) if row[4] else None
        }
    return None

def update_user_keys(username, spotify_id, spotify_secret, genius_token):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        UPDATE users 
        SET spotify_client_id = ?, spotify_client_secret = ?, genius_token = ?
        WHERE username = ?
    ''', (spotify_id, spotify_secret, genius_token, username))
    conn.commit()
    conn.close()

def update_user_songs(username, song_list):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('UPDATE users SET song_list_json = ? WHERE username = ?', (json.dumps(song_list), username))
    conn.commit()
    conn.close()

def update_spotify_token(username, token_info):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('UPDATE users SET spotify_token_info = ? WHERE username = ?', (json.dumps(token_info) if token_info else None, username))
    conn.commit()
    conn.close()
