# Plan: from raw recording to published video (auto pipeline)

Status: `Idea` (plan only, nothing built). Written 2026-12-18 for Deejay.
Sits after ROADMAP Phase 1 and alongside the Phase 3 "Visual" ideas. Each stage below becomes its own
`spec/NNN-*.md` before any code, as `AGENTS.md` asks.

## The goal

Hand kvm (or Claude, through the kvm plugin) the files from a recording session and get back:

1. a compressed, edited video with **auto zooms** where you click and type, and optional
   **text-behind-subject** titles,
2. the video **uploaded to YouTube**,
3. a **blog post** written from it,
4. **announcement posts** for LinkedIn, X, WhatsApp and others.

Everything public (YouTube going public, the blog going live, every announcement) **waits for your yes**.
kvm and Claude prepare; you press publish.

Rule for every choice below: free and open source first. No paid API unless you choose it later.

---

## 1. What kvm does today (v0.4.0)

- Cuts pauses (FFmpeg, free), filler words and repeats (Gemini transcript, or local Whisper with no quota),
  plus an AI review that only suggests cuts. Cut by striking words in the Markdown transcript.
- One final encode: H.264 CRF 18 + AAC 256k, voice left untouched (the constitution's first rule).
- AI title + SEO pack (`_seo.txt`: description, tags, hashtags) and a timestamped Markdown transcript,
  all grouped in `kvm_output/<title>/`.
- Claude Code plugin with two skills: `clean-recording` and `kvm-lesson-edit`.
- Planned already: subtitles (item 5), burned captions (6), web API on a free Hugging Face Space (11).
  Phase 3 lists "auto zoom on cuts / cursor" as an idea, with the rule that visual effects run
  **after cuts, in the same final encode pass**.

So kvm already covers "edit" and half of "write the description". The new work is zoom, text effects,
compression presets, publishing, blog and announcements.

---

## 2. The pipeline, in run order

```
record (+ event log) ──► kvm clean (cuts, existing)
                         ──► zoom plan (events mapped through the cut list)
                         ──► text-behind-subject (optional)
                         ──► ONE final encode with compression preset
                         ──► pack: video, transcript, SEO, chapters, subtitles
                         ──► publish step (each part asks first):
                               YouTube upload (private) ─► you make it public
                               blog post draft ─► you publish
                               announcement drafts ─► you post / approve each
```

Design: every stage writes into the existing pack folder `kvm_output/<title>/` and records what it did
in a `manifest.json`. Stages can be re-run or resumed on their own (`kvm zoom`, `kvm publish youtube`,
`kvm announce` ...) and the Claude skill simply walks the manifest. A failed upload never forces a
re-render.

---

## 3. Auto zoom (the biggest win for a faceless channel)

Screen Studio style: zoom in smoothly where you click or type, hold, zoom back out.

### How to know where to zoom

| Option | How | Pros | Cons |
|---|---|---|---|
| **A. Log events while recording** (recommended) | Tiny `kvm rec-events` helper runs beside OBS and writes `events.jsonl`: mouse position, clicks, key bursts, with timestamps. Python `pynput` works on Windows, macOS and Linux. | Exact. Cheap to compute. Same idea Screen Studio and Screenize use. | You must start it with each recording (Claude or a hotkey can do that). Needs a clock sync: start it on the same second, or line up with a clap / first click. |
| B. Infer from the video | OpenCV: frame differences show where the screen changes; template match finds the cursor. | Works on old recordings, nothing extra to run. | Less accurate, slower, misses clicks that change nothing. |
| C. Use another open-source recorder | Screenize (Apache-2.0) plans zooms from clicks/typing, but is **macOS only and paused since May 2026**. OpenScreen (MIT) follows the cursor, **archived**, continued at getopenscreen/openscreen. | Nothing to build. | Not Windows-first, not part of kvm, no cut-list awareness. Fine to study, not to depend on. |

Recommendation: **A**, with B later as a fallback for old footage.

### Turning events into zooms (local code, no AI)

1. Map every event time through the cut list (cut times refer to the original, per AGENTS.md), and drop
   events that fall inside a cut.
2. Group clicks and key bursts that happen within ~1.5 s and close together into one "focus".
3. Each focus becomes a zoom: ease in ~0.5 s (smoothstep), hold, ease out. Defaults to tune:
   zoom 1.6x to 2x, minimum hold 1.5 s, gap before zooming out 1 s.
4. Typing: keys don't say where the caret is, so use the last click position as the target.
5. Clamp the zoom window to the frame edges; limit how fast the window can move to avoid motion sickness.
6. Preview like the cut preview: a list of zooms with times, keep or drop by number (constitution II:
   the user decides).

### Rendering

- FFmpeg `crop` with time expressions + `scale` back to output size, inside the existing single
  encode. `zoompan` is built for stills and handles video awkwardly.
- Long expression chains get unwieldy past ~50 zooms; fall back to `sendcmd` to feed crop values.
- Quality: zooming 2x on 1080p shows blur. Record at 1440p or 4K (or a high-DPI screen) for headroom.
- Audio is not touched, so the voice rules still hold.

---

## 4. Text behind the subject

The effect: cut the subject out, put text between the subject and the background.

The catch for you: there is no person on screen, so in a screen recording there is no subject to cut
out. Where it does fit:

| Use | Value for a faceless channel | Effort |
|---|---|---|
| **Thumbnails** (a still image) | High: thumbnails drive clicks | Low |
| Intro/title cards over B-roll (hands, desk, phone, objects) | Medium | Medium |
| Over the screen recording itself | Low (nothing to stand in front of) | n/a |

Open-source options:

| Tool | Licence | Notes |
|---|---|---|
| `rembg` (U2-Net, BiRefNet models) | MIT | Stills. Great for thumbnails, CPU is fine. |
| MediaPipe Selfie/Image Segmentation | Apache-2.0 | Fast on CPU, made for people. |
| SAM 2 | Apache-2.0 | Any object, video tracking, wants a GPU. |
| Robust Video Matting | GPL-3.0 | Good people mattes; GPL would affect kvm's MIT licence if bundled. |

Video render: write a lossless matte track (FFV1) first, then in the final encode: background,
`drawtext` title, foreground through `alphamerge`. Still one lossy encode.

Constitution check: principle II says "AI never edits the media". That was written about cuts. A
segmentation model drawing a matte is a visual effect, not a cut, but the wording should be amended
before this ships so the rule stays clear.

Recommendation: **thumbnails first** (`kvm thumb` makes 3 thumbnail options from frames + the SEO title),
video version later only if you start filming B-roll.

---

## 5. Compression

kvm already does one encode (CRF 18). Compression is a **preset on that same encode**, not a second pass,
so quality is never lost twice.

| Preset | Settings (starting point) | When |
|---|---|---|
| `master` (today) | H.264 CRF 18 | Archive copy |
| `youtube` | H.264 CRF 20-22, `-preset slow`, AAC 192k, `+faststart` | Default for upload: YouTube re-encodes anyway, so a smaller file uploads faster with no visible loss |
| `small` | H.265 CRF 26 or SVT-AV1 CRF 35 | Sharing on WhatsApp/socials; slower to encode, not every app plays it |

Screen recordings compress very well (big flat areas), so `youtube` should cut file size a lot. Measure
on a real lesson: size, encode time, and a side-by-side look at small text, since text blur is the risk.
Hardware encoders (NVENC/QSV) are faster but bigger at the same quality; offer them as an option only.

---

## 6. Publishing to YouTube

- YouTube Data API v3 `videos.insert`, free. Google's docs (checked 2026-12-18): uploads use their own
  bucket, 1 unit each, default 100 uploads per project per day, and uploads from unverified projects are
  **no longer** restricted to private. Re-check before building.
- OAuth "desktop app" flow, token saved under `~/.config/kvm/`, never committed (like the Gemini key).
- Fills title, description, tags from the SEO pack; chapters from the transcript (`00:00 Intro ...`
  in the description); captions later from roadmap item 5 via `captions.insert`; thumbnail via
  `thumbnails.set` (YouTube may require a verified channel for custom thumbnails).
- **Approval gate:** kvm always uploads as **private** (or scheduled), shows the link, and only you make it
  public, either in YouTube Studio or by answering yes when kvm/Claude asks. Claude never flips it public
  without your yes.
- Resumable uploads, so a dropped connection doesn't restart a big file.

---

## 7. Blog post

- Source: the cleaned Markdown transcript + SEO pack + the YouTube link once uploaded.
- Writer: Gemini text model (already used, free tier) or Claude through the plugin skill. Claude gives
  better long-form writing; Gemini runs without you in the loop.
- Output: `blog.md` in the pack with frontmatter. Every post includes your standard fields:
  **excerpt/brief summary, SEO meta title, meta description, URL slug**, plus the embedded video,
  headings from the chapters, and code blocks pulled from what you typed on screen where it helps.
- Publishing options (all free), you choose per post:
  - Commit to your own site's repo as a draft branch/PR (Astro/Next sites read Markdown directly).
  - Cross-post to dev.to (Forem API) and Hashnode (GraphQL API) with `canonical_url` pointing to your
    site, so SEO credit stays with you.
- Gate: kvm writes the draft; going live is your yes (merging the PR or answering yes).

---

## 8. Announcements

kvm writes one draft per platform into `announce/`, each sized for its platform, all with the video link:

| Platform | Free way to post | Paid / limits | Recommendation |
|---|---|---|---|
| LinkedIn | API (Share on LinkedIn, free). Your `linkedin-autopilot` repo already posts with Claude, so reuse it | none for personal posts | Reuse linkedin-autopilot |
| X | Prefilled share link (`x.com/intent/post?text=...`): you press Post | API is pay-per-use: $0.015 a post, $0.20 for a post with a link (X docs, Oct 2026) | Share link. API only if you later want it fully automatic |
| WhatsApp | `wa.me/?text=...` opens WhatsApp with the text ready; you pick chats/status | No API for personal chats, groups or Status. Business Cloud API charges for marketing messages | Share link |
| YouTube Community, Instagram, Facebook Page, Telegram channel, Discord | Telegram Bot API and Discord webhooks are free and simple; Facebook Page via Graph API | Instagram needs a Business account | Add later, one at a time |

Gate: every post is shown in full first. `kvm announce` lists the drafts and asks per platform; share
links simply open with the text ready, so you do the final press.

---

## 9. How Claude runs it

A new plugin skill, e.g. `/kvm:ship-video recording.mkv`:

1. Checks the event log is there (or offers fallback B), runs the clean + zoom preview, asks you to approve.
2. Renders once with the `youtube` preset, makes thumbnails, writes the pack.
3. Uploads private to YouTube, shows the link.
4. Writes blog + announcement drafts.
5. Stops and asks: make public? publish blog? post to each platform? Does only what you say yes to.

Because kvm is a CLI with flags for everything (constitution V), the same pipeline also runs from the
planned web API later.

---

## 10. Suggested build order

| # | Item | Why this order | Size |
|---|---|---|---|
| 1 | Compression presets | One flag on the existing encode; instant win for uploads | S |
| 2 | Event logger + auto zoom | Biggest visible change for a faceless channel | L |
| 3 | YouTube upload (private) + chapters | Unlocks the rest (links for blog and posts) | M |
| 4 | Blog draft | Mostly prompt + template; reuses transcript and SEO pack | S |
| 5 | Announcement drafts + share links, LinkedIn via linkedin-autopilot | Free, no API keys | S |
| 6 | Subtitles (roadmap 5) → YouTube captions | Accessibility and SEO | M |
| 7 | Thumbnails with text-behind-subject | High value, low effort, stills only | S |
| 8 | `ship-video` skill tying it together | Once the parts exist | M |
| 9 | Text-behind-subject in video, X API, more platforms | Only if needed | L |

Note: ROADMAP says build only the item marked `Next` (2b, word-cut tuning). Decide whether this pipeline
jumps the queue or follows 2b.

## 11. Open questions for you

1. Which recorder do you use (OBS, built-in Windows, other)? This decides how the event logger starts.
2. Which site gets the blog posts: deejaydev, Kavara Digital, or both?
3. Keep publishing inside kvm, or a separate `kvm-publish` package so kvm stays a focused editor?
4. Which announcement platforms matter first?

## Sources (checked 2026-12-18)

- YouTube `videos.insert` quota: https://developers.google.cn/youtube/v3/docs/videos/insert
- YouTube quota and audits: https://developers.google.com/youtube/data/guides/quota_and_compliance_audits
- X API pricing: https://docs.x.com/x-api/getting-started/pricing
- Screenize: https://github.com/syi0808/screenize
- OpenScreen: https://github.com/siddharthvaddem/openscreen
