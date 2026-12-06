import json
import os
import sys
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

def generate_script(topic: str, language: str = "ar"):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY غير موجود في ملف .env")

    client = genai.Client(api_key=api_key)
    lang_name = "العربية الفصحى المشوقة" if language == "ar" else "engaging documentary English"

    prompt = f"""
أنت كاتب سيناريوهات وثائقية محترف لقناة يوتيوب متخصصة في القصص التاريخية والغموض.
المطلوب: كتابة سيناريو فيديو طويل (حوالي 650 إلى 800 كلمة، مدته 4 إلى 5 دقائق) حول الموضوع التالي:
"{topic}"

اللغة المطلوبة للسرد والعنوان والوصف: {lang_name}

قواعد مهمة:
1. ابدأ بمقدمة خاطفة للانتباه (Hook) في أول مشهد تثير الفضول فوراً.
2. قسّم القصة إلى 18 إلى 22 مشهداً متسلسلاً درامياً.
3. لكل مشهد، اكتب "pexels_query" بالإنجليزية دائماً من 2 إلى 4 كلمات بصرية سينمائية تناسب البحث في مقاطع الفيديو الواقعية (مثل: "ancient ruins fog", "candlelight old book", "dark stormy sea", "museum artifact dark") وتجنب أسماء الأشخاص الحقيقيين في البحث البصري.

أعد النتيجة بصيغة JSON فقط بهذا الهيكل الدقيق:
{{
  "topic": "{topic}",
  "language": "{language}",
  "title": "عنوان جذاب يثير الفضول لليوتيوب",
  "description": "وصف احترافي للفيديو مع هاشتاجات مناسبة",
  "tags": ["tag1", "tag2", "tag3"],
  "thumbnail_text": "نص قصير جداً من 3 إلى 4 كلمات للصورة المصغرة",
  "scenes": [
    {{
      "scene_number": 1,
      "narration": "نص التعليق الصوتي للمشهد...",
      "pexels_query": "dark misty forest night"
    }}
  ]
}}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.7,
        ),
    )

    data = json.loads(response.text)
    os.makedirs("output", exist_ok=True)
    with open("output/latest_script.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"تم توليد السيناريو بنجاح!")
    print(f"العنوان: {data.get('title')}")
    print(f"عدد المشاهد: {len(data.get('scenes', []))}")
    print("تم الحفظ في: output/latest_script.json")

if __name__ == "__main__":
    topic_arg = sys.argv[1] if len(sys.argv) > 1 else "لغز اختفاء سفينة ماري سيليست"
    lang_arg = sys.argv[2] if len(sys.argv) > 2 else "ar"
    generate_script(topic_arg, lang_arg)