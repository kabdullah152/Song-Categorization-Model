import sqlite3, spotipy
from spotipy.oauth2 import SpotifyClientCredentials
conn = sqlite3.connect('app_data.db')
c = conn.cursor()
c.execute('SELECT spotify_client_id, spotify_client_secret FROM users LIMIT 1')
cid, csec = c.fetchone()
print(cid, csec)

auth_manager = SpotifyClientCredentials(client_id=cid, client_secret=csec)
sp = spotipy.Spotify(auth_manager=auth_manager)
res = sp.search(q="track:Slow Down artist:Bobby V.", type='track', limit=1)
if res['tracks']['items']:
    item = res['tracks']['items'][0]
    artist_id = item['artists'][0]['id']
    print("Artist ID:", artist_id)
    artist_data = sp.artist(artist_id)
    print("Genres:", artist_data.get('genres'))
