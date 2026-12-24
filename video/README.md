# Demo video source

The video is a web page. [`video.html`](video.html) and [`scene.js`](scene.js) draw the picture for any second you ask for, [`textures.js`](textures.js) paints the props' maps, and [`music.py`](music.py) synthesises the soundtrack from scratch. There are no stock clips, samples or AI-generated images in it.

It is a **concept demo**: the props are drawn in code. Replace them with real GLBs from notebook 01 once those exist, and take the note off the corner.

You need Node, ffmpeg and Python with numpy and scipy.

```bash
npm install
npx playwright install chromium
npm run frames   # draws five still frames to check a change
npm run build    # draws all 1,800 frames, about 20 minutes on 2 cores
```

Text and timing are in `CUES` in `scene.js`, the camera path is in `K`, and the music runs at 120 bpm so a cut every half second lands on a beat.
