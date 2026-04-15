import sqlite3
import json
import requests
from bs4 import BeautifulSoup
import time

DB_FILE = 'app_data.db'

def extract_tags_from_genius(url):
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            tags = []
            for a in soup.find_all('a', href=True):
                if '/tags/' in a['href']:
                    tags.append(a.text.strip())
            return list(dict.fromkeys([t for t in tags if t]))
    except Exception as e:
        print(f"Error extracting tags from {url}: {e}")
    return []

def migrate():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT username, song_list_json FROM users')
    rows = c.fetchall()

    for username, song_list_json in rows:
        if not song_list_json:
            continue
            
        song_list = json.loads(song_list_json)
        updated_count = 0
        
        for song in song_list:
            if song.get('genius_url') and not song.get('genius_tags'):
                print(f"[{username}] Extracting tags for: {song['title']}...")
                tags = extract_tags_from_genius(song['genius_url'])
                if tags:
                    print(f" -> Found tags: {tags}")
                    song['genius_tags'] = tags
                    updated_count += 1
                else:
                    print(" -> No tags found.")
                time.sleep(1) # Prevent rate-limiting
                
        if updated_count > 0:
            c.execute('UPDATE users SET song_list_json = ? WHERE username = ?', (json.dumps(song_list), username))
            conn.commit()
            print(f"Updated {updated_count} songs for user: {username}")
            
    conn.close()
    print("Migration complete!")

if __name__ == '__main__':
    migrate()
