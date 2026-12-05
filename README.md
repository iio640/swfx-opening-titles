# SWFX opening titles

A Python generator for cinematic opening title cards in a steel and Cinzel treatment, paced like early 1980s credit cards. It writes a still PNG for each card and a 1920x1080, 24 fps H.264 sequence with silent AAC.

The bundled example is a 28 second fan-made tribute open for *Kingdom Come: The Cave*, including an on-screen credit to Mark Waid and Alex Ross. It is typography only: no comic art is included.

Built by SWFX with Grok Bot.

![Card 1](docs/card_01.jpg)

## Setup

You need Python 3.10+, FFmpeg, NumPy and Pillow.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 make_opening_titles.py
```

Stills and `opening_titles.mp4` are written to `out/` by default. Override with `OUT_DIR`. The Cinzel variable font ships in `fonts/`; point `FONT_PATH` at another OFL file if you like.

```bash
OUT_DIR=./out FONT_PATH=fonts/Cinzel-VariableFont_wght.ttf python3 make_opening_titles.py
```

A compact preview of a previous render is in `docs/opening_titles_preview.mp4`.

## Customise

Edit the `CARDS` list in `make_opening_titles.py` to change copy, hold lengths, and type size. Timing is in frames at 24 fps. Styles are `steel` (chrome gradient fill) and `grey`.

This is a fan-made tribute. *Kingdom Come* and related names are trademarks of their owners. The script does not include any comic or film artwork.

## Tech stack

Python, Pillow, NumPy, FFmpeg, Cinzel (SIL OFL).

## License

MIT for the code. Cinzel is under the SIL Open Font License (see `fonts/OFL.txt`).
