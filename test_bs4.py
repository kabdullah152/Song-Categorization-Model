import requests
from bs4 import BeautifulSoup

url = 'https://genius.com/Ginuwine-so-anxious-lyrics'
headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
response = requests.get(url, headers=headers)
print("Status:", response.status_code)

if response.status_code == 200:
    soup = BeautifulSoup(response.text, 'html.parser')
    tags = []
    # Genius tags usually look like <a href="/tags/r-b" ...>R&B</a>
    for a in soup.find_all('a', href=True):
        if '/tags/' in a['href']:
            tags.append(a.text.strip())
            
    # filter out empty strings and duplicates
    unique_tags = list(dict.fromkeys([t for t in tags if t]))
    print("Found Tags:", unique_tags)
