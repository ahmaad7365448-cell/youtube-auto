import asyncio
import os
from dotenv import load_dotenv
from google import genai
from script_gen import generate_script
from voice_gen import generate_voices
from media_gen import fetch_all_media
from editor import assemble_video
from uploader import upload_video

load_dotenv()

LANGUAGE = "ar"            # غيّرها إلى "en" لقناة إنجليزية
PRIVACY_STATUS = "public"  # غيّرها إلى "private" إذا أردت المراجعة قبل النشر

def get_next_topic() -> str:
    topics_file = "topics.txt"
    history_file = "history.txt"

    used = []
    if os.path.exists(history_file):
        with open(history_file, "r", encoding="utf-8") as f:
            used = [line.strip() for line in f if line.strip()]

    if os.path.exists(topics_file):
        with open(topics_file, "r", encoding="utf-8") as f:
            topics = [line.strip() for line in f if line.strip()]
        if topics:
            chosen = topics[0]
            with open(topics_file, "w", encoding="utf-8") as f:
                f.write("\n".join(topics[1:]))
            with open(history_file, "a", encoding="utf-8") as f:
                f.write(chosen + "\n")
            return chosen

    # إذا فرغت قائمتك، يقترح Gemini موضوعاً جديداً غير مكرر
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    lang_hint = "بالعربية" if LANGUAGE == "ar" else "in English"
    res = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=f"اقترح عنواناً واحداً فقط لقصة تاريخية غامضة ومشوقة لليوتيوب {lang_hint}، وتجنب هذه المواضيع: {used[-20:]}"
    )
    chosen = res.text.strip().strip('"')
    with open(history_file, "a", encoding="utf-8") as f:
        f.write(chosen + "\n")
    return chosen

def run_pipeline():
    topic = get_next_topic()
    print(f"=== بدء إنتاج فيديو جديد: {topic} ===")
    generate_script(topic, LANGUAGE)
    asyncio.run(generate_voices())
    fetch_all_media()
    assemble_video()
    upload_video(privacy_status=PRIVACY_STATUS)
    print("=== اكتملت الدورة بنجاح! ===")

if __name__ == "__main__":
    run_pipeline()