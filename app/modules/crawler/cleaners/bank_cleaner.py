import re 
from app.modules.crawler.utils.text_utils import remove_duplicate_lines



FORM_KEYWORDS = [
    "Registered Email ID",
    "Registered Mobile Number",
    "Select Title",
    "Nominee Name",
    "Date of Birth of Nominee",
    "Relationship with primary card holder",
    "Card Holder's Name",
]


# -----------------------------
# EXTRA CLEANING HELPERS
# -----------------------------
FOOTER_MARKERS = [
    "ICICI Bank Country Websites",
    "Discover ICICI",
    "Online Security",
    "Ways to Bank",
    "ICICI Group Websites",
    "Locate us in India",
    "Feedback",
    "Important Notice",
    "Install ICICI Bank’s iMobile app",
    "© ICICI Bank"
]

COOKIE_MARKERS = [
    "To enhance your experience",
    "Your cookie settings",
    "Performance and Statistical",
    "Targeting cookies"
]


def remove_footer(text):
    for marker in FOOTER_MARKERS:
        idx = text.find(marker)
        if idx != -1:
            return text[:idx]
    return text


def remove_cookie_section(text):
    for marker in COOKIE_MARKERS:
        idx = text.find(marker)
        if idx != -1:
            return text[:idx]
    return text



def clean_markdown(text):

    if not text:
        return ""
    
    text = re.sub(r'!\[.*?\]\(/.*?\)', '', text)
    text = re.sub(r'!\[.*?\]\(.*?\)', '', text)

    text = re.sub(r'https?://\S+\.(png|jpg|jpeg|webp|svg)', '', text, flags=re.IGNORECASE)

    text = remove_duplicate_lines(text)
    lines = text.split('\n')
    cleaned_lines = []

    found_main_title = False

    for line in lines:
        stripped = line.strip()
        
        if stripped.startswith("#"):
            found_main_title = True
            
        if not found_main_title:
            continue

        menu_keywords = ["Personal", "NRI", "Business", "Accounts", "Deposits", "Payments", "Loans", "Cards", "Investments", "Insurance"]
        
        if stripped.lower().strip() in [x.lower() for x in menu_keywords]:
            continue
            
        if stripped.startswith("* ") and len(stripped) < 40:
            continue
            
        if any(x in stripped.lower() for x in ["megamenu", "banner", "logo", "phone-icon"]):
            continue

        if any(x.lower() in stripped.lower() for x in FORM_KEYWORDS):
            continue

        clean_line = re.sub(r"(Apply now|Apply|Invest now|Know more|View all|PAY NOW|SAVE|PROCEED|Login|Open FD|Read now|DETAILS|Details|Locate Branch|Visit Branch|Open Account|Close More Info)", "", stripped, flags=re.IGNORECASE)

        if len(clean_line.strip()) > 10:
            cleaned_lines.append(clean_line.strip())

    text = "\n\n".join(cleaned_lines)

    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
    text = remove_footer(text)
    text = remove_cookie_section(text)
    # text = remove_duplicate_lines(text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

