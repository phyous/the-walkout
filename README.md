# The Walkout

A version of the "Lil Yachty walks out on stage" meme with me swapped in for the performer, made for my first day at a new job. The clip runs about 32 seconds: the swap covers the first 27.75 seconds, then it cross-fades to an end card that reads "Day One".

Result: https://the-walkout.agent-alpha.workers.dev

This repo is the code that made it. It is a set of small single-purpose scripts that were written in one evening and tuned to one clip, not a general tool. Timings, crop paths and colour thresholds are hard-coded. The scripts are short enough to read in full, and the section on running it yourself lists what you would have to retune.

## Pipeline

All scripts run from the repo root and read and write `src/`, `me/`, `gen/`, `work/` and `out/`.

1. **Reference images: `gen.py` + `jobs.json`.** Each job in `jobs.json` has an id, a prompt, a list of reference images and an aspect ratio. `gen.py` runs each job through the Codex CLI (`codex exec` with `-i` reference images), asks it to generate one image and copy the PNG to `gen/<id>.png`. Jobs run in parallel (`PAR` env var, default 4), each attempt has a 600 second timeout, and a job gets up to three attempts. Existing outputs are skipped. The jobs build up from an outfit sheet (`sheet`) to full-body front and back references (`ref_full`, `ref_back`, `ref_front_py`) and a waist-up portrait (`ref_waist`); later jobs take earlier outputs as references. `backstage`, `dance` and `hype` are concept stills that recreate frames of the source clip.

2. **Body swap: `swap.py`.** Uploads a driving video and one reference image to fal.ai and runs Wan 2.2 Animate in "replace" mode (`fal-ai/wan/v2.2-14b/animate/replace`, 20 steps, fixed seed), then downloads the result. Usage: `swap.py <video> <ref_image> <out.mp4> [480p|720p]`.

3. **Tracking: `track.swift`, `faces.swift`.** Two small Apple Vision command-line tools. `track` prints the largest human box and face box (with yaw) for every JPEG in a directory, as JSON lines. `faces` prints every face box and yaw for a list of image files; `blendfs.py` calls it as `work/faces`.

4. **Face zooms: `zoom.py`.** For the three stretches where the face is toward the camera (segments A, B and C in `SEGS`), it interpolates hand-set head-position keyframes, smooths the path, cuts a 960x540 crop that follows the head, and upscales it to 1280x720. That is a 2x zoom on the face. It writes `work/zoom_<seg>.mp4` plus `work/zoom_<seg>.json` with the per-frame crop boxes. Each zoom clip then goes through `swap.py` like the full clip did.

5. **Face identity: `fsall.py`, `fsdark.py`, `blendfs.py`.** `fsall.py` splits the zoom renders into frames and runs each one through `fal-ai/face-swap` against a real face photo (`work/fs/face.png`), ten at a time, marking frames where no face was detected. `fsdark.py` retries those after a gamma lift and restores the tone curve afterwards. `blendfs.py` then blends each swapped frame into the zoom render only inside a feathered ellipse around the subject's head, only when Vision finds a face near the expected head position with yaw at most 0.7, and never on frames with no detection. Output: `out/zoom_<seg>_fs.mp4`.

6. **Composite: `composite.py`.** Upscales the full-frame swap to 1080p and pastes the zoom renders back at their crop boxes through a feathered rectangular mask, with eight-frame fades at the ends of each segment. During the head-bowed stretch (3.45 to 5.65 seconds) it keeps the base render.

7. **Touch-ups: `facelift.py`, `hairfix.py`, `printpy.py`.** `facelift.py` lifts crushed shadows on the face for a backlit half second. `hairfix.py` recolors washed-out grey pixels where the original performer's hat was. `printpy.py` handles the shirt text: on back-facing frames it finds the shirt by colour, takes its convex hull, inpaints away whatever pale marks the video model drew inside it, and prints clean text from a font, scaled to the shirt width, smoothed over time, masked by the hull so arms occlude it, and shaded by the local lighting.

8. **Finish: `cards.py`, `compose.sh`.** `cards.py` draws the end card and a caption-bar background. `compose.sh <video> <outprefix>` scales to 1080p, cross-fades into the end card at 27.75 seconds, adds the audio track with a fade-out, and writes `<outprefix>_16x9.mp4` plus a 1080x1350 `<outprefix>_meme.mp4` with the caption bar on top.

9. **Serving: `serve.py`, `public/`.** `serve.py` is a static file server for `site/` with HTTP Range support, because Safari on iOS will not seek an mp4 without it. It binds to `127.0.0.1:8807` (port is the first argument). `public/` holds the page and `wrangler.jsonc` used for the public copy on Cloudflare Workers static assets.

`faceswap.py` and `fsimg.py` are earlier face-swap experiments (whole video, and a handful of images). They are not part of the final chain.

## Requirements

- macOS. The tracking tools use Apple Vision, and `cards.py` and `printpy.py` load system fonts from `/System/Library/Fonts`.
- Python 3.9+ with `fal-client`, `numpy`, `pillow` and `opencv-python`.
- `ffmpeg` and `ffprobe` on the PATH, and `zsh` for `compose.sh`.
- Xcode command line tools (`swiftc`) to build the two Vision tools.
- The Codex CLI, logged in, for `gen.py`. The model name is hard-coded in `gen.py`; any image generator that accepts reference images can stand in if you write to `gen/<id>.png` yourself.
- Node and `wrangler`, only if you deploy `public/` to Cloudflare.

Keys are read from the environment. Nothing is read from a file.

| Variable | Used by |
| --- | --- |
| `FAL_KEY` | `swap.py`, `fsall.py`, `fsdark.py`, `fsimg.py`, `faceswap.py` |
| `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN` | `wrangler deploy` in `public/` (or use `wrangler login`) |
| `PAR` | optional, parallel image jobs in `gen.py` (default 4) |

The Codex CLI uses its own login.

## Cost and time

The whole project cost about $11 on fal, including a 480p test, two full 720p passes (the outfit changed between them) and the zoom renders.

- Wan 2.2 Animate replace: about $0.04 per second of video at 480p and $0.08 per second at 720p. At those rates one 32 second pass is about $1.30 at 480p or $2.60 at 720p, and the three zoom clips (10.9 seconds in total) add about $0.90.
- `fal-ai/face-swap`: about $0.001 per image, so about $0.26 for the 264 zoom frames.

It is slow. In my runs the 32 second clip took about 19 minutes at 480p and about 49 minutes at 720p, and the 7 second zoom clip took about 18 minutes. Check the look at 480p before paying for 720p.

## Running it with your own photos and clip

Create the working directories and add your inputs:

```sh
mkdir -p src me gen out work/fs
cp /path/to/your/clip.mp4 src/walkout.mp4      # the scripts assume 1920x1080 at 23.976 fps
cp /path/to/face1.jpg me/face_a.jpg            # two or three clear photos of the subject's face
cp /path/to/face2.jpg me/face_b.jpg
cp /path/to/face3.jpg me/face_c.jpg
cp /path/to/face_crop.png work/fs/face.png     # sharp, front-facing crop for the face swap
```

`compose.sh` also expects the audio at `work/audio_clean.m4a`. Extract it from your clip or supply your own track.

Generate the references. Three of the concept jobs use frames of the clip as scene references, and later jobs depend on earlier outputs, so run them in stages:

```sh
for t in 1.5 4.5 25.5; do ffmpeg -ss $t -i src/walkout.mp4 -frames:v 1 -q:v 2 work/f_$t.jpg; done
python3 gen.py sheet backstage dance hype
python3 gen.py ref_full
python3 gen.py ref_back ref_back_b
python3 gen.py ref_front_py ref_front_py_b
python3 gen.py ref_waist ref_waist_b
```

Edit the outfit and the text in `jobs.json` first. The `_b` jobs are deliberate duplicates; keep whichever attempt looks better.

Swap the body, cheaply first:

```sh
export FAL_KEY=...
python3 swap.py src/walkout.mp4 gen/ref_front_py.png out/swap_480_test.mp4 480p
python3 swap.py src/walkout.mp4 gen/ref_front_py.png out/swap_720.mp4 720p
```

Build the Vision tools and, if you want tracking data to pick keyframes from, run the tracker over the frames:

```sh
swiftc -O track.swift -o work/track
swiftc -O faces.swift -o work/faces
mkdir -p work/frames && ffmpeg -i src/walkout.mp4 -q:v 2 work/frames/%04d.jpg
work/track work/frames > work/track.jsonl
```

Set `SEGS` in `zoom.py` to the stretches where the face is toward the camera. Each keyframe is `(seconds, x, y)` for the head, as fractions of the frame. Then render the zooms and fix the faces. The zoom clips can use the same reference image as the full clip, or a closer one such as `ref_waist`:

```sh
python3 zoom.py
for s in A B C; do python3 swap.py work/zoom_$s.mp4 gen/ref_front_py.png out/zoom_$s.mp4 720p; done
python3 fsall.py
python3 fsdark.py
python3 blendfs.py
```

Composite, touch up, and finish:

```sh
python3 composite.py out/swap_720.mp4 out/final_base.mp4
python3 facelift.py  out/final_base.mp4 out/final_fl.mp4
python3 hairfix.py   out/final_fl.mp4 out/final_hf.mp4
python3 printpy.py   out/final_hf.mp4 out/final_py.mp4
python3 cards.py
./compose.sh out/final_py.mp4 out/walkout
cp out/walkout_16x9.mp4 site/walkout.mp4 && python3 serve.py
```

`printpy.py <in> <out> --debug N` writes a single frame, which is the quick way to check the shirt detection and text placement.

Things that are hard-coded to my clip and outfit, and that you will need to change:

- Frame rate (24000/1001) and frame size (1920x1080), in most scripts.
- The segment times and head keyframes in `zoom.py`. The segment names A, B and C are also assumed by `fsall.py`, `blendfs.py` and `composite.py`.
- The time windows in `composite.py`, `facelift.py`, `hairfix.py` and `printpy.py` (`BACK`), and the cross-fade time `XF` in `compose.sh`.
- The shirt colour range and the printed text (`TEXT`) in `printpy.py`. The detection is an HSV hue range for a blue-purple shirt.
- The hair tone constants in `hairfix.py`.
- The caption and end-card text in `cards.py`.
- `site/index.html` sets `<base href="/walkout/">` because it sat behind a reverse proxy at that path, and it expects four stills (`s1.jpg` to `s4.jpg`) next to the video. Remove the base tag to serve it from the root. `public/site/index.html` expects a poster image and 720p and 1080p encodes that were made by hand with ffmpeg.

## What's not in the repo

- The source clip. Bring your own as `src/walkout.mp4`.
- The song and all other audio.
- My photos, and every generated image, frame, crop and render that shows a face.
- API keys and account ids.
- Build products and run output: the compiled Vision tools, tracking data, crop-box JSON, logs.

You need the rights to whatever clip and music you use, and the consent of whoever you put in it. This was a one-off joke made with my own face. Treat anything you make with it the same way.

## What I learned

1. **The video model renders small faces too soft to work with.** In the opening shot the tracker measured the face at about 5% of the frame height. At 720p the model's version of it is a blur, and the face-swap endpoint did not find a face in the full frames at all. Rendering the same moments again as a 2x crop that follows the head gives the model four times the pixels for the face, and those renders were sharp enough to detect and swap. That is why `zoom.py` and `composite.py` exist.

2. **Text on clothing does not survive the video model.** An earlier outfit had a printed graphic and the model turned it into noise; even three plain characters came out only mostly legible. The fix was to stop asking: `printpy.py` erases whatever the model drew on the shirt back and prints the text from a real font, tracked to the shirt.

3. **Image generation calls hang, so run two.** Roughly one call in three stalled instead of failing. `gen.py` has a timeout and retries, but waiting ten minutes to find out is slow, so the reference jobs in `jobs.json` come in identical pairs (`ref_back` and `ref_back_b`, and so on) that run in parallel.

4. **A face swap will swap every face it finds.** The festival crowd and crew have faces too. `blendfs.py` picks the one face near where the subject's head should be, requires it to be roughly facing the camera, and blends in only a feathered ellipse around it. Where the detector finds nothing, the frame is left alone.

5. **Some frames are not worth fixing with the model.** The head-bowed stretch came back from the zoom render with grey hair where the original performer's hat had been, so `composite.py` keeps the base render there and `hairfix.py` recolors the grey. For frames where the face swap found no face, the gamma-lift retry in `fsdark.py` recovered 2 of 50. The rest are mostly frames where the subject is turning away or backlit.

6. **Hand-set keyframes beat raw tracking.** `track.swift` gives per-frame boxes, but on a small, fast-moving figure they jitter, and a jittering crop makes a jittering render. The crop path in `zoom.py` is about thirty hand-set keyframes, interpolated and smoothed with a Gaussian, and `printpy.py` smooths the shirt geometry the same way.
