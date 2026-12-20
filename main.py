import os
import re
import random
import asyncio
import requests
import edge_tts
from PIL import Image, ImageDraw, ImageFont
from google import genai
from moviepy.editor import (
    VideoFileClip,
    AudioFileClip,
    ImageClip,
    CompositeVideoClip,
    concatenate_videoclips,
)

INTERNATIONAL_COUNTRIES = [
    "USA", "UK", "Canada", "Australia", "Dubai (UAE)", "Singapore", "Germany"
]

INDIAN_CITIES = [
    "Kolkata", "Delhi", "Mumbai", "Bangalore", "Pune", "Chennai", "Hyderabad", "Guwahati"
]

HINDI_VOICES = [
    "hi-IN-MadhurNeural",  # Male Voice
    "hi-IN-SwaraNeural"    # Female Voice
]

def get_font(size):
    font_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]
    for path in font_paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def create_overlay_image(destination, output_file="overlay.png"):
    width, height = 1080, 1920
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # --- TOP BRANDING BANNER ---
    draw.rounded_rectangle(
        [(110, 130), (970, 310)],
        radius=30,
        fill=(15, 23, 42, 220),
        outline=(250, 204, 21, 255),
        width=6,
    )

    brand_font = get_font(66)
    sub_font = get_font(30)

    brand_text = "VEGAH EXPRESS"
    bbox = draw.textbbox((0, 0), brand_text, font=brand_font)
    tw = bbox[2] - bbox[0]
    draw.text(((width - tw) / 2, 152), brand_text, font=brand_font, fill=(250, 204, 21, 255))

    sub_text = f"SILIGURI TO {destination.upper()} COURIER"
    bbox2 = draw.textbbox((0, 0), sub_text, font=sub_font)
    tw2 = bbox2[2] - bbox2[0]
    draw.text(((width - tw2) / 2, 240), sub_text, font=sub_font, fill=(255, 255, 255, 255))

    # --- BOTTOM EYE-CATCHING PHONE NUMBER BOX ---
    draw.rounded_rectangle(
        [(80, 1350), (1000, 1640)],
        radius=35,
        fill=(220, 38, 38, 240),
        outline=(255, 255, 255, 255),
        width=7,
    )

    cta_font = get_font(34)
    phone_font = get_font(96)
    feat_font = get_font(28)

    cta_text = "CALL / WHATSAPP FOR FREE PICKUP"
    b1 = draw.textbbox((0, 0), cta_text, font=cta_font)
    draw.text(((width - (b1[2] - b1[0])) / 2, 1380), cta_text, font=cta_font, fill=(254, 240, 138, 255))

    phone_text = "9144515974"
    b2 = draw.textbbox((0, 0), phone_text, font=phone_font)
    draw.text(((width - (b2[2] - b2[0])) / 2, 1438), phone_text, font=phone_font, fill=(255, 255, 255, 255))

    feat_text = "Safe Packing  |  Fast Delivery  |  vegahex.info"
    b3 = draw.textbbox((0, 0), feat_text, font=feat_font)
    draw.text(((width - (b3[2] - b3[0])) / 2, 1572), feat_text, font=feat_font, fill=(255, 255, 255, 235))

    img.save(output_file)
    return output_file

def generate_script():
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    service_type = random.choice(["International", "Domestic"])
    if service_type == "International":
        destination = random.choice(INTERNATIONAL_COUNTRIES)
    else:
        destination = random.choice(INDIAN_CITIES)

    prompt = (
        f"सिलीगुड़ी की 'Vegah Express' कूरियर सर्विस के लिए हिंदी में एक आकर्षक 25-30 सेकंड की "
        f"शॉर्ट वीडियो स्क्रिप्ट लिखो। आज का टॉपिक: सिलीगुड़ी से {destination} के लिए {service_type} पार्सल या बल्क शिपमेंट भेजना। "
        f"स्क्रिप्ट में जरूर बताओ कि हमारे यहाँ फ्री पिकअप (Free Pickup), सेफ पैकिंग (Packing Facility), "
        f"और फास्ट प्रायोरिटी डिलीवरी की सुविधा है। "
        f"आखिर में संपर्क करने के लिए फोन नंबर 9144515974 साफ-साफ बोलो। "
        f"सिर्फ बोलने वाली लाइनें लिखो, कोई हेडिंग, स्टार या इमोजी मत दो।"
    )
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )
    return response.text.strip(), destination, service_type

async def generate_voice(text, output_file="voice.mp3"):
    chosen_voice = random.choice(HINDI_VOICES)
    print(f"Selected voice: {chosen_voice}")
    communicate = edge_tts.Communicate(text, voice=chosen_voice)
    await communicate.save(output_file)

def download_background_videos(num_clips=6):
    api_key = os.environ["PIXABAY_API_KEY"]

    # ৬টি ক্যাটাগরি: ২টি ফ্লাইট/এয়ার কার্গো + প্যাকিং + কুরিয়ার ডেলিভারি + ওয়্যারহাউস + ডেলিভারি ভ্যান
    query_categories = [
        ["cargo airplane", "air cargo plane", "airplane takeoff", "freight plane"],
        ["cardboard box packing", "packing tape box", "parcel packing", "packing parcel box"],
        ["courier delivery", "parcel delivery", "package delivery", "delivery man box"],
        ["airport cargo", "airplane loading", "airplane flying", "airport runway plane"],
        ["warehouse boxes", "warehouse worker", "forklift warehouse", "barcode scanner"],
        ["delivery van", "delivery truck", "mail parcel", "package courier"],
    ]

    # জাহাজ, সমুদ্র, বার্থডে, গিফট, পার্টি, খাবার, কার্টুন ইত্যাদি বাদ দেওয়ার ফিল্টার
    block_pattern = re.compile(
        r"\b(ship|ships|cargo ship|container ship|boat|boats|vessel|vessels|"
        r"ocean|sea|seas|seaport|harbor|harbour|port|ports|container|containers|"
        r"freighter|cruise|tanker|ferry|tugboat|maritime|yacht|barge|anchor|sail|"
        r"sailing|marina|pier|wharf|quay|canal|coast|bay|water|river|lake|beach|"
        r"dock|docks|steamer|submarine|navy|warship|liner|kayak|canoe|birthday|"
        r"happy birthday|party|celebration|wedding|bride|groom|gift|gifts|present|"
        r"presents|anniversary|valentine|holiday|christmas|xmas|santa|cake|cakes|"
        r"balloon|balloons|flower|flowers|bouquet|ribbon|confetti|greeting|"
        r"invitation|festival|diwali|holi|easter|halloween|new year|pizza|food|"
        r"burger|restaurant|coffee|drink|train|railway|locomotive|subway|"
        r"spaceship|rocket|outer space|paper plane|paper airplane|glider|"
        r"cartoon|animation|animated|toy|toys|game|baby|kids|romantic|couple|"
        r"love|fashion|makeup|cosmetic|cat|dog|pet|animal)\b",
        re.IGNORECASE,
    )

    # ট্যাগে অন্তত একটি কুরিয়ার/পার্সেল/ফ্লাইট/ওয়্যারহাউস শব্দ থাকতেই হবে
    allow_pattern = re.compile(
        r"\b(parcel|parcels|package|packages|box|boxes|cardboard|packing|packed|"
        r"tape|courier|delivery|delivering|airplane|airplanes|aircraft|plane|"
        r"planes|airport|flight|flights|aviation|jet|airliner|warehouse|forklift|"
        r"van|vans|truck|trucks|postal|mail|barcode|scanner|express|dispatch)\b",
        re.IGNORECASE,
    )

    def fetch_matching_clips(query, used_ids):
        params = {
            "key": api_key,
            "q": query,
            "video_type": "film",
            "safesearch": "true",
            "per_page": 30,
        }
        try:
            res = requests.get("https://pixabay.com/api/videos/", params=params, timeout=20)
            if res.status_code != 200:
                print(f"Pixabay error for '{query}': HTTP {res.status_code}")
                return []
            hits = res.json().get("hits", [])
        except Exception as e:
            print(f"Pixabay request failed for '{query}': {e}")
            return []

        valid = []
        for hit in hits:
            vid_id = hit.get("id")
            if vid_id in used_ids:
                continue
            tags = hit.get("tags", "")
            duration = hit.get("duration", 0)
            if duration < 3:
                continue
            if block_pattern.search(tags):
                continue
            if not allow_pattern.search(tags):
                continue
            videos = hit.get("videos", {})
            vid_url = (videos.get("medium") or {}).get("url") or (videos.get("small") or {}).get("url")
            if vid_url:
                valid.append((vid_id, vid_url, tags))
        return valid

    selected = []
    used_ids = set()

    # প্রতি ক্যাটাগরি থেকে ১টি করে মোট ৬টি আলাদা ক্লিপ নেওয়া হবে
    for cat_queries in query_categories:
        if len(selected) >= num_clips:
            break
        shuffled = cat_queries[:]
        random.shuffle(shuffled)
        for q in shuffled:
            matches = fetch_matching_clips(q, used_ids)
            if matches:
                vid_id, vid_url, tags = random.choice(matches)
                used_ids.add(vid_id)
                selected.append((vid_url, tags))
                break

    # কোনো ক্যাটাগরিতে ক্লিপ না পেলে নিরাপদ ফলব্যাক সার্চ
    if len(selected) < num_clips:
        fallback_queries = [
            "airplane", "aircraft", "parcel", "courier",
            "cardboard box", "delivery", "warehouse", "delivery van"
        ]
        random.shuffle(fallback_queries)
        for q in fallback_queries:
            if len(selected) >= num_clips:
                break
            matches = fetch_matching_clips(q, used_ids)
            random.shuffle(matches)
            for vid_id, vid_url, tags in matches:
                if len(selected) >= num_clips:
                    break
                used_ids.add(vid_id)
                selected.append((vid_url, tags))

    if not selected:
        raise RuntimeError("Kono courier-related background video khuje paoa jayni!")

    random.shuffle(selected)

    downloaded_files = []
    for i, (vid_url, tags) in enumerate(selected):
        filename = f"bg_{i}.mp4"
        print(f"Downloading clip {i+1}: [{tags}]")
        with requests.get(vid_url, stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(filename, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
        downloaded_files.append(filename)

    print(f"Total courier clips downloaded: {len(downloaded_files)}")
    return downloaded_files

def upload_to_facebook(video_path, description):
    page_id = os.environ["FB_PAGE_ID"]
    access_token = os.environ["FB_ACCESS_TOKEN"]
    url = f"https://graph-video.facebook.com/v21.0/{page_id}/videos"

    with open(video_path, "rb") as video_file:
        files = {"source": video_file}
        data = {
            "description": description,
            "access_token": access_token
        }
        response = requests.post(url, files=files, data=data)

    result = response.json()
    if "id" in result:
        print("Facebook-e successfully post hoyeche! Video ID:", result["id"])
    else:
        print("Facebook upload error:", result)

def main():
    print("Script toiri hochhe...")
    script, destination, service_type = generate_script()

    print("Voice toiri hochhe...")
    asyncio.run(generate_voice(script))

    print("Background videos download hochhe...")
    video_files = download_background_videos(num_clips=6)

    print("Overlay banner toiri hochhe...")
    overlay_path = create_overlay_image(destination)

    print("Video render hochhe...")
    audio = AudioFileClip("voice.mp3")
    target_w, target_h = 1080, 1920

    # সবগুলো (৫–৬টি) ক্লিপ যেন ভিডিওতে দেখা যায়, তাই প্রতি ক্লিপের সময় সমানভাবে ভাগ করা হলো
    num_downloaded = len(video_files)
    target_clip_dur = audio.duration / num_downloaded

    clips = []
    total_dur = 0.0
    idx = 0
    while total_dur < audio.duration:
        file_path = video_files[idx % num_downloaded]
        raw_clip = VideoFileClip(file_path).without_audio()
        if raw_clip.duration < 0.5:
            raw_clip.close()
            idx += 1
            if idx > num_downloaded * 4:
                break
            continue

        clip_dur = min(raw_clip.duration, target_clip_dur)
        clip = raw_clip.subclip(0, clip_dur)

        # Full vertical 1080x1920 center crop
        scale = max(target_w / clip.w, target_h / clip.h)
        clip = clip.resize(scale)
        clip = clip.crop(x_center=clip.w / 2, y_center=clip.h / 2, width=target_w, height=target_h)

        clips.append(clip)
        total_dur += clip_dur
        idx += 1

    print(f"Total clips stitched in video: {len(clips)} (~{target_clip_dur:.1f}s each)")

    bg_video = concatenate_videoclips(clips, method="compose")
    bg_video = bg_video.subclip(0, min(bg_video.duration, audio.duration))
    overlay_clip = ImageClip(overlay_path).set_duration(audio.duration)

    final_video = CompositeVideoClip([bg_video, overlay_clip]).set_audio(audio)

    output_path = "output_short.mp4"
    final_video.write_videofile(output_path, fps=24, codec="libx264", audio_codec="aac")

    print("Facebook Page-e upload hochhe...")
    caption = (
        f"Siliguri se {destination} ke liye {service_type} Courier Service - Vegah Express!\n"
        f"Free Pickup | Safe Packing | Fast Priority Delivery\n"
        f"Call/WhatsApp: 9144515974\n"
        f"Visit: vegahex.info/\n"
        f"#VegahExpress #SiliguriCourier #CourierService #Siliguri #{destination.replace(' ', '')}"
    )
    upload_to_facebook(output_path, caption)

if __name__ == "__main__":
    main()
