import re 
from urllib.parse import urlparse

def get_safe_filename(url):
    parsed = urlparse(url)
    
    file_name = parsed.path.strip("/").replace("/", "_")
    if not file_name:
        file_name = "homepage"  
    
    file_name = re.sub(r'[<>:"/\\|?*]', "_", file_name)
    return file_name + ".md"