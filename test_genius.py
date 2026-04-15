import lyricsgenius
import sqlite3

conn = sqlite3.connect('app_data.db')
c = conn.cursor()
c.execute('SELECT genius_token FROM users LIMIT 1')
token = c.fetchone()[0]

genius = lyricsgenius.Genius(token)
song = genius.search_song("So Anxious", "Ginuwine")
song_dict = song.to_dict()
# print what keys are in song_dict
print("KEYS:", song_dict.keys())
if 'tags' in song_dict:
    print("TAGS:", song_dict['tags'])
elif 'primary_artist' in song_dict:
    print("Has primary artist")
else:
    print("NO TAGS!")
