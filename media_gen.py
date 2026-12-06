import json
import os
import random
import requests
from dotenv import load_dotenv

load_dotenv()

PEXELS_API_KEY = os.getenv("PEXELS_API_KEY")
HEADERS = {"Authorization": PEXELS_API_KEY}
FALLBACK_QUERIES = ["dark misty forest", "ocean waves night", "ancient stone ruins", "candlelight dark"]

def search_pexels_video(query: str, used_ids: set) -> str | None:
    url = "https://api.pexels.com/videos/search"
    params = {
        "query": query,
        "orientation": "landscape",
        "per_page": 8
    }
    resp = requests.get(url, headers=HEADERS, params=params, timeout=20)
    if resp.status_code != 200:
        return None

    videos = resp.json().get("videos", [])
    for video in videos:
        vid_id = video.get("id")
        if vid_id in used_ids:
            continue

        # اختيار أفضل ملف MP4 أفقي (يفضل 1920x1080 أو 1280x720)
        files = [
            vf for vf in video.get("video_files", [])
            if vf.get("file_type") == "video/mp4" and (vf.get("width") or 0) > (vf.get("height") or 0)
        ]
        if not files:
            continue

        files.sort(key=lambda x: abs((x.get("width") or 0) - 1920))
        used_ids.add(vid_id)
        return files[0]["link"]

    return None

def download_file(url: str, dest_path: str):
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(dest_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)

def fetch_all_media():
    if not PEXELS_API_KEY:
        raise ValueError("PEXELS_API_KEY غير موجود في ملف .env")

    with open("output/scene_timings.json", "r", encoding="utf-8") as f:
        timings = json.load(f)

    os.makedirs("output/videos", exist_ok=True)
    used_ids = set()

    print(f"جاري تحميل مقاطع الفيديو لـ {len(timings)} مشهداً من Pexels...")

    for item in timings:
        num = item["scene_number"]
        query = item["pexels_query"]
        video_path = f"output/videos/scene_{num:02d}.mp4"

        link = search_pexels_video(query, used_ids)
        if not link:
            fallback = random.choice(FALLBACK_QUERIES)
            print(f"  ! لم يتم العثور على '{query}' للمشهد {num:02d}، جاري استخدام بديل: '{fallback}'")
            link = search_pexels_video(fallback, used_ids)

        if link:
            download_file(link, video_path)
            item["video_path"] = video_path
            print(f"  - مشهد {num:02d} ({query}) تم التحميل")
        else:
            item["video_path"] = None
            print(f"  x تعذر تحميل مقطع للمشهد {num:02d}")

    with open("output/scene_timings.json", "w", encoding="utf-8") as f:
        json.dump(timings, f, ensure_ascii=False, indent=2)

    print("\nتم تحميل جميع المقاطع وحفظ المسارات في output/scene_timings.json!")

if __name__ == "__main__":
    fetch_all_media()