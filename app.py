import streamlit as st
import pandas as pd
from api_utils import verify_spotify_song, search_genius_song, create_spotify_playlist, APIError
from model_utils import load_zero_shot_classifier, categorize_lyrics
from spotipy.oauth2 import SpotifyOAuth
import database as db

st.set_page_config(page_title="Music Categorizer AI", page_icon="🎵", layout="wide")

# Setup DB if not exists
db.init_db()

st.markdown("""
<style>
.stApp { background-color: #0d1117; color: #e6edf3; }
.css-1d391kg { background-color: #161b22; }
.stCard { background: #161b22; padding: 20px; border-radius: 12px; border: 1px solid #30363d; margin-bottom: 20px; }
hr { border-color: #30363d; }
h1, h2, h3 { color: #58a6ff !important; }
</style>
""", unsafe_allow_html=True)

if 'user' not in st.session_state:
    st.session_state.user = None
if 'song_list' not in st.session_state:
    st.session_state.song_list = []
if 'search_results' not in st.session_state:
    st.session_state.search_results = None
if 'spotify_token_info' not in st.session_state:
    st.session_state.spotify_token_info = None

# Spotify OAuth config
REDIRECT_URI = "http://127.0.0.1:8501"

def login_ui():
    st.title("🎵 AI Music Categorizer - Login")
    st.markdown("Please log in to access your persistent music library and API keys.")
    
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Login")
        l_user = st.text_input("Username", key="l_user")
        l_pass = st.text_input("Password", type="password", key="l_pass")
        if st.button("Login", type="primary"):
            if db.verify_user(l_user, l_pass):
                st.session_state.user = l_user
                data = db.get_user_data(l_user)
                st.session_state.song_list = data['song_list']
                st.session_state.spotify_token_info = data.get('spotify_token_info')
                st.success("Logged in!")
                st.rerun()
            else:
                st.error("Invalid username or password.")
                
    with col2:
        st.subheader("Register")
        r_user = st.text_input("New Username", key="r_user")
        r_pass = st.text_input("New Password", type="password", key="r_pass")
        if st.button("Create Account"):
            if r_user and r_pass:
                if db.create_user(r_user, r_pass):
                    st.success("Account created! You can now log in.")
                else:
                    st.error("Username already exists.")
            else:
                st.error("Please fill out both fields.")

if not st.session_state.user:
    login_ui()
    st.stop()

# --- MAIN APP LOGIC FROM HERE ---
user_data = db.get_user_data(st.session_state.user)

with st.sidebar:
    st.header(f"👤 {st.session_state.user}'s Settings")
    if st.button("Logout"):
        st.session_state.user = None
        st.rerun()
    
    st.divider()
    st.header("🔑 API Configurations")
    
    spotify_client_id = st.text_input("Spotify Client ID", type="password", value=user_data['spotify_client_id'])
    spotify_client_secret = st.text_input("Spotify Client Secret", type="password", value=user_data['spotify_client_secret'])
    genius_token = st.text_input("Genius Access Token", type="password", value=user_data['genius_token'])
    
    if st.button("Save API Keys"):
        db.update_user_keys(st.session_state.user, spotify_client_id, spotify_client_secret, genius_token)
        st.success("Keys saved to your profile!")
        
    st.divider()
    
    # Spotify OAuth Flow
    st.markdown("### Spotify Playlist Access")
    if spotify_client_id and spotify_client_secret:
        sp_oauth = SpotifyOAuth(client_id=spotify_client_id, 
                                client_secret=spotify_client_secret, 
                                redirect_uri=REDIRECT_URI, 
                                scope="playlist-modify-private")
        
        # Check query params for OAuth return
        code = st.query_params.get("code")
        if code and not st.session_state.spotify_token_info:
            try:
                token_info = sp_oauth.get_access_token(code)
                st.session_state.spotify_token_info = token_info
                db.update_spotify_token(st.session_state.user, token_info)
                # clear query params so it doesn't re-trigger
                st.query_params.clear()
                st.rerun()
            except Exception as e:
                st.error(f"Failed to authenticate: {e}")
                
        if st.session_state.spotify_token_info:
            st.success("Spotify Authorized for Playlists!")
            if st.button("Reconnect Spotify"):
                 auth_url = sp_oauth.get_authorize_url()
                 st.markdown(f"[Click here to Reconnect]({auth_url})")
        else:
            st.warning("Not connected.")
            auth_url = sp_oauth.get_authorize_url()
            st.markdown(f"**[Click here to Authorize Spotify]({auth_url})**")
    else:
        st.info("Save Spotify API keys above to enable Playlist creation.")

    st.divider()
    with st.spinner("Loading AI model..."):
        classifier = load_zero_shot_classifier()
    st.success("Model `facebook/bart-large-mnli` loaded!")

st.title("🎵 AI Music Categorizer")

tab1, tab2 = st.tabs(["📝 Add Songs & Build List", "🧠 Categorize & Insights"])

with tab1:
    st.header("Search & Verify Songs")
    col1, col2 = st.columns(2)
    with col1:
        search_title = st.text_input("Song Title")
    with col2:
        search_artist = st.text_input("Artist Name")
    
    if st.button("Search on Spotify & Genius", type="primary"):
        if search_title and search_artist:
            try:
                with st.spinner("Searching Spotify..."):
                    results = verify_spotify_song(search_title, search_artist, spotify_client_id, spotify_client_secret)
                if results:
                    st.session_state.search_results = results
                else:
                    st.warning("No matches found on Spotify.")
            except APIError as e:
                st.error(str(e))
        else:
            st.error("Please enter both Title and Artist.")

    if st.session_state.search_results:
        st.subheader("Select the correct match:")
        for idx, result in enumerate(st.session_state.search_results):
            with st.container():
                st.markdown('<div class="stCard">', unsafe_allow_html=True)
                r_col1, r_col2, r_col3 = st.columns([1, 4, 1])
                with r_col1:
                    if result['image_url']: st.image(result['image_url'], width=100)
                with r_col2:
                    st.markdown(f"**{result['title']}** by {result['artist']}")
                    st.markdown(f"*Album:* {result['album']}")
                with r_col3:
                    if st.button(f"Confirm Match", key=f"confirm_{idx}"):
                        try:
                            with st.spinner("Fetching lyrics from Genius..."):
                                genius_data = search_genius_song(result['title'], result['artist'], genius_token)
                            if genius_data:
                                new_song = {
                                    'title': result['title'],
                                    'artist': result['artist'],
                                    'album': result['album'],
                                    'image_url': result['image_url'],
                                    'lyrics': genius_data['lyrics'],
                                    'genius_tags': genius_data.get('genius_tags', []),
                                    'spotify_uri': result.get('spotify_uri'),
                                    'genius_url': genius_data['genius_url']
                                }
                                # Add and sync DB
                                exists = any(s['title'] == new_song['title'] and s['artist'] == new_song['artist'] for s in st.session_state.song_list)
                                if not exists:
                                    st.session_state.song_list.append(new_song)
                                    db.update_user_songs(st.session_state.user, st.session_state.song_list)
                                    st.success(f"Added '{new_song['title']}' to your persistent list!")
                                    st.session_state.search_results = None
                                    st.rerun()
                                else:
                                    st.info("This song is already in your list.")
                            else:
                                st.error("Could not find lyrics on Genius.")
                        except APIError as e:
                            st.error(str(e))
                st.markdown('</div>', unsafe_allow_html=True)

    st.divider()
    st.subheader(f"Your Music List ({len(st.session_state.song_list)} songs)")
    if st.session_state.song_list:
        df = pd.DataFrame(st.session_state.song_list)
        st.dataframe(df[['title', 'artist', 'album']], use_container_width=True)
        
        with st.expander("Manage Music List"):
            songs_to_remove = st.multiselect(
                "Select songs to remove:", 
                [f"{s['title']} - {s['artist']}" for s in st.session_state.song_list]
            )
            if st.button("Remove Selected Songs", type="primary"):
                if songs_to_remove:
                    st.session_state.song_list = [
                        s for s in st.session_state.song_list 
                        if f"{s['title']} - {s['artist']}" not in songs_to_remove
                    ]
                    db.update_user_songs(st.session_state.user, st.session_state.song_list)
                    st.success("Successfully removed selected songs.")
                    st.rerun()
                else:
                    st.warning("Please select at least one song to remove.")

with tab2:
    st.header("Categorize Your Music List")
    if not st.session_state.song_list:
        st.info("Add some songs to analyze them.")
    else:
        st.subheader("1. Standard Classification")
        base_genres = st.text_input("Enter comma-separated genres:", value="Pop, Rap, R&B, Rock, Hip Hop, Jazz, Electronic, Korean Pop, Japanese, Alternative")
        if st.button("Categorize All Songs"):
            genres_list = [g.strip() for g in base_genres.split(',') if g.strip()]
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            results_data = []
            for i, song in enumerate(st.session_state.song_list):
                status_text.text(f"Categorizing '{song['title']}'...")
                tags_str = ", ".join(song.get('genius_tags', [])) if song.get('genius_tags') else "None provided"
                text_to_analyze = f"{song['lyrics']}\n\nGenius Tags: {tags_str}"
                
                res = categorize_lyrics(classifier, text_to_analyze, genres_list, multi_label=True)
                if res and 'labels' in res:
                    valid_genres = []
                    for lbl, score in zip(res['labels'], res['scores']):
                        if score >= 0.4:
                            valid_genres.append(f"{lbl} ({score:.0%})")
                    if not valid_genres and len(res['labels']) > 0:
                        valid_genres.append(f"{res['labels'][0]} ({res['scores'][0]:.0%})")
                    results_data.append({"Title": song['title'], "Artist": song['artist'], "Assigned Categories": ", ".join(valid_genres)})
                progress_bar.progress((i + 1) / len(st.session_state.song_list))
            status_text.text("Done!")
            st.table(pd.DataFrame(results_data))

        st.divider()
        st.subheader("2. Create Custom Genre & Spotify Playlist")
        
        custom_genre_name = st.text_input("Custom Genre Name (e.g., 'Late Night Vibes')")
        song_titles = [f"{s['title']} - {s['artist']}" for s in st.session_state.song_list]
        selected_seeds = st.multiselect("Select at least 5 songs to define this genre:", song_titles)
        
        if 'current_suggestions' not in st.session_state:
            st.session_state.current_suggestions = []
        if 'current_genre' not in st.session_state:
             st.session_state.current_genre = ""
        if 'inference_cache' not in st.session_state:
             st.session_state.inference_cache = {}
             
        def get_cached_score(classifier, title, lyrics, labels, multi_label=True):
            if not lyrics: return None
            cache_key = f"{title}_{'_'.join(labels)}_{multi_label}"
            if cache_key in st.session_state.inference_cache:
                return st.session_state.inference_cache[cache_key]
            res = categorize_lyrics(classifier, lyrics, labels, multi_label)
            st.session_state.inference_cache[cache_key] = res
            return res
             
        if st.button("Find Similar Songs") or st.session_state.get('trigger_generation'):
            st.session_state.trigger_generation = False
            if len(selected_seeds) < 5:
                st.error("Please select at least 5 songs.")
            elif not custom_genre_name:
                st.error("Please provide a custom genre name.")
            else:
                st.session_state.current_genre = custom_genre_name
                seed_song_objs = [s for s in st.session_state.song_list if f"{s['title']} - {s['artist']}" in selected_seeds]
                remaining_songs = [s for s in st.session_state.song_list if f"{s['title']} - {s['artist']}" not in selected_seeds]
                
                if not remaining_songs:
                    st.warning("Add more songs to your list to get suggestions.")
                else:
                    # 1. EXPLICIT FILTER LOGIC (Soft Penalty)
                    explicit_words = ['fuck', 'shit', 'bitch', 'ass', 'nigga', 'nigger', 'cunt', 'dick', 'pussy', 'motherfucker']
                    explicit_count = sum(1 for s in seed_song_objs if s.get('explicit', False))
                    clean_count = len(seed_song_objs) - explicit_count
                    
                    apply_explicit_penalty = False
                    st.markdown("### Algorithmic Insights")
                    if clean_count >= 4:
                        apply_explicit_penalty = True
                        st.info("⚠️ **Explicit Soft-Filter:** 4+ seed songs are clean. Explicit candidate songs will be penalized in scoring.")
                    elif clean_count == 3:
                        explicit_songs = [s for s in seed_song_objs if s.get('explicit', False)]
                        total_explicit_words = 0
                        for es in explicit_songs:
                            if es.get('lyrics'):
                                l = es['lyrics'].lower()
                                total_explicit_words += sum(l.count(ew) for ew in explicit_words)
                        if total_explicit_words < 10:
                            apply_explicit_penalty = True
                            st.info(f"⚠️ **Explicit Soft-Filter:** Only {explicit_count} explicit seeds with very low profanity frequency ({total_explicit_words} hits). Explicit candidates penalized.")
                        else:
                            st.info(f"✅ **Explicit Allowed:** {explicit_count} explicit seeds, but high profanity frequency ({total_explicit_words} hits).")
                    else:
                        st.info("✅ **Explicit Allowed:** Majority of seed tracks are highly explicit.")

                    # 2. OVERARCHING GENRE DETECTION
                    from collections import Counter
                    
                    with st.spinner("Analyzing seed song semantics to identify the overarching baseline..."):
                        tag_counts = {}
                        for s in seed_song_objs:
                            tags = s.get('genius_tags', [])
                            for tag in tags[:2]:
                                tag_counts[tag] = tag_counts.get(tag, 0) + 1
                        
                        if tag_counts:
                            if "R&B" in tag_counts and "Pop" in tag_counts and tag_counts["R&B"] == tag_counts["Pop"]:
                                tag_counts["R&B"] += 0.1
                                
                            overarching_genre = max(tag_counts, key=tag_counts.get)
                        else:
                            # Fallback to semantic analysis if no tags are present
                            MAJOR_GENRES = ["Pop", "Rap", "R&B", "Korean Pop", "Japanese", "Alternative Rock", "Electronic", "Jazz", "Hip Hop"]
                            
                            genre_scores = {g: 0.0 for g in MAJOR_GENRES}
                            valid_analyses = 0
                            
                            for s in seed_song_objs:
                                tags_list = s.get('genius_tags', [])
                                analyze_text = f"{s.get('lyrics', '')}\n\nGenius Tags: {', '.join(tags_list)}" if tags_list else s.get('lyrics', '')
                                res = categorize_lyrics(classifier, analyze_text, MAJOR_GENRES, multi_label=True)
                                if res and 'scores' in res:
                                    valid_analyses += 1
                                    for lbl, score in zip(res['labels'], res['scores']):
                                        genre_scores[lbl] += score
                                        
                            if valid_analyses > 0:
                                # Apply explicit modifiers to correct BART hallucinations
                                if "Electronic" in genre_scores:
                                    genre_scores["Electronic"] *= 0.3 # Heavy penalty for zero-shot hallucinations on repetitive vocals
                                if "R&B" in genre_scores:
                                    genre_scores["R&B"] *= 1.7 # Huge modifier to strongly prioritize R&B contexts over generic Pop/Electronic
                                    
                                overarching_genre = max(genre_scores, key=genre_scores.get)
                            else:
                                overarching_genre = custom_genre_name
                    
                    st.success(f"🎯 **Overarching Base Context:** {overarching_genre}")

                    # 3. FEEDBACK INTEGRATION & SCORING
                    user_fb = db.get_feedback_for_genre(st.session_state.user, custom_genre_name)
                    
                    with st.spinner("Calculating custom dynamic threshold..."):
                        seed_scores = []
                        for s in seed_song_objs:
                            tags_list = s.get('genius_tags', [])
                            analyze_text = f"{s.get('lyrics', '')}\n\nGenius Tags: {', '.join(tags_list)}" if tags_list else s.get('lyrics', '')
                            res = get_cached_score(classifier, s['title'], analyze_text, [custom_genre_name, overarching_genre], multi_label=True)
                            if res and 'scores' in res: 
                                seed_scores.append(max(res['scores']))
                                
                        # Use a tighter minimum threshold to reject unconfident answers
                        threshold = max(0.55, min(seed_scores) * 0.85) if seed_scores else 0.55
                    
                    suggestions = []
                    status_text = st.empty()
                    prog_bar = st.progress(0)
                    for i, song in enumerate(remaining_songs):
                        status_text.text(f"Evaluating {song['title']} by {song['artist']}...")
                        fb_key = f"{song['title']} - {song['artist']}"
                        fb_rating = user_fb.get(fb_key)
                        
                        # Tune out low ratings completely
                        if fb_rating is not None and fb_rating <= 2:
                            prog_bar.progress((i + 1) / len(remaining_songs))
                            continue 
                        
                        tags_list = song.get('genius_tags', [])
                        analyze_text = f"{song.get('lyrics', '')}\n\nGenius Tags: {', '.join(tags_list)}" if tags_list else song.get('lyrics', '')
                        res = get_cached_score(classifier, song['title'], analyze_text, [custom_genre_name, overarching_genre], multi_label=True)
                        if res:
                            score = max(res['scores'])
                            
                            # Soft-Penalty for Explicit tracks if filter active
                            if apply_explicit_penalty and song.get('explicit', False):
                                score -= 0.15
                                
                            # Boost high ratings slightly as dynamic reinforcement
                            if fb_rating is not None and fb_rating >= 4:
                                score += 0.15 
                                
                            # Heavy Tag penalty & Reward based on overarching genre matching top 2 tags
                            c_tags = [t.lower() for t in song.get('genius_tags', [])[:2]]
                            if c_tags:
                                if overarching_genre.lower() not in c_tags:
                                    score -= 0.35
                                else:
                                    score += 0.30

                            if score >= threshold:
                                suggestions.append({
                                    "song": song,
                                    "raw_score": score
                                })
                        prog_bar.progress((i + 1) / len(remaining_songs))
                    
                    status_text.text("Finished Custom Playlist Generations!")
                    
                    if suggestions:
                        suggestions = sorted(suggestions, key=lambda x: x['raw_score'], reverse=True)
                        st.session_state.current_suggestions = suggestions
                    else:
                        st.info("No strong matches found.")
                        st.session_state.current_suggestions = []

        if st.session_state.current_suggestions:
            st.divider()
            st.subheader(f"Matches for '{st.session_state.current_genre}'")
            st.markdown("Review the suggestions and rate them to help train the AI! Checked songs will be added to your new playlist.")
            
            approved_uris = []
            feedback_payload = []
            
            seed_songs = [s for s in st.session_state.song_list if f"{s['title']} - {s['artist']}" in selected_seeds]
            approved_uris.extend([s['spotify_uri'] for s in seed_songs if s.get('spotify_uri')])
            
            for item in st.session_state.current_suggestions:
                song = item['song']
                conf = f"{item['raw_score']:>4.0%}"
                
                col_clk, col_rate = st.columns([3, 1])
                with col_clk:
                    is_checked = st.checkbox(f"**{song['title']}** by {song['artist']} - (Confidence: {conf})", value=True, key=f"chk_{song['title']}")
                with col_rate:
                    if is_checked:
                        star_rating = st.slider("★ Rating", min_value=1, max_value=5, value=5, key=f"rate_{song['title']}")
                    else:
                        star_rating = 0
                        st.markdown("<p style='color:gray'>Unchecked (0 Stars)</p>", unsafe_allow_html=True)
                
                feedback_payload.append({
                    "title": song['title'],
                    "artist": song['artist'],
                    "rating": star_rating,
                    "score": item['raw_score']
                })
                
                if is_checked and song.get('spotify_uri'):
                        approved_uris.append(song['spotify_uri'])
            
            col_act1, col_act2, col_act3 = st.columns(3)
            with col_act1:
                if st.button("Save Feedback Data"):
                    for fd in feedback_payload:
                        db.save_feedback(st.session_state.user, fd['title'], fd['artist'], st.session_state.current_genre, fd['rating'], fd['score'])
                    st.success("Feedback ratings saved to database!")
            with col_act2:
                if st.button("Create Spotify Playlist", type="primary"):
                    if not st.session_state.spotify_token_info:
                        st.error("Please connect your Spotify account in the sidebar first!")
                    else:
                        if len(approved_uris) == 0:
                            st.warning("No tracks selected or no Spotify URIs found for selected tracks.")
                        else:
                            try:
                                with st.spinner("Creating Playlist..."):
                                    pl_url = create_spotify_playlist(st.session_state.spotify_token_info, st.session_state.current_genre, approved_uris)
                                st.success("Playlist Created Successfully!")
                                st.markdown(f"**[Click here to open it in Spotify]({pl_url})**")
                            except APIError as e:
                                st.error(str(e))
                                if "expired" in str(e).lower() or "token" in str(e).lower():
                                    st.session_state.spotify_token_info = None
                                    st.error("Spotify token expired. Please reconnect in the sidebar.")
            with col_act3:
                if st.button("Refresh Suggestions (Tune)"):
                    st.session_state.inference_cache = {}
                    st.session_state.trigger_generation = True
                    st.rerun()
                if st.button("Clear Suggestions"):
                    st.session_state.current_suggestions = []
                    st.session_state.inference_cache = {}
                    st.rerun()

