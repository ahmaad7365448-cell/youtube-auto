import json
import os
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly"
]

def get_youtube_service():
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists("client_secrets.json"):
                raise FileNotFoundError("ملف client_secrets.json غير موجود في مجلد المشروع!")
            flow = InstalledAppFlow.from_client_secrets_file("client_secrets.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.json", "w", encoding="utf-8") as token:
            token.write(creds.to_json())

    return build("youtube", "v3", credentials=creds)

def upload_video(privacy_status: str = "private"):
    with open("output/latest_script.json", "r", encoding="utf-8") as f:
        script = json.load(f)

    youtube = get_youtube_service()

    body = {
        "snippet": {
            "title": script["title"][:100],
            "description": script["description"],
            "tags": script.get("tags", []),
            "categoryId": "27"  # Education / Documentary
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False
        }
    }

    media = MediaFileUpload("output/final_video.mp4", chunksize=-1, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    print("جاري رفع الفيديو إلى يوتيوب...")
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"  - تم رفع {int(status.progress() * 100)}%")

    video_id = response["id"]
    print(f"تم الرفع بنجاح! رابط الفيديو: https://youtu.be/{video_id}")

    thumb_path = "output/thumbnail.jpg"
    if os.path.exists(thumb_path):
        try:
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(thumb_path)
            ).execute()
            print("تم رفع الصورة المصغرة بنجاح!")
        except Exception as e:
            print(f"ملاحظة: تعذر رفع الصورة المصغرة تلقائياً (تأكد من تفعيل إثبات الهوية برقم الهاتف في القناة): {e}")

if __name__ == "__main__":
    # يرفع الفيديو كـ private في أول تجربة لتراجعه قبل تغييره إلى public
    upload_video(privacy_status="private")