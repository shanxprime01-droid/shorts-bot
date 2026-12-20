import os, re, random, asyncio, subprocess, requests, feedparser, edge_tts
from urllib.parse import quote

KEY = os.getenv("PEXELS_KEY", "")
PLAN = [("Hindi (Devanagari script)", "hi-IN-SwaraNeural"),
        ("English", "en-IN-NeerjaNeural"),
        ("Hindi (Devanagari script)", "hi-IN-MadhurNeural")]

def run(c): subprocess.run(c, check=True, capture_output=True)

def dur(f):
    o = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
        "-of","csv=p=0",f], capture_output=True, text=True).stdout
    return float(o)

def ts(t):
    h,m,s = int(t//3600), int(t%3600//60), t%60
    return f"{h:02}:{m:02}:{s:06.3f}".replace(".",",")

def topics():
    f = feedparser.parse("https://trends.google.com/trending/rss?geo=IN")
    t = [e.title for e in f.entries][:10]
    return random.sample(t, 3) if len(t) >= 3 else ["AI tools","Space facts","Money tips"]

def script(topic, lang):
    p = (f"Write a 6-sentence YouTube Shorts script in {lang} about: {topic}. "
         "Hook first. One sentence per line. No emojis, no headings, no numbering.")
    try:
        r = requests.get("https://text.pollinations.ai/"+quote(p), timeout=90).text
        L = [re.sub(r"^[\-\*\d\.\s]+","",x).strip() for x in r.split("\n")]
        L = [x for x in L if len(x) > 8][:8]
        if len(L) >= 3: return L
    except Exception: pass
    return [f"{topic} is trending today.", "Here is what you should know.", "Follow for more."]

def background(topic, i):
    if KEY:
        try:
            r = requests.get("https://api.pexels.com/videos/search",
                params={"query": topic, "orientation":"portrait", "per_page":5},
                headers={"Authorization": KEY}, timeout=30).json()
            for v in r.get("videos", []):
                fl = [x for x in v["video_files"] if x["height"] >= 1280]
                if fl:
                    open(f"bg{i}.mp4","wb").write(requests.get(fl[0]["link"]).content)
                    return ["-stream_loop","-1","-i",f"bg{i}.mp4"]
        except Exception: pass
    return ["-f","lavfi","-i","color=c=0x1b2a49:s=1080x1920:r=30"]

async def make(i, topic, lang, voice):
    lines = script(topic, lang)
    parts, srt, t = [], [], 0.0
    for n, s in enumerate(lines):
        f = f"a{i}_{n}.mp3"
        await edge_tts.Communicate(s, voice).save(f)
        d = dur(f); parts.append(f)
        srt.append(f"{n+1}\n{ts(t)} --> {ts(t+d)}\n{s}\n"); t += d
    open(f"l{i}.txt","w").write("".join(f"file '{p}'\n" for p in parts))
    run(["ffmpeg","-y","-f","concat","-safe","0","-i",f"l{i}.txt","-c","copy",f"v{i}.mp3"])
    open(f"s{i}.srt","w",encoding="utf-8").write("\n".join(srt))
    sty = "FontName=Noto Sans Devanagari,FontSize=14,Bold=1,Alignment=2,MarginV=300,Outline=2"
    vf = ("scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
          f"subtitles=s{i}.srt:force_style='{sty}'")
    os.makedirs("out", exist_ok=True)
    run(["ffmpeg","-y",*background(topic,i),"-i",f"v{i}.mp3","-vf",vf,"-map","0:v",
         "-map","1:a","-t",str(t),"-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",
         f"out/video{i+1}.mp4"])
    open(f"out/video{i+1}.txt","w",encoding="utf-8").write(
        f"{topic} #shorts #reels #trending #viral")

async def main():
    for i,(tp,(lg,vc)) in enumerate(zip(topics(), PLAN)):
        await make(i, tp, lg, vc)
asyncio.run(main())
