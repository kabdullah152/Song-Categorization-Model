import re
import streamlit as st
from transformers import pipeline

@st.cache_resource(show_spinner=False)
def load_zero_shot_classifier():
    """
    Load the Hugging Face Zero-Shot Classification model.
    Using @st.cache_resource so it's only loaded once across Streamlit sessions.
    """
    # facebook/bart-large-mnli is a large model, it might take a moment to load
    classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")
    return classifier

def categorize_lyrics(classifier, lyrics, candidate_labels, multi_label=False):
    """
    Categorize lyrics into one or more candidate labels.
    """
    if not lyrics:
        return None
    
    tags_str = ""
    if "\n\nGenius Tags:" in lyrics:
        parts = lyrics.split("\n\nGenius Tags:")
        text_content = parts[0]
        tags_str = "Genius Tags:" + parts[1]
    else:
        text_content = lyrics

    # Try to extract the chorus first
    text_to_analyze = text_content
    match = re.search(r'\[Chorus.*?\](.*?)(?=\n\[|$)', text_content, re.IGNORECASE | re.DOTALL)
    if match:
        chorus = match.group(1).strip()
        if chorus:
            text_to_analyze = chorus
            
    # Truncate roughly to first 800 chars to avoid exceeding context window
    truncated_lyrics = text_to_analyze[:800] 
    
    # Reinject tags at the top so the model explicitly considers them 
    final_text = f"{tags_str}\n\n{truncated_lyrics}" if tags_str else truncated_lyrics
    
    result = classifier(
        final_text, 
        candidate_labels, 
        multi_label=multi_label, 
        hypothesis_template="The musical genre and categorization of this track is {}."
    )
    return result
