# Skin pictures

These Pillow drawings make the pictures of the skins in `src/music_bot/assets/skins`:
the Hi-Fi deck's wood and VU meters and the synthwave sunset.
The program only reads the finished PNG files, so this is needed only to redraw them.

Needs Python with Pillow and numpy, and the Inter, DejaVu and IPA Gothic fonts (the paths are
in `kit.py`; they are where Debian and Ubuntu put them). From this folder:

    python make_assets.py ../../src/music_bot/assets/skins
