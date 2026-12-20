import os
import glob
import time
import random
import asyncio
import requests
import edge_tts
from gtts import gTTS
from google import genai
from moviepy.editor import VideoFileClip, AudioFileClip, concatenate_videoclips

# GitHub Secrets
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
FB_PAGE_ID = os.environ.get("FB_PAGE_ID")
FB_ACCESS_TOKEN = os.environ.get("FB_ACCESS_TOKEN")

CLIPS_DIR = "clips"
AUDIO_FILE = "voiceover.mp3"
OUTPUT_VIDEO = "output_short.mp4"


def generate_script():
    """Vegah Express-er jonno fresh Hindi promotional script banay."""
    prompt = (
        "Write a short, energetic, professional 25-second Hindi promotional voiceover script "
        "(around 45 to 55 words) for a courier and air-cargo company named 'Vegah Express' based in Siliguri. "
        "Focus on fast Priority service, safe bulk parcel shipping across India and international destinations, "
        "doorstep pickup, and easy live tracking at vegahex.info/track. "
        "Do NOT include stage directions, brackets, emojis, hashtags, or speaker labels. "
        "Output ONLY the spoken Hindi text in Devanagari script."
    )

    fallback_scripts = [
        "सिलीगुड़ी से भारत या विदेश में बल्क पार्सल भेजना हो, तो चुनिए वेगाह एक्सप्रेस की फास्ट प्रायोरिटी सर्विस। "
        "डोरस्टेप पिकअप, सुरक्षित पैकिंग और तेज़ एयर कार्गो डिलीवरी के साथ आपका हर शिपमेंट रहता है बिल्कुल सेफ। "
        "अपना पार्सल कभी भी vegahex.info/track पर लाइव ट्रैक करें। आज ही वेगाह एक्सप्रेस से जुड़ें!",
        "क्या आप अपने बिज़नेस के लिए भरोसेमंद बल्क कूरियर सर्विस ढूंढ रहे हैं? वेगाह एक्सप्रेस सिलीगुड़ी लाता है "
        "सुपरफास्ट प्रायोरिटी डिलीवरी, आसान पिकअप और सुरक्षित पैकिंग की पूरी गारंटी। "
        "देश-विदेश कहीं भी पार्सल भेजें और vegahex.info/track पर हर पल की अपडेट पाएं। वेगाह एक्सप्रेस, तेज़ और सुरक्षित!"
    ]

    if not GEMINI_API_KEY:
        print("GEMINI_API_KEY nei, fallback script use hochhe.")
        return random.choice(fallback_scripts)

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
    return random.choice(fallback_scripts)


async def generate_voice(text, output_file=AUDIO_FILE):
    """Edge-TTS diye voice banay (3 bar retry), fail korle gTTS backup use kore."""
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
    """clips/ folder theke story order-e 6ta alada clip select kore."""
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
    """Video-ke clean 1080x1920 (9:16 Reels) size-e crop o resize kore."""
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


def build_video(clip_paths, audio_path=AUDIO_FILE, output_path=OUTPUT_VIDEO):
    """Audio-r length onujayi 6ta clip jora lagiye final Reels video banay."""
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

    final_video = concatenate_videoclips(processed_clips, method="compose")
    final_video = final_video.set_audio(audio).set_duration(audio.duration)

    final_video.write_videofile(
        output_path,
        fps=24,
        codec="libx264",
        audio_codec="aac",
        threads=4,
        preset="veryfast",
    )

    audio.close()
    final_video.close()
    for c in processed_clips:
        c.close()

    print(f"Video ready: {output_path}")


def upload_to_facebook(video_path, script_text):
    """VEGAH Express Facebook Page-e video upload kore."""
    if not FB_PAGE_ID or not FB_ACCESS_TOKEN:
        raise ValueError("FB_PAGE_ID ba FB_ACCESS_TOKEN secret set kora nei!")

    url = f"https://graph-video.facebook.com/v21.0/{FB_PAGE_ID}/videos"
    caption = (
        f"{script_text}\n\n"
        "📦 Vegah Express - Siliguri | Priority Bulk Courier & Air Cargo\n"
        "🔍 Live Tracking: https://vegahex.info/track\n\n"
        "#VegahExpress #SiliguriCourier #BulkShipment #AirCargo #PriorityDelivery #ParcelService"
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
    script = generate_script()
    asyncio.run(generate_voice(script))
    clips = select_local_clips()
    build_video(clips)
    upload_to_facebook(OUTPUT_VIDEO, script)


if __name__ == "__main__":
    main()
