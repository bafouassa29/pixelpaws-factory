import os
import json
import time
import random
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

CURATED_CONCEPTS = [
    {
        "image_prompt": "cute 8-bit retro pixel art ginger cat wearing big black nerd glasses sitting in front of a vintage 1980s beige computer with green code on screen and a steaming coffee mug, clean solid dark navy background, centered vector pixel illustration, vibrant colors, no text",
        "title": "Retro 8-Bit Coding Cat Programmer Mug",
        "tweet_text": "Debugging at 2 AM with the only senior engineer who never judges your code. 🐱💻☕ #CodingLife #PixelArt #CatLovers"
    },
    {
        "image_prompt": "adorable 8-bit pixel art dachshund sausage dog wearing retro cyber visor glasses typing on a mechanical keyboard next to floppy disks and a tiny houseplant, clean solid pastel teal background, crisp retro game art style, centered composition, no text",
        "title": "8-Bit Pixel Dachshund Tech Geek Mug",
        "tweet_text": "Long dog, short deadlines. Meet the ultimate remote work companion! 🌭🐶⌨️ #Dachshund #TechHumor #8BitArt"
    }
]

def generate_idea():
    prompt = (
        "You are a creative director for PixelPawsGear, a print-on-demand store selling retro 8-bit pixel art "
        "and geek humor gifts for pet lovers and programmers. Generate 1 unique, funny, highly visual design concept "
        "(e.g. a pixelated cat or dachshund dog wearing nerd glasses debugging code near a retro 80s PC). "
        "No text inside the image. Return ONLY valid JSON with exact keys: image_prompt, title, tweet_text."
    )

    # 1. استدعاء Gemini باستخدام Header x-goog-api-key (يدعم مفاتيح aq. الجديدة و AIza القديمة معاً)
    if GEMINI_API_KEY:
        for model in ["gemini-2.5-flash", "gemini-2.0-flash"]:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
                headers = {
                    "Content-Type": "application/json",
                    "x-goog-api-key": GEMINI_API_KEY
                }
                payload = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json"}
                }
                resp = requests.post(url, headers=headers, json=payload, timeout=25)
                if resp.status_code == 200:
                    raw_text = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                    if raw_text.startswith("```"):
                        raw_text = raw_text.split("```")[1].lstrip("json").strip()
                    print(f"Success! Generated unique concept using Gemini ({model}).")
                    return json.loads(raw_text)
                else:
                    print(f"Gemini ({model}) status {resp.status_code}: {resp.text[:150]}")
            except Exception as e:
                print(f"Gemini ({model}) exception: {e}")

    # 2. خطة بديلة مجانية مفتوحة
    try:
        seed = int(time.time())
        backup_url = f"https://text.pollinations.ai/{urllib.parse.quote(prompt)}?seed={seed}"
        resp = requests.get(backup_url, timeout=30)
        if resp.status_code == 200:
            raw_text = resp.text.strip()
            start = raw_text.find("{")
            end = raw_text.rfind("}")
            if start != -1 and end != -1:
                parsed = json.loads(raw_text[start:end+1])
                if all(k in parsed for k in ("image_prompt", "title", "tweet_text")):
                    print("Generated concept via free Pollinations Text AI.")
                    return parsed
    except Exception as e:
        print(f"Backup note: {e}")

    print("Using curated PixelPawsGear concept...")
    return random.choice(CURATED_CONCEPTS)

def generate_and_save_image(image_prompt, filename):
    encoded_prompt = urllib.parse.quote(image_prompt)
    seed = int(time.time())
    image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&nologo=true&seed={seed}"

    for attempt in range(3):
        try:
            resp = requests.get(image_url, timeout=90)
            if resp.status_code == 200 and len(resp.content) > 5000:
                os.makedirs("designs", exist_ok=True)
                filepath = os.path.join("designs", filename)
                with open(filepath, "wb") as f:
                    f.write(resp.content)
                return f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/main/designs/{filename}"
            print(f"Image attempt {attempt+1} status: {resp.status_code}, retrying...")
        except Exception as e:
            print(f"Image attempt {attempt+1} error: {e}")
        time.sleep(5)

    raise RuntimeError("Could not download generated image after 3 attempts.")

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
