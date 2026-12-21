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

## The film behind the player

`troupe.mp4` comes from `Post Christmas - Thank You Glow Loop.mp4` (the
designer's own cut: no type, no logo, THANK YOU! on the sign with a glow):

    python3 _tools/filme.py "Post Christmas - Thank You Glow Loop.mp4"   # writes troupe.mp4 + troupe.webp

`filme.py` flattens the film's vignette along its sides and top so the frame lands on one colour, and encodes in BT.709 (tagged) so the browser shows the colours as written. The glow behind it in the page (`.gg__band::before`, #57040b) was matched on screen, since video and CSS colour go through different colour management.

`_tools/placa.py` is the earlier route, kept in case it is needed again: it
tracks the sign's corners frame by frame and lays a PNG onto a blank sign.

## Files

- `what-the-claude.m4a`: the song, AAC 160k
- `troupe.mp4`, `troupe.webp`: the troupe behind the player (Post Christmas - Thank You Glow Loop.mp4, cropped to 1080×900 from y=200, no sound) and its first frame
- `share.jpg`: the 1200×630 link preview
- `fonts/`: Big Shoulders and Onest, SIL Open Font License 1.1

## O e-mail (`email/`)

Preview: https://dpshow.github.io/declauded/email/ — logo no topo, a arte do post em fatias, a trupe animada em GIF e o botão vermelho (o do player) para a música. Claro e escuro lado a lado: https://dpshow.github.io/declauded/email/modos.html

```bash
python3 email/_tools/fatias.py                      # corta Post Christmas.jpg e desenha o botão
python3 email/_tools/gif.py "<Thank You Glow Loop.mp4>" email/img/02-trupe.gif 12 24 640 3
python3 email/_tools/redes.py                       # ícones das redes, do sprite da página
python3 email/_tools/monta.py                       # natal.mjml -> index.html (preview)
python3 email/_tools/monta.py --mailchimp           # depois de subir as imagens no Content Studio
```

- `gif.py` calibra a cor do vídeo pela arte (o vídeo decodifica mais escuro) e só redesenha o que se move: ~3 MB.
- `borda.py` aplaina a vinheta da arte nas laterais (o fundo cai exatamente no #3e020a na borda) e o `gif.py` funde as primeiras e últimas linhas do GIF na arte: sem isso a coluna aparecia como uma caixa mais clara.
- No Outlook de desktop o GIF fica parado no primeiro quadro, que funciona sozinho.

## The film page (`film/`)

Live at https://dpshow.github.io/declauded/film/ — the music video (WTC_Main.mp4 from After Effects) in a card, with the same lyric lighting up underneath on the video's clock. Sister of film.dpshow.com (Thanksgiving).

- Template `_tools/molde-filme.html`, built by `python3 _tools/build_filme.py`. Fonts, icons and the entrance come from the song page's template, so there is one copy of each.
- The lyric is `_src/letra.json` shifted by 0.02 s: the video's soundtrack was cross-correlated with the song and sits that much later all the way through.
- Web version of the video (88 MB, under GitHub's 100 MB file limit):
  `ffmpeg -i WTC_Main.mp4 -c:v libx264 -preset slow -b:v 2900k -pass 1 -an -f null /dev/null`
  then `ffmpeg -i WTC_Main.mp4 -c:v libx264 -preset slow -b:v 2900k -maxrate 6000k -bufsize 12000k -pass 2 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 160k -movflags +faststart -map_metadata -1 film/what-the-claude.mp4`
- `poster.webp` and `share.jpg` are the frame at 2:30 (Santa and the ringmaster under the big top).

## Email, option B (`email/circo.html`)

Same email, with the film's big-top scene (Santa and the ringmaster raising their hats, 2:28–2:31) in place of the troupe art: `python3 email/_tools/circo.py` makes `img/02b-circo.gif` (640×496, 3 s loop at 10 fps, 1.8 MB, candy-cane frame, play chip on the bottom border; the tent above the banner is a still extension made once with Nano Banana 3, `email/_src/circo-topo-estendido.png`) and `img/fio-bengala.png`, the candy-stripe line over the footer, then `python3 email/_tools/monta.py --circo` (add `--mailchimp` for `mailchimp/mailchimp-circo.html`). Preview: https://dpshow.github.io/declauded/email/circo.html
