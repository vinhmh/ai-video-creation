# AI Video Creation

Turn product photos into short videos, one approved shot at a time.

## The parts

| Part | Where | Job |
|---|---|---|
| AI models | Called by the agent | Write text, make images, make video |
| Agent | The AI chat in your editor | Does the work, following `AGENTS.md` |
| Skills | `skills/` | Recipes: plan, generate, review, shot look, loop |
| Harness | `AGENTS.md` and `harness/` | Loop, rules, limits, checks, approvals |

## Structure

```text
ai-video-creation/
├── AGENTS.md              rules the agent follows
├── CHANGELOG.md           notable repo changes
├── skills/                one recipe per step
├── tests/                 harness CLI tests
├── harness/
│   ├── config.json        video size, retry limit, loop step cap
│   ├── loop.py            inspects the order and runs ready runtime tools
│   ├── video.py           enforces limits, checks clips, joins the video
│   ├── qa-checklist.md    what a good clip looks like
│   └── templates/         copied into each new order
└── projects/
    └── <order>/
        ├── source/        your original photos
        ├── images/        clean product images
        ├── brief.md       what you want
        ├── product-bible.md   what must never change
        ├── shots.json     the shot plan and its progress
        ├── clips/         generated clips
        ├── review.md      review notes
        └── final/         finished video
```

## Make a video

1. Open this folder in your editor.
2. Create an order: `python3 harness/video.py new my-order`
3. Put your photos in `projects/my-order/source/`.
4. Tell the agent: "Plan a 15 second vertical video for my-order."
5. The agent runs `python3 harness/video.py loop my-order` and follows the gate it stops on.
6. Approve the plan, then approve each clip.
7. The loop joins the approved clips into `final/final.mp4`.

The final video is silent unless you add music with `--music`.

## Test the harness

```bash
python3 -m unittest discover -s tests -v
```

These tests copy `harness/` into a temp folder and use ffmpeg fixture clips. They do not call a video model and they do not touch real orders.

Requires Python 3 and FFmpeg.
