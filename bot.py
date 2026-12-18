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

def get_available_gemini_model():
    """الاستعلام مباشرة من جوجل عن النماذج المتاحة فعلياً لهذا المفتاح"""
    for ver in ["v1beta", "v1"]:
        list_url = f"https://generativelanguage.googleapis.com/{ver}/models?key={GEMINI_API_KEY}"
        try:
            r = requests.get(list_url, timeout=15)
            if r.status_code == 200:
                models = r.json().get("models", [])
                for m in models:
                    name = m.get("name", "") # e.g., models/gemini-2.5-flash
                    methods = m.get("supportedGenerationMethods", [])
                    if "generateContent" in methods and "flash" in name.lower():
                        print(f"Found valid model: {ver}/{name}")
                        return ver, name
                # إذا لم نجد flash نأخذ أي نموذج يدعم generateContent
                for m in models:
                    name = m.get("name", "")
                    methods = m.get("supportedGenerationMethods", [])
                    if "generateContent" in methods:
                        print(f"Found valid fallback model: {ver}/{name}")
                        return ver, name
            else:
                print(f"List models ({ver}) failed with status {r.status_code}: {r.text}")
        except Exception as e:
            print(f"Error checking {ver}: {e}")
    return None, None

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
        "contents": [{"parts": [{"text": prompt}]}]
    }

    ver, model_full_name = get_available_gemini_model()
    if ver and model_full_name:
        url = f"https://generativelanguage.googleapis.com/{ver}/{model_full_name}:generateContent?key={GEMINI_API_KEY}"
        resp = requests.post(url, json=payload, timeout=30)
        if resp.status_code == 200:
            data = resp.json()
            raw_text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            # تنظيف علامات الماركداون إن وجدت
            if raw_text.startswith("```"):
                raw_text = raw_text.split("```")[1]
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:]
            return json.loads(raw_text.strip())
        else:
            print(f"Gemini generation failed ({resp.status_code}): {resp.text}")

    # خطة بديلة ذكية مجانية تماماً بدون مفتاح إذا رفضت جوجل المفتاح الحالي
    print("Switching to backup free AI text generator...")
    seed = int(time.time())
    backup_url = f"https://text.pollinations.ai/{urllib.parse.quote(prompt)}?seed={seed}&json=true"
    resp = requests.get(backup_url, timeout=45)
    resp.raise_for_status()
    raw_text = resp.text.strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.split("```")[1]
        if raw_text.startswith("json"):
            raw_text = raw_text[4:]
    return json.loads(raw_text.strip())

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
    print("1. Generating creative concept...")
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
