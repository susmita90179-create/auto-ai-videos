import os
import random
import time
import urllib.parse
import requests

FB_ACCESS_TOKEN = os.environ.get("FB_ACCESS_TOKEN")
FB_PAGE_ID = os.environ.get("FB_PAGE_ID", "862087436995735")
IG_USER_ID = os.environ.get("IG_USER_ID")  # 17841461150143603
WHATSAPP_NUMBER = "+91 9144515974"
GRAPH_VERSION = "v27.0"

CLIPS_DIR = "clips"
GITHUB_RAW_BASE = (
    "https://raw.githubusercontent.com/susmita90179-create/auto-ai-videos/main/clips/"
)

# Tomar destination list — protibar random ekta select hobe
DESTINATIONS = [
    "Australia",
    "USA",
    "Canada",
    "UK",
    "Germany",
    "France",
    "Belgium",
    "Delhi",
    "Mumbai",
    "Bangalore",
]


def build_caption(destination: str) -> str:
    clean_dest = destination.replace(" ", "")
    return (
        f"Siliguri to {destination} Fast & Safe International Courier Service! ✈️📦\n\n"
        f"Door-to-door parcel & document delivery from Siliguri to {destination} "
        f"with full tracking and customs support by VEGAH Express.\n\n"
        f"📞 WhatsApp / Book now: {WHATSAPP_NUMBER}\n"
        f"🌐 Track online: https://vegahex.info/track\n\n"
        f"#SiliguriTo{clean_dest} #VEGAHExpress #SiliguriCourier "
        f"#InternationalCourier #CourierServiceSiliguri #NorthBengal #SiliguriBusiness "
        f"#ParcelDelivery #AirCargo #WorldwideShipping #ExportFromIndia "
        f"#DoorToDoorDelivery #ShippingTo{clean_dest} #ViralReels #ReelsIndia"
    )


def pick_random_video() -> tuple[str, str]:
    files = [f for f in os.listdir(CLIPS_DIR) if f.lower().endswith(".mp4")]
    if not files:
        raise FileNotFoundError(f"'{CLIPS_DIR}' folder-e kono .mp4 video pawa jayni!")
    chosen = random.choice(files)
    local_path = os.path.join(CLIPS_DIR, chosen)
    public_url = GITHUB_RAW_BASE + urllib.parse.quote(chosen)
    return local_path, public_url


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


def post_to_instagram_reels(public_video_url: str, caption: str) -> str:
    if not IG_USER_ID:
        print("⚠️ IG_USER_ID not set, skipping Instagram post.")
        return ""

    # 1. Media Container তৈরি
    create_url = f"https://graph.facebook.com/{GRAPH_VERSION}/{IG_USER_ID}/media"
    create_resp = requests.post(
        create_url,
        data={
            "media_type": "REELS",
            "video_url": public_video_url,
            "caption": caption,
            "share_to_feed": "true",
            "access_token": FB_ACCESS_TOKEN,
        },
        timeout=60,
    )
    create_resp.raise_for_status()
    creation_id = create_resp.json()["id"]

    # 2. ভিডিও প্রসেসিং শেষ হওয়া পর্যন্ত অপেক্ষা
    status_url = f"https://graph.facebook.com/{GRAPH_VERSION}/{creation_id}"
    for _ in range(30):
        status_resp = requests.get(
            status_url,
            params={"fields": "status_code", "access_token": FB_ACCESS_TOKEN},
            timeout=30,
        )
        status_resp.raise_for_status()
        status_code = status_resp.json().get("status_code")
        if status_code == "FINISHED":
            break
        if status_code == "ERROR":
            raise RuntimeError(f"Instagram processing failed: {status_resp.text}")
        time.sleep(10)

    # 3. Reels পাবলিশ করা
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


if __name__ == "__main__":
    destination = random.choice(DESTINATIONS)
    local_video_path, public_video_url = pick_random_video()
    print(f"🎬 Selected video: {local_video_path}")
    print(f"📍 Destination: Siliguri to {destination}")

    caption = build_caption(destination)
    post_to_facebook_page(local_video_path, caption)
    post_to_instagram_reels(public_video_url, caption)
