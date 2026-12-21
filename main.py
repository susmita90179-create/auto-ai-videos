import os
import glob
import time
import random
import asyncio
import requests
import numpy as np
import edge_tts
from gtts import gTTS
from google import genai
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import (
    VideoFileClip,
    AudioFileClip,
    ImageClip,
    CompositeVideoClip,
    concatenate_videoclips,
)

# GitHub Secrets
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
FB_PAGE_ID = os.environ.get("FB_PAGE_ID")
FB_ACCESS_TOKEN = os.environ.get("FB_ACCESS_TOKEN")

CLIPS_DIR = "clips"
AUDIO_FILE = "voiceover.mp3"
OUTPUT_VIDEO = "output_short.mp4"

# Domestic & International Destinations
DESTINATIONS = [
    ("Australia", "International"),
    ("Germany", "International"),
    ("USA", "International"),
    ("UK", "International"),
    ("Canada", "International"),
    ("Dubai", "International"),
    ("Singapore", "International"),
    ("France", "International"),
    ("Italy", "International"),
    ("Chennai", "Domestic"),
    ("Mumbai", "Domestic"),
    ("Delhi", "Domestic"),
    ("Bangalore", "Domestic"),
    ("Hyderabad", "Domestic"),
    ("Pune", "Domestic"),
    ("Kolkata", "Domestic"),
    ("Ahmedabad", "Domestic"),
]


def load_font(size):
    font_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for path in font_paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def create_overlay_image(destination, service_type, width=1080, height=1920):
    """ভিডিওর ওপরে VEGAH EXPRESS এবং নিচে ফোন নম্বর ও ওয়েবসাইটের ব্যানার তৈরি করে।"""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Top Banner (Brand Name & Route)
    draw.rectangle([(0, 90), (width, 300)], fill=(10, 25, 60, 210))
    font_brand = load_font(78)
    font_sub = load_font(40)

    brand_text = "VEGAH EXPRESS"
    sub_text = f"Siliguri to {destination} | {service_type} Priority"

    bbox_b = draw.textbbox((0, 0), brand_text, font=font_brand)
    bw = bbox_b[2] - bbox_b[0]
    draw.text(((width - bw) / 2, 115), brand_text, font=font_brand, fill=(255, 215, 0, 255))

    bbox_s = draw.textbbox((0, 0), sub_text, font=font_sub)
    sw = bbox_s[2] - bbox_s[0]
    draw.text(((width - sw) / 2, 220), sub_text, font=font_sub, fill=(255, 255, 255, 255))

    # Bottom Banner (Phone Number & Website - Reels UI-এর একটু ওপরে)
    draw.rectangle([(40, 1480), (width - 40, 1710)], fill=(10, 25, 60, 220))
    font_cta = load_font(42)
    font_phone = load_font(62)
    font_web = load_font(38)

    cta_text = "Free Pickup | Safe Packing | Bulk Priority"
    phone_text = "Call / WhatsApp: 9144515974"
    web_text = "Visit: www.vegahex.info"

    bbox_c = draw.textbbox((0, 0), cta_text, font=font_cta)
    cw = bbox_c[2] - bbox_c[0]
    draw.text(((width - cw) / 2, 1500), cta_text, font=font_cta, fill=(200, 230, 255, 255))

    bbox_p = draw.textbbox((0, 0), phone_text, font=font_phone)
    pw = bbox_p[2] - bbox_p[0]
    draw.text(((width - pw) / 2, 1565), phone_text, font=font_phone, fill=(255, 215, 0, 255))

    bbox_w = draw.textbbox((0, 0), web_text, font=font_web)
    ww = bbox_w[2] - bbox_w[0]
    draw.text(((width - ww) / 2, 1645), web_text, font=font_web, fill=(255, 255, 255, 255))

    return np.array(img)


def generate_script(destination, service_type):
    """নির্বাচিত ডেস্টিনেশন অনুযায়ী Hindi voiceover script বানায়।"""
    prompt = (
        f"Write a short, energetic, professional 25-second Hindi promotional voiceover script "
        f"(around 45 to 55 words) for 'Vegah Express' courier in Siliguri sending bulk parcels "
        f"from Siliguri to {destination} ({service_type} Priority Courier Service). "
        f"Mention free doorstep pickup, safe packing, fast priority delivery, and call or WhatsApp 9144515974. "
        f"Do NOT include stage directions, brackets, emojis, hashtags, or speaker labels. "
        f"Output ONLY the spoken Hindi text in Devanagari script."
    )

    fallback_script = (
        f"सिलीगुड़ी से {destination} के लिए बल्क पार्सल भेजना हो, तो चुनिए वेगाह एक्सप्रेस की फास्ट प्रायोरिटी सर्विस। "
        f"फ्री डोरस्टेप पिकअप, सुरक्षित पैकिंग और तेज़ डिलीवरी के साथ आपका हर शिपमेंट रहता है बिल्कुल सेफ। "
        f"आज ही कॉल या व्हाट्सएप करें 9144515974 पर, या विज़िट करें vegahex.info!"
    )

    if not GEMINI_API_KEY:
        print("GEMINI_API_KEY nei, fallback script use hochhe.")
        return fallback_script

    client = genai.Client(api_key=GEMINI_API_KEY)
    models = ["gemini-2.5-flash", "gemini-2.0-flash"]

    for model_name in models:
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                text = response.text.strip().replace("*", "").replace("#", "")
                if text:
                    print(f"Script generated ({model_name}): {text}")
                    return text
            except Exception as e:
                print(f"Gemini error ({model_name}, attempt {attempt + 1}): {e}")
                time.sleep(5 * (attempt + 1))

    print("Gemini fail koreche, fallback script use hochhe.")
    return fallback_script


async def generate_voice(text, output_file=AUDIO_FILE):
    """Edge-TTS দিয়ে ভয়েস বানায় (৩ বার রিট্রাই), ফেল করলে gTTS ব্যাকআপ নেয়।"""
    voices = ["hi-IN-MadhurNeural", "hi-IN-SwaraNeural"]
    chosen_voice = random.choice(voices)

    for attempt in range(3):
        try:
            communicate = edge_tts.Communicate(text, chosen_voice, rate="+5%")
            await communicate.save(output_file)
            if os.path.exists(output_file) and os.path.getsize(output_file) > 1000:
                print(f"Voiceover ready (Edge-TTS: {chosen_voice})")
                return
        except Exception as e:
            print(f"Edge-TTS error (attempt {attempt + 1}): {e}")
            await asyncio.sleep(3 * (attempt + 1))

    print("Edge-TTS fail koreche, backup gTTS use hochhe...")
    tts = gTTS(text=text, lang="hi", slow=False)
    tts.save(output_file)
    print("Voiceover ready (gTTS backup)")


def select_local_clips():
    """clips/ ফোল্ডার থেকে স্টোরি অর্ডারে ৬টি আলাদা ক্লিপ নেয়।"""
    all_clips = glob.glob(os.path.join(CLIPS_DIR, "*.mp4"))
    if not all_clips:
        raise FileNotFoundError(f"'{CLIPS_DIR}' folder-e kono .mp4 video pawa jayni!")

    categories = ["pack_", "pickup_", "warehouse_", "flight_", "delivery_", "bulk_"]
    selected = []
    used = set()

    for prefix in categories:
        matches = [
            c for c in all_clips
            if os.path.basename(c).lower().startswith(prefix) and c not in used
        ]
        if matches:
            pick = random.choice(matches)
            selected.append(pick)
            used.add(pick)

    remaining = [c for c in all_clips if c not in used]
    random.shuffle(remaining)
    while len(selected) < 6 and remaining:
        selected.append(remaining.pop())

    print("Selected clips:", [os.path.basename(c) for c in selected])
    return selected


def fit_vertical_1080x1920(clip):
    """ভিডিওকে 1080x1920 (9:16 Reels) সাইজে ক্রপ ও রিসাইজ করে।"""
    target_w, target_h = 1080, 1920
    target_ratio = target_w / target_h
    clip_ratio = clip.w / clip.h

    if clip_ratio > target_ratio:
        new_w = int(clip.h * target_ratio)
        x_center = clip.w / 2
        clip = clip.crop(x1=x_center - new_w / 2, x2=x_center + new_w / 2)
    else:
        new_h = int(clip.w / target_ratio)
        y_center = clip.h / 2
        clip = clip.crop(y1=y_center - new_h / 2, y2=y_center + new_h / 2)

    return clip.resize((target_w, target_h))


def build_video(clip_paths, destination, service_type, audio_path=AUDIO_FILE, output_path=OUTPUT_VIDEO):
    """৬টি ক্লিপ জোড়া লাগিয়ে ওপরে-নিচে ব্র্যান্ড ও ফোন নম্বর বসিয়ে ফাইনাল ভিডিও বানায়।"""
    audio = AudioFileClip(audio_path)
    total_duration = audio.duration + 0.5
    per_clip_duration = total_duration / len(clip_paths)

    processed_clips = []
    for path in clip_paths:
        clip = VideoFileClip(path).without_audio()
        if clip.duration >= per_clip_duration:
            max_start = max(0, clip.duration - per_clip_duration)
            start_t = random.uniform(0, min(max_start, 2.0))
            clip = clip.subclip(start_t, start_t + per_clip_duration)
        else:
            clip = clip.loop(duration=per_clip_duration)

        clip = fit_vertical_1080x1920(clip)
        processed_clips.append(clip)

    base_video = concatenate_videoclips(processed_clips, method="compose")
    base_video = base_video.set_duration(audio.duration)

    # Text Overlay যোগ করা
    overlay_array = create_overlay_image(destination, service_type)
    overlay_clip = ImageClip(overlay_array).set_duration(audio.duration)

    final_video = CompositeVideoClip([base_video, overlay_clip]).set_audio(audio)

    final_video.write_videofile(
        output_path,
        fps=24,
        codec="libx264",
        audio_codec="aac",
        threads=4,
        preset="veryfast",
    )

    audio.close()
    overlay_clip.close()
    base_video.close()
    final_video.close()
    for c in processed_clips:
        c.close()

    print(f"Video ready: {output_path}")


def upload_to_facebook(video_path, destination, service_type):
    """ঠিক আগের ফরম্যাটে ক্যাপশন দিয়ে VEGAH Express পেজে ভিডিও পোস্ট করে।"""
    if not FB_PAGE_ID or not FB_ACCESS_TOKEN:
        raise ValueError("FB_PAGE_ID ba FB_ACCESS_TOKEN secret set kora nei!")

    url = f"https://graph-video.facebook.com/v21.0/{FB_PAGE_ID}/videos"
    caption = (
        f"Siliguri se {destination} ke liye {service_type} Courier Service - Vegah Express!\n"
        "Free Pickup | Safe Packing | Fast Priority Delivery\n"
        "Call/WhatsApp: 9144515974\n"
        "Visit: www.vegahex.info\n"
        f"#VegahExpress #SiliguriCourier #CourierService #Siliguri #{destination}"
    )

    print("Facebook Page-e upload hochhe...")
    with open(video_path, "rb") as video_file:
        response = requests.post(
            url,
            data={
                "access_token": FB_ACCESS_TOKEN,
                "description": caption,
            },
            files={"source": video_file},
            timeout=300,
        )

    result = response.json()
    if "id" in result:
        print(f"Facebook-e successfully post hoyeche! Video ID: {result['id']}")
    else:
        raise RuntimeError(f"Facebook upload error: {result}")


def main():
    destination, service_type = random.choice(DESTINATIONS)
    print(f"Selected Route: Siliguri -> {destination} ({service_type})")

    script = generate_script(destination, service_type)
    asyncio.run(generate_voice(script))
    clips = select_local_clips()
    build_video(clips, destination, service_type)
    upload_to_facebook(OUTPUT_VIDEO, destination, service_type)


if __name__ == "__main__":
    main()
