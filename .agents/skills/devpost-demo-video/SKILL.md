---
name: devpost-demo-video
description: Creates a complete Devpost hackathon demo video (screen recording + AI voiceover + captions) from the current project. Use when the user asks for a demo, pitch or presentation video for a hackathon submission.
---

# Devpost Demo Video Skill

Goal: out/demo.mp4 (1080p, 16:9, under 3 min, under 100 MB) with screen-recorded walkthrough, synced AI voiceover and burned-in captions. Free tools only: Playwright, edge-tts, ffmpeg.

## Step 0: Context
Read README, package.json and main source. Identify problem, user, features, stack, what is unique. Start the app; create a demo account and synthetic sample data if needed. Ask the user only if the run command or URL cannot be found.

## Step 1: Script (video/script.json + out/script.txt)
Follow the segment plan the user gives. If none, use: hook, solution, live demo, tech, impact. About 130 words per minute. Short sentences, no filler. Each segment: id, text, actions (goto, click, type, scroll, wait). Never invent numbers or features: only state what the app really does, and only use metrics measured from the real app.

## Step 2: Voiceover
pip install edge-tts playwright --break-system-packages && playwright install chromium
Per segment: edge-tts --voice en-US-AndrewNeural --text "<text>" --write-media video/audio/<id>.mp3
Measure duration: ffprobe -v error -show_entries format=duration -of csv=p=0 <file>

## Step 3: Record (video/record.py)
Playwright sync API, record_video_dir="video/raw", 1920x1080. Run actions slowly: visible cursor, readable typing, smooth scrolling. Pad each segment to audio duration + 0.4s. Save start offsets to video/timeline.json.

## Step 4: Merge
ffmpeg: place each mp3 at its offset, burn captions (out/captions.srt), export H.264 + AAC to out/demo.mp4. Add music only if a royalty-free track exists, at low volume.

## Step 5: Verify
Duration under 3:00, audio in sync, no blank screens or error pages, size under 100 MB. Fix and re-render if needed. Report final path.
