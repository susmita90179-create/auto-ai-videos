import os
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

def download_background_videos(num_clips=4):
    api_key = os.environ["PIXABAY_API_KEY"]
    queries = ["cargo", "airplane", "delivery", "shipping", "logistics", "warehouse"]
    random.shuffle(queries)
    
    video_urls = []
    for query in queries:
        if len(video_urls) >= num_clips:
            break
        url = f"https://pixabay.com/api/videos/?key={api_key}&q={query}&per_page=10"
        res = requests.get(url).json()
        hits = res.get("hits", [])
        if hits:
            chosen = random.choice(hits)
            vid_url = chosen["videos"]["medium"]["url"]
            if vid_url not in video_urls:
                video_urls.append(vid_url)

    downloaded_files = []
    for i, vid_url in enumerate(video_urls):
        filename = f"bg_{i}.mp4"
        with requests.get(vid_url, stream=True) as r:
            with open(filename, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        downloaded_files.append(filename)
    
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
    video_files = download_background_videos(num_clips=4)

    print("Overlay banner toiri hochhe...")
    overlay_path = create_overlay_image(destination)

    print("Video render hochhe...")
    audio = AudioFileClip("voice.mp3")
    target_w, target_h = 1080, 1920
    
    clips = []
    total_dur = 0
    idx = 0
    while total_dur < audio.duration:
        file_path = video_files[idx % len(video_files)]
        clip = VideoFileClip(file_path).without_audio()
        clip_dur = min(clip.duration, 8)
        clip = clip.subclip(0, clip_dur)
        
        # Full vertical 1080x1920 center crop
        scale = max(target_w / clip.w, target_h / clip.h)
        clip = clip.resize(scale)
        clip = clip.crop(x_center=clip.w / 2, y_center=clip.h / 2, width=target_w, height=target_h)
        
        clips.append(clip)
        total_dur += clip_dur
        idx += 1

    bg_video = concatenate_videoclips(clips, method="compose").subclip(0, audio.duration)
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
