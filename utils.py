import os
import csv
import random
from google import genai
from dotenv import load_dotenv

load_dotenv()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def get_gemini_response(prompt, image_path=None):
    """Processes text and images using Gemini 3 Flash."""
    model_id = os.getenv("GEMINI_MODEL", "gemini-3-flash")
    contents = [prompt]
    if image_path:
        with open(image_path, "rb") as f:
            image_data = f.read()
        contents.append({"mime_type": "image/png", "data": image_data})
    response = client.models.generate_content(model=model_id, contents=contents)
    return response.text.strip()


def _fix_mojibake(text):
    """Fix double-encoded UTF-8 (e.g. emojis saved as Latin-1 then re-encoded)."""
    try:
        return text.encode('latin-1').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text


def load_csv_posts():
    """
    Load Title + Content rows from data/keywords.csv.
    Returns list of dicts: [{'title': ..., 'content': ...}, ...]
    """
    csv_path = os.path.join(BASE_DIR, 'data', 'keywords.csv')
    posts = []
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                title   = _fix_mojibake((row.get('Title')   or '').strip())
                content = _fix_mojibake((row.get('Content') or '').strip())
                if title and content:
                    posts.append({'title': title, 'content': content})
        print(f"[*] Loaded {len(posts)} posts from keywords.csv.")
    except Exception as e:
        print(f"[!] Error loading keywords.csv: {e}")
    return posts


def get_random_post_caption(posts):
    """
    Pick a random row and format it as:
    Title (H1 style — all caps first line)
    blank line
    Content
    """
    if not posts:
        return "Check this out! #travel #airlines"
    post = random.choice(posts)
    # Title on first line (prominent), content below
    caption = f"{post['title']}\n\n{post['content']}"
    return caption

def get_next_entry():
    email_path = os.path.join(BASE_DIR, 'data', 'emails.txt')
    caption_path = os.path.join(BASE_DIR, 'data', 'captions.txt')
    
    try:
        with open(email_path, 'r') as f:
            email = f.readline().strip()
        with open(caption_path, 'r') as f:
            caption = f.readline().strip()
        return email, caption
    except Exception as e:
        print(f"Error reading text files: {e}")
        return None, None

def get_all_emails():
    email_path = os.path.join(BASE_DIR, 'data', 'emails.txt')
    try:
        with open(email_path, 'r') as f:
            return [line.strip() for line in f if line.strip()]
    except Exception as e:
        print(f"Error reading emails.txt: {e}")
        return []

def get_latest_image():
    upload_dir = os.path.join(BASE_DIR, 'uploads')
    valid_exts = ('.png', '.jpg', '.jpeg', '.webp') 
    
    if not os.path.exists(upload_dir):
        return None
        
    files = [f for f in os.listdir(upload_dir) if f.lower().endswith(valid_exts)]
    return os.path.join(upload_dir, files[0]) if files else None