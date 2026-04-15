import urllib.request, re

url = 'https://genius.com/Bobby-v-slow-down-lyrics'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
html = urllib.request.urlopen(req).read().decode('utf-8')
tags = re.findall(r'href="/tags/([^"]+)"', html)
print("EXTRACTED:", tags)
