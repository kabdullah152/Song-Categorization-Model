import os
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
import lyricsgenius

# Exception class for API errors
class APIError(Exception):
    pass

def verify_spotify_song(title, artist, client_id, client_secret):
    """
    Search Spotify for the song and return the closest match.
    """
    if not client_id or not client_secret:
        raise APIError("Spotify API credentials missing. Please provide them in the sidebar.")
    
    try:
        auth_manager = SpotifyClientCredentials(client_id=client_id, client_secret=client_secret)
        sp = spotipy.Spotify(auth_manager=auth_manager)
        
        query = f"track:{title} artist:{artist}"
        results = sp.search(q=query, type='track', limit=5)
        
        if results['tracks']['items']:
            matches = []
            for item in results['tracks']['items']:
                matches.append({
                    'title': item['name'],
                    'artist': item['artists'][0]['name'],
                    'album': item['album']['name'],
                    'image_url': item['album']['images'][0]['url'] if item['album']['images'] else None,
                    'spotify_url': item['external_urls']['spotify'],
                    'spotify_uri': item['uri'],
                    'explicit': item['explicit']
                })
            return matches
        return []
    except Exception as e:
        raise APIError(f"Error accessing Spotify API: {str(e)}")

def search_genius_song(title, artist, access_token):
    """
    Search Genius for the song and fetch lyrics.
    """
    if not access_token:
        raise APIError("Genius API Access Token missing. Please provide it in the sidebar.")
    
    try:
        genius = lyricsgenius.Genius(access_token)
        genius.verbose = False
        song = genius.search_song(title, artist)
        
        if song:
            # Clean up lyrics slightly (lyricsgenius sometimes includes tags or "Embed" text)
            lyrics = song.lyrics
            # Remove the typical ending 'Embed' strings from lyricsgenius
            if lyrics.endswith('Embed'):
                # Sometimes it says '123Embed'
                import re
                lyrics = re.sub(r'\d*Embed$', '', lyrics)
            # Extract tags/genres from Genius via HTML web scraping, as the API removes tags
            genius_tags = []
            try:
                import requests
                from bs4 import BeautifulSoup
                headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
                response = requests.get(song.url, headers=headers, timeout=10)
                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, 'html.parser')
                    tags = []
                    for a in soup.find_all('a', href=True):
                        if '/tags/' in a['href']:
                            tags.append(a.text.strip())
                    genius_tags = list(dict.fromkeys([t for t in tags if t]))
            except Exception:
                pass
            
            return {
                'title': song.title,
                'artist': song.artist,
                'lyrics': lyrics,
                'genius_tags': genius_tags,
                'genius_url': song.url
            }
        return None
    except Exception as e:
        raise APIError(f"Error accessing Genius API: {str(e)}")

def create_spotify_playlist(token_info, playlist_name, track_uris):
    """
    Creates a private playlist on Spotify using the user's OAuth token.
    """
    try:
        sp = spotipy.Spotify(auth=token_info['access_token'])
        user = sp.current_user()
        playlist = sp.user_playlist_create(user['id'], name=playlist_name, public=False)
        if track_uris:
            # Can add max 100 items per request, handling batching if needed
            for i in range(0, len(track_uris), 100):
                sp.playlist_add_items(playlist['id'], items=track_uris[i:i+100])
        return playlist['external_urls']['spotify']
    except Exception as e:
        raise APIError(f"Error creating Spotify playlist: {str(e)}")
