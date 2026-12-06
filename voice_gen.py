import asyncio
import json
import os
import subprocess
import edge_tts

VOICES = {
    "ar": "ar-SA-HamedNeural",      # صوت عربي عميق ومناسب للوثائقيات
    "en": "en-US-ChristopherNeural"  # صوت إنجليزي درامي عميق
}

def get_audio_duration(file_path: str) -> float:
    try:
        from moviepy import AudioFileClip
    except ImportError:
        from moviepy.editor import AudioFileClip
    with AudioFileClip(file_path) as c:
        return float(c.duration)

def format_srt_time(seconds: float) -> str:
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{millis:03d}"

def split_into_chunks(text: str, max_words: int = 7) -> list[str]:
    words = text.split()
    return [" ".join(words[i:i + max_words]) for i in range(0, len(words), max_words)]

async def generate_voices():
    with open("output/latest_script.json", "r", encoding="utf-8") as f:
        script = json.load(f)

    lang = script.get("language", "ar")
    voice = VOICES.get(lang, VOICES["ar"])
    scenes = script.get("scenes", [])

    os.makedirs("output/audio", exist_ok=True)
    timings = []
    srt_entries = []
    current_time = 0.0
    srt_index = 1

    print(f"جاري توليد الصوت لـ {len(scenes)} مشهداً باستخدام الصوت: {voice}...")

    for scene in scenes:
        num = scene["scene_number"]
        text = scene["narration"].strip()
        audio_path = f"output/audio/scene_{num:02d}.mp3"

        communicate = edge_tts.Communicate(text, voice, )
        await communicate.save(audio_path)

        duration = get_audio_duration(audio_path)
        start_time = current_time
        end_time = current_time + duration

        timings.append({
            "scene_number": num,
            "audio_path": audio_path,
            "duration": duration,
            "start_time": start_time,
            "end_time": end_time,
            "pexels_query": scene["pexels_query"],
            "narration": text
        })

        # تقسيم نص المشهد إلى سطور ترجمة متزامنة
        chunks = split_into_chunks(text, max_words=7)
        if chunks:
            chunk_dur = duration / len(chunks)
            for idx, chunk in enumerate(chunks):
                c_start = start_time + idx * chunk_dur
                c_end = c_start + chunk_dur
                srt_entries.append(
                    f"{srt_index}\n{format_srt_time(c_start)} --> {format_srt_time(c_end)}\n{chunk}\n"
                )
                srt_index += 1

        current_time = end_time
        print(f"  - مشهد {num:02d} جاهز ({duration:.1f} ثانية)")

    with open("output/scene_timings.json", "w", encoding="utf-8") as f:
        json.dump(timings, f, ensure_ascii=False, indent=2)

    with open("output/subtitles.srt", "w", encoding="utf-8") as f:
        f.write("\n".join(srt_entries))

    print(f"\nتم بنجاح! المدة الإجمالية للفيديو: {current_time/60:.2f} دقيقة.")
    print("الملفات الناتجة: output/audio/ و output/scene_timings.json و output/subtitles.srt")

if __name__ == "__main__":
    asyncio.run(generate_voices())