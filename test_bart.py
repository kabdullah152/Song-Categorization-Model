from transformers import pipeline
classifier = pipeline('zero-shot-classification', model='facebook/bart-large-mnli')

text = "Slow down, I just wanna get to know you, But don't turn around, 'cause that would be the end"
from model_utils import categorize_lyrics

labels_slash = ['Pop', 'Rap', 'R&B / Soul', 'Electronic']
print("Testing traditional:")
print(categorize_lyrics(classifier, text, labels_slash, multi_label=True))

labels_rhythmandblues = ['Pop', 'Rap', 'R&B', 'Electronic', 'Rhythm and Blues', 'Soul']
print("Testing expansions:")
print(categorize_lyrics(classifier, text, labels_rhythmandblues, multi_label=True))

