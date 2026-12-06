import json
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

import imageio_ffmpeg

def run_cmd(cmd: list[str]):
    cmd[0] = imageio_ffmpeg.get_ffmpeg_exe()
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"خطأ في FFmpeg:\n{result.stderr}")

def process_scenes(timings: list[dict]) -> list[str]:
    os.makedirs("output/processed", exist_ok=True)
    processed_clips = []

    for item in timings:
        num = item["scene_number"]
        dur = item["duration"]
        audio_path = item["audio_path"]
        video_path = item.get("video_path")
        out_clip = f"output/processed/clip_{num:02d}.mp4"

        vf = (
            "scale=1920:1080:force_original_aspect_ratio=increase,"
            "crop=1920:1080,fps=30,"
            "eq=contrast=1.08:brightness=-0.04:saturation=0.88,"
            "format=yuv420p"
        )

        if video_path and os.path.exists(video_path):
            cmd = [
                "ffmpeg", "-y",
                "-stream_loop", "-1", "-i", video_path,
                "-i", audio_path,
                "-t", f"{dur:.3f}",
                "-vf", vf,
                "-c:v", "libx264", "-preset", "fast", "-crf", "22",
                "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
                "-map", "0:v:0", "-map", "1:a:0",
                "-shortest", out_clip
            ]
        else:
            cmd = [
                "ffmpeg", "-y",
                "-f", "lavfi", "-i", "color=c=black:s=1920x1080:r=30",
                "-i", audio_path,
                "-t", f"{dur:.3f}",
                "-c:v", "libx264", "-preset", "fast",
                "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
                "-shortest", out_clip
            ]

        print(f"  - معالجة المشهد {num:02d} ({dur:.1f} ث)...")
        run_cmd(cmd)
        processed_clips.append(os.path.abspath(out_clip).replace("\\", "/"))

    return processed_clips

def assemble_video():
    with open("output/latest_script.json", "r", encoding="utf-8") as f:
        script = json.load(f)
    with open("output/scene_timings.json", "r", encoding="utf-8") as f:
        timings = json.load(f)

    print("1/3 جاري تجهيز ومزامنة المشاهد...")
    clips = process_scenes(timings)

    concat_file = "output/concat_list.txt"
    with open(concat_file, "w", encoding="utf-8") as f:
        for c in clips:
            f.write(f"file '{c}'\n")

    raw_video = "output/raw_video.mp4"
    print("2/3 جاري دمج المشاهد وحرق الترجمة...")
    run_cmd(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_file, "-c", "copy", raw_video])

    final_video = "output/final_video.mp4"
    sub_style = (
        "FontName=Arial,FontSize=20,PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,BackColour=&H80000000,"
        "BorderStyle=4,Outline=1,Shadow=0,MarginV=35"
    )

    bg_music = "assets/bg_music.mp3"
    if os.path.exists(bg_music):
        run_cmd([
            "ffmpeg", "-y",
            "-i", raw_video,
            "-stream_loop", "-1", "-i", bg_music,
            "-filter_complex",
            f"[0:v]subtitles=output/subtitles.srt:force_style='{sub_style}'[v];"
            f"[1:a]volume=0.12[bg];[0:a][bg]amix=inputs=2:duration=first[a]",
            "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "21",
            "-c:a", "aac", "-b:a", "192k", "-shortest", final_video
        ])
    else:
        run_cmd([
            "ffmpeg", "-y", "-i", raw_video,
            "-vf", f"subtitles=output/subtitles.srt:force_style='{sub_style}'",
            "-c:v", "libx264", "-preset", "fast", "-crf", "21",
            "-c:a", "copy", final_video
        ])

    print("3/3 جاري تصميم الصورة المصغرة...")
    create_thumbnail(script.get("thumbnail_text", script.get("title", "")))
    print(f"\nتم إنتاج الفيديو النهائي بنجاح: {final_video}")
    print("والصورة المصغرة: output/thumbnail.jpg")

def create_thumbnail(text: str):
    frame_path = "output/thumb_base.jpg"
    first_clip = "output/processed/clip_01.mp4"
    run_cmd(["ffmpeg", "-y", "-ss", "00:00:02", "-i", first_clip, "-vframes", "1", frame_path])

    img = Image.open(frame_path).convert("RGB").resize((1280, 720))
    img = ImageEnhance.Brightness(img).enhance(0.55)
    img = ImageEnhance.Contrast(img).enhance(1.2)
    draw = ImageDraw.Draw(img)

    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        display_text = get_display(arabic_reshaper.reshape(text))
    except ImportError:
        display_text = text

    font_path = next((fp for fp in ["C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"] if os.path.exists(fp)), "")
    font = ImageFont.truetype(font_path, 72) if os.path.exists(font_path) else ImageFont.load_default()

    bbox = draw.textbbox((0, 0), display_text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x, y = (1280 - tw) / 2, (720 - th) / 2

    draw.text((x + 4, y + 4), display_text, font=font, fill=(0, 0, 0))
    draw.text((x, y), display_text, font=font, fill=(255, 215, 0))
    img.save("output/thumbnail.jpg", quality=95)

if __name__ == "__main__":
    assemble_video()