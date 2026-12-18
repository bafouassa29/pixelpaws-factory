import os
import json
import time
import urllib.parse
import requests
from datetime import datetime, timezone

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
ZAZZLE_ID = os.environ.get("ZAZZLE_ID", "").strip()
REPO_OWNER = os.environ.get("GITHUB_REPOSITORY_OWNER", "").strip()
REPO_NAME = os.environ.get("GITHUB_REPOSITORY", "").split("/")[-1].strip()

# ضع هنا رقم قالب الكوب (18 خانة) عندما تصنعه من الحاسوب لاحقاً
ZAZZLE_TEMPLATE_ID = "256000000000000000"
TEMPLATE_PARAM_NAME = "art"

def generate_idea():
    prompt = """
    You are a creative director for 'PixelPawsGear', a print-on-demand store selling retro 8-bit pixel art & geek humor gifts for pet lovers and programmers.
    Generate 1 unique, funny, highly visual design concept (e.g. a pixelated cat or dachshund dog wearing nerd glasses debugging code, drinking coffee near a retro 80s PC, etc.).
    No text inside the image! Pure visual pixel art illustration on a clean solid background.
    Return ONLY valid JSON with these exact keys:
    {
      "image_prompt": "detailed English prompt for 8-bit retro pixel art illustration, centered composition, vibrant colors, clean solid background, no text",
      "title": "catchy short English product title (max 60 chars)",
      "tweet_text": "engaging funny English tweet for Tech/Pet Twitter with 3 relevant hashtags (max 200 chars)"
    }
    """
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json"}
    }

    # تجربة النماذج المتاحة بالترتيب لضمان عدم ظهور خطأ 404 أبداً
    models_to_try = [
        ("v1beta", "gemini-2.5-flash"),
        ("v1beta", "gemini-2.0-flash"),
        ("v1beta", "gemini-1.5-flash-latest"),
        ("v1", "gemini-1.5-flash"),
    ]

    last_error = None
    for version, model_name in models_to_try:
        url = f"https://generativelanguage.googleapis.com/{version}/models/{model_name}:generateContent?key={GEMINI_API_KEY}"
        try:
            resp = requests.post(url, json=payload, timeout=30)
            if resp.status_code == 404:
                print(f"Model {model_name} ({version}) returned 404, trying next...")
                continue
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            print(f"Success using model: {model_name}")
            return json.loads(text)
        except Exception as e:
            last_error = e
            print(f"Attempt with {model_name} failed: {e}")

    raise RuntimeError(f"All Gemini models failed. Last error: {last_error}")

def generate_and_save_image(image_prompt, filename):
    encoded_prompt = urllib.parse.quote(image_prompt)
    image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&nologo=true&seed={int(time.time())}"
    
    resp = requests.get(image_url, timeout=90)
    resp.raise_for_status()
    os.makedirs("designs", exist_ok=True)
    filepath = os.path.join("designs", filename)
    with open(filepath, "wb") as f:
        f.write(resp.content)
        
    return f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/main/designs/{filename}"

def build_zazzle_link(raw_image_url):
    encoded_img = urllib.parse.quote(raw_image_url, safe="")
    return f"https://www.zazzle.com/api/create/at-{ZAZZLE_ID}?rf={ZAZZLE_ID}&ax=Linkover&pd={ZAZZLE_TEMPLATE_ID}&fwd=ProductPage&ed=true&t_{TEMPLATE_PARAM_NAME}_iid={encoded_img}"

def main():
    print("1. Generating creative concept with Gemini...")
    idea = generate_idea()
    print("Concept:", idea["title"])

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"design_{timestamp}.png"

    print("2. Generating and saving pixel art image...")
    raw_image_url = generate_and_save_image(idea["image_prompt"], filename)
    print("Image hosted at:", raw_image_url)

    zazzle_link = build_zazzle_link(raw_image_url)

    output = {
        "created_at": timestamp,
        "title": idea["title"],
        "tweet_text": idea["tweet_text"],
        "image_url": raw_image_url,
        "zazzle_product_link": zazzle_link
    }

    with open("latest_product.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print("3. Success! Product data saved to latest_product.json")

if __name__ == "__main__":
    main()
