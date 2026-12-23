---
name: p-editor
description: Turns raw photos/videos the user has dropped into their "P-editor Media" folder into one finished, ready-to-share social media post (a rendered vertical video Reel or an edited image/graphic) using ffmpeg and Pillow. Always use this skill whenever the user says things like "make a post," "build me a post," "turn this footage into a Reel," "edit my media into a post," "P-editor," or hands off raw clips/photos wanting a finished post back — even if they don't name the skill or spell out exactly what they want first. This skill is for producing the actual finished media FILE, not for writing captions/copy alone or for planning a content calendar — those are separate tasks.
---

# P-editor

The user is not a video editor and doesn't want to become one. They drop raw phone footage and
photos into one folder; this skill turns that raw material into a finished post, the same way
handing footage to an editor would work — except the "editor" asks a few quick questions first,
then does the work.

## Where the media lives

The inbox folder is a subfolder called **`P-editor Media`** inside the user's connected "Content
Creator" project folder (check the current session's connected-folder context for the exact
root path). Finished posts also get written back
into a **`P-editor Media\Finished Posts`** subfolder there.

1. Use `device_list_dir` on the `P-editor Media` folder to see what's in it.
2. If the folder doesn't exist yet or is empty, tell the user to drop their photos/videos into that
   exact folder and stop — don't guess at media that isn't there, and don't try to create the
   folder yourself.
3. Use `device_stage_files` to pull the relevant files into the cloud workspace before doing
   anything else. Everything downstream happens on the staged copies.
4. Run `ffprobe -v quiet -print_format json -show_format -show_streams <file>` on each staged
   video to learn its real duration and resolution before deciding trim points — don't guess.

## Always ask before building

Never render anything on the first message. A finished video takes real time to produce, and
guessing wrong wastes it — a 30-second question round is cheaper than a re-render. Use
`AskUserQuestion` to cover, in one pass:

1. **Who is this for?** the user's own business, or a specific client. If it's a client, a quick
   glance at `Leads_CRM.html` / `CLAUDE.md` in the project folder gives you the right name and
   tone to work with.
2. **What kind of post?** Default to whatever the media suggests — video clips in the folder
   lean toward a Reel, photos-only leans toward a still image/graphic, a mix of both leans
   toward a combined video — but say what you're defaulting to and let the user override it rather
   than silently assuming.
3. **The vibe.** A couple of adjectives is enough ("energetic," "calm/informational," "before
   and after," "quote card"). This mostly steers caption style and layout choice below.
4. **Caption text, if any.** What it should say, and roughly where (top/center/bottom). Keep
   it short — this renders as on-screen text, not a paragraph, and short punchy hooks perform
   better anyway (see `Content_Playbook.md` if it's in the project folder: hook-first, 15–30s
   sweet spot for Reels).
5. **Music, for video posts.** Ask if the user wants to upload a track (it should already be in the
   `P-editor Media` folder, or they can add it and say so). Be upfront that this skill can only
   use a music file the user actually provides — it has no access to a trending-audio library, so
   it can't pull one in for them.

Don't turn this into a long form — one `AskUserQuestion` call covering these should be enough
for a normal post. Skip a question only when the answer is already obvious from the folder
contents and the conversation (e.g. only one photo in the folder → don't ask "how many
photos?").

## Building the post

Two bundled scripts do the actual rendering — use them rather than hand-writing ffmpeg or
Pillow calls, since they already handle the fiddly parts (safe text escaping, wrapping captions
to fit the frame, center-cropping to the right aspect ratio, mixing audio without truncating the
video). Write a JSON spec file, then run the script on it.

### Video posts — `scripts/build_video.py`

```
python3 scripts/build_video.py spec.json
```

Spec format:

```json
{
  "output": "/tmp/example_pizza_reel.mp4",
  "width": 1080,
  "height": 1920,
  "fps": 30,
  "items": [
    {
      "type": "video",
      "path": "/tmp/uploads/clip1.mp4",
      "trim_start": 1.5,
      "trim_end": 9.0,
      "keep_audio": true,
      "caption": {"text": "Fresh dough, every morning", "position": "bottom", "style": "outline"}
    },
    {
      "type": "image",
      "path": "/tmp/uploads/storefront.jpg",
      "duration": 2.5,
      "caption": {"text": "NOW OPEN", "position": "center", "style": "yellow"}
    }
  ],
  "music": {"path": "/tmp/uploads/song.mp3", "volume": 0.35}
}
```

- `width`/`height`: use `1080x1920` for a Reel/Story (9:16), `1080x1080` for a square feed post.
  Every clip and photo gets center-cropped to fill this frame — there's no letterboxing.
- `items`: the sequence, in order. `"type": "video"` needs `trim_start`/`trim_end` in seconds
  (from `ffprobe`, not guessed); `"type": "image"` needs `duration` in seconds (2–3s is typical).
  `keep_audio` (video items only, default true) — set it `false` for a clip you only want
  visually, e.g. b-roll you're covering with music instead.
- `caption` (optional, per item): `text`, `position` (`top`/`center`/`bottom`), `style`
  (`outline` = white text with a black outline, readable on anything, the safe default;
  `yellow` = bold yellow with a black outline, good for a punchy call-out; `blackbar` = white
  text on a solid dark bar, good when the footage behind it is busy or bright). Keep each
  caption to roughly one short sentence — it wraps automatically, but a wall of text on a
  vertical video looks bad no matter how it's wrapped.
- `music` (optional): looped/trimmed automatically to match the finished video's length and
  mixed under any per-clip audio you kept. `volume` around `0.25–0.4` keeps it under dialogue;
  push it higher for b-roll with no kept audio.

Trim smart: per `Content_Playbook.md`'s own advice (when that file is present in the project),
short-form Reels land best at 15–30 seconds total with the strongest moment first. Add up your
planned `items` durations before rendering and sanity-check the total.

### Image posts — `scripts/build_image_post.py`

```
python3 scripts/build_image_post.py spec.json
```

Spec format:

```json
{
  "output": "/tmp/grand_opening.png",
  "width": 1080,
  "height": 1350,
  "layout": "single",
  "images": ["/tmp/uploads/storefront.jpg"],
  "caption": {"text": "Grand opening this Saturday!", "position": "bottom", "style": "blackbar"}
}
```

- `width`/`height`: `1080x1350` (4:5) or `1080x1080` (1:1) both work well as IG feed posts;
  `1080x1920` for a Story-style image.
- `layout`: `"single"` (one photo, full frame), `"side_by_side"` (two photos split
  vertically), `"before_after"` (two photos stacked with BEFORE/AFTER labels baked in),
  `"grid"` (up to four photos, 2×2).
- `caption`: same `text`/`position`/`style` options as the video spec above.

### Picking image vs. video vs. mixed

If the folder has both photos and clips and the user wants them combined into one post, that's
still a **video** build — pass the photos into `build_video.py`'s `items` list as `"type":
"image"` entries interleaved with the video clips, rather than trying to bolt a still image
onto a `build_image_post.py` output.

## Delivering and revising

1. Deliver the finished file with `SendUserFile`.
2. Write it back to the user's device with `device_commit_files`, into `P-editor Media\Finished
   Posts\`. Use a clear filename (e.g. `ExamplePizza_Reel_2026-07-01.mp4`) rather than the
   spec's generic output name.
3. Say plainly that it's done, and ask if they want any changes — don't just drop the file and
   move on. Something like: "Here's the post — let me know if you want anything changed
   (different trim, swap the music, change the text, whatever)."
4. If the user asks for a change, edit the JSON spec (not the whole conversation from scratch) and
   re-run the same script, then redeliver. Keep looping on their feedback — there's no fixed
   number of revision rounds — until they say something like "looks good," "that's it," or
   "ship it."

Never expose the ffmpeg/Pillow/JSON mechanics to the user in chat — describe what you're doing in
plain terms ("trimming that first clip down," "swapping in the yellow text," "adding your
music under it"), matching the plain-English, no-jargon tone already established in the
project's `CLAUDE.md`.

## Things that will trip you up if you skip them

- **Always `ffprobe` before trimming.** Guessing a clip's length and setting `trim_end` past
  its actual duration produces a shorter segment than intended with no error — verify first.
- **Stage files before processing, never process the read-only uploads copy in place** if a
  script needs to read *and* the environment marks that path read-only; write outputs to
  `/tmp` or another working directory instead.
- **Keep captions short.** The wrapping logic will fit a paragraph onto a 1080px-wide frame if
  you ask it to, but it'll look cramped and be unreadable at Reel speed. Push back gently on a
  long caption and suggest trimming it, the same way a real editor would.
- **Don't invent a folder path.** If `device_list_dir` fails because `P-editor Media` doesn't
  exist, that means the user hasn't created it yet — tell them the exact path to create and drop
  files into, don't try to work around it.
