import sqlite3, json
from transformers import pipeline

conn = sqlite3.connect('app_data.db')
c = conn.cursor()
c.execute('SELECT song_list_json FROM users LIMIT 1')
data = json.loads(c.fetchall()[0][0])

classifier = pipeline('zero-shot-classification', model='facebook/bart-large-mnli')
from model_utils import categorize_lyrics

MAJOR_GENRES = ["Pop", "Rap", "R&B / Soul", "Korean Pop", "Japanese", "Alternative Rock", "Electronic", "Jazz", "Hip Hop"]

genre_scores = {g: 0.0 for g in MAJOR_GENRES}

for s in data[:5]:
    lyrics = s.get('lyrics', '')
    res = categorize_lyrics(classifier, lyrics, MAJOR_GENRES, multi_label=True)
    if res:
        print(f"Song: {s.get('title')}")
        print([(l, round(sc, 3)) for l, sc in zip(res['labels'], res['scores'])])
        for lbl, score in zip(res['labels'], res['scores']):
            genre_scores[lbl] += score

print("TOTALS:")
for k, v in genre_scores.items():
    print(f"{k}: {v:.3f}")
print("Winner:", max(genre_scores, key=genre_scores.get))
