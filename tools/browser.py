import urllib.parse
import webbrowser

def open_site(name: str):
    sites = {
        "google": "https://www.google.com",
        "youtube": "https://www.youtube.com",
        "github": "https://github.com",
        "instagram": "https://www.instagram.com",
        "facebook": "https://www.facebook.com",
        "whatsapp": "https://web.whatsapp.com",
        "discord": "https://discord.com"
    }
    url = sites.get(name.lower())
    if url:
        webbrowser.open(url)
        return f"Opening {name}."
    return "I don't know that website."

def search_google(query: str):
    url = "https://www.google.com/search?q=" + urllib.parse.quote_plus(query)
    webbrowser.open(url)
    return f"Searching Google for {query}."
