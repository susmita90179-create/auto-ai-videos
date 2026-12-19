import os
import asyncio
import requests
import edge_tts
from google import genai
from moviepy.editor import VideoFileClip, AudioFileClip, concatenate_videoclips

def generate_script():
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = (
        "বাংলায় একটি আকর্ষণীয় ৩০ সেকেন্ডের মোটিভেশনাল বা অজানা ফ্যাক্টস নিয়ে শর্ট ভিডিওর স্ক্রিপ্ট লেখো। "
        "শুধুমাত্র বলার কথাগুলো দেবে, কোনো হেডিং বা ইমোজি দেবে না।"
    )
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    return response.text.strip()

async def generate_voice(text, output_file="voice.mp3"):
    communicate = edge_tts.Communicate(text, voice="bn-IN-BashkarNeural")
    await communicate.save(output_file)

def download_background_video(query="nature", output_file="bg.mp4"):
    api_key = os.environ["PIXABAY_API_KEY"]
    url = f"https://pixabay.com/api/videos/?key={api_key}&q={query}&per_page=5"
    res = requests.get(url).json()
    video_url = res["hits"][0]["videos"]["medium"]["url"]
    
    with requests.get(video_url, stream=True) as r:
        with open(output_file, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)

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
    script = generate_script()

    print("Voice toiri hochhe...")
    asyncio.run(generate_voice(script))

    print("Background video download hochhe...")
    download_background_video("nature")

    print("Video render hochhe...")
    audio = AudioFileClip("voice.mp3")
    video = VideoFileClip("bg.mp4").without_audio()

    clips = []
    total_dur = 0
    while total_dur < audio.duration:
        clips.append(video)
        total_dur += video.duration

    final_video = concatenate_videoclips(clips).subclip(0, audio.duration)
    final_video = final_video.resize(height=1920)
    final_video = final_video.set_audio(audio)
    
    output_path = "output_short.mp4"
    final_video.write_videofile(output_path, fps=24, codec="libx264", audio_codec="aac")
    
    print("Facebook Page-e upload hochhe...")
    caption = f"{script[:100]}... #motivation #bangla #facts #reels"
    upload_to_facebook(output_path, caption)

if __name__ == "__main__":
    main()
