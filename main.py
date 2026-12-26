import asyncio
import os
import random
import subprocess
import time
import requests
import edge_tts
from gtts import gTTS

FB_ACCESS_TOKEN = os.environ.get("FB_ACCESS_TOKEN")
FB_PAGE_ID = os.environ.get("FB_PAGE_ID", "862087436995735")
IG_USER_ID = os.environ.get("IG_USER_ID")
WHATSAPP_NUMBER = "+91 9144515974"
GRAPH_VERSION = "v27.0"
CLIPS_DIR = "clips"
FINAL_VIDEO = "final_reel.mp4"
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

VOICES = [
    "hi-IN-MadhurNeural",  # Male Voice
    "hi-IN-SwaraNeural",   # Female Voice
]

DESTINATIONS = [
    ("Australia", "ऑस्ट्रेलिया", "international"),
    ("USA", "अमेरिका", "international"),
    ("Canada", "कनाडा", "international"),
    ("UK", "यूके", "international"),
    ("Germany", "जर्मनी", "international"),
    ("France", "फ्रांस", "international"),
    ("Belgium", "बेल्जियम", "international"),
    ("Delhi", "दिल्ली", "domestic"),
    ("Mumbai", "मुंबई", "domestic"),
    ("Bangalore", "बैंगलोर", "domestic"),
]


def get_clip_by_prefix(prefixes: list[str]) -> str:
    all_mp4 = [f for f in os.listdir(CLIPS_DIR) if f.lower().endswith(".mp4")]
    if not all_mp4:
        raise FileNotFoundError(f"'{CLIPS_DIR}' folder-e kono .mp4 video nei!")

    matched = [
        f for f in all_mp4
        if any(f.lower().startswith(p.lower()) for p in prefixes)
    ]
    chosen = random.choice(matched if matched else all_mp4)
    return os.path.join(CLIPS_DIR, chosen)


def get_audio_duration(audio_path: str) -> float:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        audio_path,
    ]
    out = subprocess.check_output(cmd).decode().strip()
    return float(out)


async def _edge_tts_save(text: str, voice: str, output_mp3: str):
    communicate = edge_tts.Communicate(text, voice, rate="+5%")
    await communicate.save(output_mp3)


def generate_tts_safe(text: str, voice: str, output_mp3: str):
    # 3bar edge-tts try korbe, fail korle automatic gTTS backup use korbe
    for attempt in range(3):
        try:
            asyncio.run(_edge_tts_save(text, voice, output_mp3))
            if os.path.exists(output_mp3) and os.path.getsize(output_mp3) > 1000:
                return
        except Exception as e:
            print(f"⚠️ edge-tts attempt {attempt + 1} failed: {e}")
            time.sleep(2 + attempt * 2)

    print("🔄 Switching to gTTS (Google Hindi Voice) backup...")
    tts = gTTS(text=text, lang="hi", slow=False)
    tts.save(output_mp3)


def escape_drawtext(text: str) -> str:
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def build_synced_video(dest_en: str, dest_hi: str, dest_type: str) -> str:
    voice = random.choice(VOICES)
    voice_label = "Male" if "Madhur" in voice else "Female"
    mention_price = random.choice([True, True, False])
    print(f"🎙️ Voice: {voice_label} | Mention Price: {mention_price}")

    if dest_type == "domestic":
        price_voice = "डोमेस्टिक कूरियर सिर्फ 20 रुपये प्रति किलो से शुरू और इंटरनेशनल 500 रुपये प्रति किलो से शुरू।"
        price_badge = "Domestic Rs.20/kg  |  Int'l Rs.500/kg"
    else:
        price_voice = "इंटरनेशनल कूरियर सिर्फ 500 रुपये प्रति किलो से शुरू और डोमेस्टिक 20 रुपये प्रति किलो से शुरू।"
        price_badge = "Int'l Rs.500/kg  |  Domestic Rs.20/kg"

    bulk_script = (
        f"चाहे छोटा डॉक्यूमेंट हो, घर का सामान हो, या कमर्शियल बल्क शिपमेंट, {price_voice}"
        if mention_price
        else "चाहे छोटा डॉक्यूमेंट हो, घर का सामान हो, या फिर कमर्शियल बल्क शिपमेंट, हम हर तरह के पार्सल सुरक्षित भेजते हैं।"
    )

    scenes = [
        (
            ["pickup"],
            f"क्या आप सिलीगुड़ी से {dest_hi} पार्सल या डॉक्यूमेंट भेजना चाहते हैं? "
            f"वेगाह एक्सप्रेस के साथ पाएं फास्ट डोरस्टेप पिकअप सर्विस।",
        ),
        (
            ["pack"],
            "हमारी टीम हर पार्सल को मजबूती से और पूरी सुरक्षा के साथ पैक करती है, "
            "ताकि आपका सामान बिल्कुल सुरक्षित रहे।",
        ),
        (
            ["warehouse"],
            "हमारे वेयरहाउस में हर शिपमेंट की सही चेकिंग, स्कैनिंग और फास्ट प्रोसेसिंग होती है।",
        ),
        (
            ["bulk"],
            bulk_script,
        ),
        (
            ["flight"],
            f"फास्ट एयर कार्गो और कस्टम क्लीयरेंस सपोर्ट के साथ "
            f"आपका पार्सल समय पर {dest_hi} पहुंचता है।",
        ),
        (
            ["delivery"],
            "ऑनलाइन लाइव ट्रैकिंग और डोर टू डोर डिलीवरी के लिए आज ही व्हाट्सएप करें "
            "9144515974 पर। वेगाह एक्सप्रेस, सिलीगुड़ी।",
        ),
    ]

    title_txt = escape_drawtext("VEGAH EXPRESS")
    route_txt = escape_drawtext(f"Siliguri to {dest_en}")
    price_txt = escape_drawtext(price_badge)
    phone_txt = escape_drawtext(f"WhatsApp: {WHATSAPP_NUMBER}")
    web_txt = escape_drawtext("Track: vegahex.info/track")

    vf_filters = [
        "scale=1080:1920:force_original_aspect_ratio=increase",
        "crop=1080:1920",
        "fps=30",
        "format=yuv420p",
        (
            f"drawtext=fontfile={FONT_PATH}:text='{title_txt}':fontcolor=white:fontsize=72:"
            f"box=1:boxcolor=0x002B5B@0.85:boxborderw=22:x=(w-text_w)/2:y=110"
        ),
        (
            f"drawtext=fontfile={FONT_PATH}:text='{route_txt}':fontcolor=yellow:fontsize=52:"
            f"box=1:boxcolor=black@0.75:boxborderw=16:x=(w-text_w)/2:y=225"
        ),
        (
            f"drawtext=fontfile={FONT_PATH}:text='{phone_txt}':fontcolor=white:fontsize=52:"
            f"box=1:boxcolor=0x008000@0.85:boxborderw=18:x=(w-text_w)/2:y=h-290"
        ),
        (
            f"drawtext=fontfile={FONT_PATH}:text='{web_txt}':fontcolor=white:fontsize=38:"
            f"box=1:boxcolor=black@0.75:boxborderw=12:x=(w-text_w)/2:y=h-195"
        ),
    ]

    if mention_price:
        vf_filters.append(
            f"drawtext=fontfile={FONT_PATH}:text='{price_txt}':fontcolor=white:fontsize=42:"
            f"box=1:boxcolor=0xD9381E@0.88:boxborderw=16:x=(w-text_w)/2:y=h-385"
        )

    vf_string = ",".join(vf_filters)
    segment_files = []

    for idx, (prefixes, script_text) in enumerate(scenes):
        clip_path = get_clip_by_prefix(prefixes)
        audio_path = f"scene_{idx}.mp3"
        seg_video = f"scene_{idx}.mp4"

        print(f"🎬 Scene {idx + 1}: {clip_path}")
        generate_tts_safe(script_text, voice, audio_path)
        duration = get_audio_duration(audio_path) + 0.3

        cmd = [
            "ffmpeg", "-y",
            "-stream_loop", "-1",
            "-i", clip_path,
            "-i", audio_path,
            "-t", f"{duration:.2f}",
            "-vf", vf_string,
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-c:a", "aac",
            "-b:a", "128k",
            "-ar", "44100",
            "-shortest",
            seg_video,
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        segment_files.append(seg_video)
        time.sleep(1)  # Rate-limit erate 1 sec gap

    with open("concat_list.txt", "w") as f:
        for seg in segment_files:
            f.write(f"file '{seg}'\n")

    concat_cmd = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", "concat_list.txt",
        "-c", "copy",
        FINAL_VIDEO,
    ]
    subprocess.run(concat_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"✅ Final synced video created: {FINAL_VIDEO}")
    return FINAL_VIDEO


def build_caption(destination: str, dest_type: str) -> str:
    clean_dest = destination.replace(" ", "")
    service_label = "Domestic Courier" if dest_type == "domestic" else "International Courier"
    return (
        f"Siliguri to {destination} Fast & Safe {service_label} Service! ✈️📦\n\n"
        f"Door-to-door parcel & document delivery from Siliguri to {destination} "
        f"with full tracking and customs support by VEGAH Express.\n\n"
        f"💰 Domestic starts from ₹20/kg | International starts from ₹500/kg\n"
        f"📞 WhatsApp / Book now: {WHATSAPP_NUMBER}\n"
        f"🌐 Track online: https://vegahex.info/track\n\n"
        f"#SiliguriTo{clean_dest} #VEGAHExpress #SiliguriCourier "
        f"#InternationalCourier #CourierServiceSiliguri #NorthBengal #SiliguriBusiness "
        f"#ParcelDelivery #AirCargo #WorldwideShipping #ExportFromIndia "
        f"#DoorToDoorDelivery #ShippingTo{clean_dest} #ViralReels #ReelsIndia"
    )


def post_to_facebook_page(video_path: str, caption: str) -> str:
    url = f"https://graph.facebook.com/{GRAPH_VERSION}/{FB_PAGE_ID}/videos"
    with open(video_path, "rb") as video_file:
        resp = requests.post(
            url,
            data={
                "access_token": FB_ACCESS_TOKEN,
                "description": caption,
            },
            files={"source": video_file},
            timeout=180,
        )
    resp.raise_for_status()
    video_id = resp.json().get("id")
    print(f"✅ Facebook Page post successful! Video ID: {video_id}")
    return video_id


def wait_and_publish_ig(creation_id: str) -> str:
    status_url = f"https://graph.facebook.com/{GRAPH_VERSION}/{creation_id}"
    for _ in range(30):
        status_resp = requests.get(
            status_url,
            params={"fields": "status_code,status", "access_token": FB_ACCESS_TOKEN},
            timeout=30,
        )
        status_resp.raise_for_status()
        data = status_resp.json()
        status_code = data.get("status_code")
        if status_code == "FINISHED":
            break
        if status_code == "ERROR":
            raise RuntimeError(f"Instagram processing failed: {data}")
        time.sleep(10)

    publish_url = f"https://graph.facebook.com/{GRAPH_VERSION}/{IG_USER_ID}/media_publish"
    publish_resp = requests.post(
        publish_url,
        data={
            "creation_id": creation_id,
            "access_token": FB_ACCESS_TOKEN,
        },
        timeout=60,
    )
    publish_resp.raise_for_status()
    media_id = publish_resp.json().get("id")
    print(f"✅ Instagram Reels post successful! Media ID: {media_id}")
    return media_id


def post_to_instagram_reels(video_path: str, caption: str) -> str:
    if not IG_USER_ID:
        print("⚠️ IG_USER_ID not set, skipping Instagram post.")
        return ""

    create_url = f"https://graph.facebook.com/{GRAPH_VERSION}/{IG_USER_ID}/media"
    create_resp = requests.post(
        create_url,
        data={
            "media_type": "REELS",
            "upload_type": "resumable",
            "caption": caption,
            "share_to_feed": "true",
            "access_token": FB_ACCESS_TOKEN,
        },
        timeout=60,
    )

    if create_resp.ok and "uri" in create_resp.json():
        create_data = create_resp.json()
        creation_id = create_data["id"]
        upload_uri = create_data["uri"]

        with open(video_path, "rb") as f:
            video_bytes = f.read()

        upload_resp = requests.post(
            upload_uri,
            headers={
                "Authorization": f"OAuth {FB_ACCESS_TOKEN}",
                "offset": "0",
                "file_size": str(len(video_bytes)),
                "Content-Type": "application/octet-stream",
            },
            data=video_bytes,
            timeout=300,
        )
        if upload_resp.ok:
            print("📤 Video uploaded directly to Instagram!")
            return wait_and_publish_ig(creation_id)
        else:
            print(f"⚠️ Direct upload failed ({upload_resp.status_code}): {upload_resp.text}")

    print("🔄 Trying tmpfiles.org backup for Instagram...")
    with open(video_path, "rb") as f:
        tmp_resp = requests.post(
            "https://tmpfiles.org/api/v1/upload",
            files={"file": f},
            timeout=180,
        )
    tmp_resp.raise_for_status()
    page_url = tmp_resp.json()["data"]["url"]
    direct_url = page_url.replace("tmpfiles.org/", "tmpfiles.org/dl/")
    print(f"🔗 Backup URL: {direct_url}")

    fallback_resp = requests.post(
        create_url,
        data={
            "media_type": "REELS",
            "video_url": direct_url,
            "caption": caption,
            "share_to_feed": "true",
            "access_token": FB_ACCESS_TOKEN,
        },
        timeout=60,
    )
    fallback_resp.raise_for_status()
    return wait_and_publish_ig(fallback_resp.json()["id"])


if __name__ == "__main__":
    dest_en, dest_hi, dest_type = random.choice(DESTINATIONS)
    print(f"📍 Destination: Siliguri to {dest_en} ({dest_type})")

    video_path = build_synced_video(dest_en, dest_hi, dest_type)
    caption = build_caption(dest_en, dest_type)

    post_to_facebook_page(video_path, caption)
    post_to_instagram_reels(video_path, caption)
