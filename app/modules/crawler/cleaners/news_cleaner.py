import re 
from app.modules.crawler.utils.text_utils import remove_duplicate_lines

REMOVE_AFTER_MARKERS = [
    "Related News", 
    "Tranding News",
    "Trending Links",
    "Most POPULAR0",
    "Don't Miss",
    "Follow us on", 
    "About us", 
    "Privacy Policy", 
    "Terms & Conditions",
    "Advertisement", 
    "Sponsored", 
    "Read Next Story",

    "Also Watch", 
    "Read This",
    "IN THIS STORY",
    "Follow Us On:",
    "PUBLICATIONS",
    "TELEVISION",
    "EVENTS", 
    "RADIO", 
    "GAMING",
    "USEFUL LINKS", 
    "Trending News", 
]


SOCIAL_LINES = [
    "share",
    "Twitter", 
    "Facebook", 
    "WhatsApp", 
    "Reddit", 
    "Email", 
]



# REMOVE BAD_WORDS 
BAD_WORDS = [
    "sponsored",
    "sponsored links",
    "taboola",
]


def keep_from_title(text):
    match = re.search(r'^#\s+.+$', text, re.MULTILINE)

    if match:
        return text[match.start():]

    return text



def remove_junk_sections(text):
    for marker in REMOVE_AFTER_MARKERS:
        idx = text.find(marker)

        if idx != -1:
            return text[:idx]
    return text 




def clean_markdown(text):

    if not text:
        return ""
    
    text = re.sub(r'\[\]\([^)]+\)', '', text)
    text = keep_from_title(text)

    text = re.sub(r'!\[.*?\]\(/.*?\)', '', text)
    text = re.sub(r'!\[.*?\]\(.*?\)', '', text)
    text = re.sub(r'https?://\S+\.(png|jpg|jpeg|webp|svg)', '', text, flags=re.IGNORECASE)

    text = remove_duplicate_lines(text)
    text = remove_junk_sections(text)

    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)',r'\1', text)
    text = re.sub(r'\n{3,}', '\n\n', text)


    # SOCIAL_LINKS_REMOVAL
    filtered = []
    for line in text.split("\n"):
        line = line.strip()
        if line.lower() in [x.lower() for x in SOCIAL_LINES]:
            continue
        filtered.append(line)
    text = "\n".join(filtered)


    # REMOVE BAD_WORDS 
    # STILL I GET FILTER IT 
    filtered = []
    for line in text.split("\n"):
        if any(word in line.lower() for word in BAD_WORDS):
            continue
        filtered.append(line)
    text = "\n".join(filtered)


    # Remove navigation menu
    title_match = re.search(r'#\s+(.+)', text)

    return text.strip()
