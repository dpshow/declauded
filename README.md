# What the Claude?! — the holiday song

The Dog & Pony Show's 2026 holiday song, as a one-page sing-along: the player,
with the lyric scrolling underneath and the words lighting up as they are sung.

**Live at https://dpshow.github.io/declauded/**

Plain static HTML, CSS, JavaScript and media: no framework, no third-party
scripts, no cookies, no analytics. Served by GitHub Pages from the root of
this repository. Separate from the D&P website on purpose.

## Changing it

`index.html` is generated. Edit `_tools/molde.html`, then from this folder:

    python3 _tools/build.py

If the song or the lyric changes:

1. Replace the audio: `ffmpeg -i "What The Claude.m4a" -map 0:a:0 -c:a aac -b:a 160k -ar 48000 -movflags +faststart -map_metadata -1 what-the-claude.m4a`
2. Pull Suno's timed lyric out of the same file: `ffmpeg -i "What The Claude.m4a" -map 0:s:0 _src/letra.srt`
3. Make the 16 kHz copy whisper reads: `ffmpeg -i "What The Claude.m4a" -map 0:a:0 -ac 1 -ar 16000 _src/voz16k.wav`
4. `python3 _tools/transcreve.py` (whisper large-v3-turbo, word timestamps)
5. `python3 _tools/alinha.py` (Suno's words and line times, whisper's word times)
6. `python3 _tools/build.py`

## The THANK YOU! on the sign

The clean film came with the ringmaster's sign blank. `_tools/placa.py` finds
the sign's four corners in every frame and lays `_src/thank-you.png` into it
in perspective, only where there is paper (hands and bow stay in front):

    python3 _tools/placa.py "Post Christmas - Clean Loop.mp4" _src/thank-you.png _src/troupe-master.mp4
    ffmpeg -i _src/troupe-master.mp4 -an -vf crop=1080:900:0:200 -c:v libx264 -preset slow -crf 23 -pix_fmt yuv420p -movflags +faststart troupe.mp4
    ffmpeg -i _src/troupe-master.mp4 -frames:v 1 -vf crop=1080:900:0:200 -c:v libwebp -quality 80 troupe.webp

## Files

- `what-the-claude.m4a`: the song, AAC 160k
- `troupe.mp4`, `troupe.webp`: the troupe behind the player (Post Christmas - Clean Loop.mp4, with THANK YOU! on the sign, cropped to 1080×900 from y=200, no sound) and its first frame
- `share.jpg`: the 1200×630 link preview
- `fonts/`: Big Shoulders and Onest, SIL Open Font License 1.1
