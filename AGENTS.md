# AI Video Creation: agent rules

This project turns product photos into short videos. Read this file before any video work.

## Workflow

Do the steps in order. Read the skill file before starting its step.

| Step | Skill | Result |
|---|---|---|
| 1. Plan | `skills/plan-video.md` | `brief.md`, `product-bible.md`, `shots.json` |
| 2. Generate | `skills/generate-shot.md` | one MP4 per take in `clips/` |
| 3. Review | `skills/review-shot.md` | notes in `review.md` |
| 4. Assemble | none, run the command below | `final/final.mp4` |

Drive those steps with `skills/run-loop.md`. The loop inspects the order, runs ready runtime tools, and stops at the next gate. Read `skills/shot-look.md` during plan, generate, and review. Every shot prompt must name camera, gaze, and light.

## Commands

```bash
python3 harness/video.py new <order>
python3 harness/video.py status <order>
python3 harness/video.py approve-plan <order>
python3 harness/video.py start <order> <shot>
python3 harness/video.py check <order> <shot>
python3 harness/video.py approve <order> <shot>
python3 harness/video.py assemble <order> [--music <file>]
python3 harness/video.py inspect <order>
python3 harness/video.py loop <order> [--music <file>]
python3 -m unittest discover -s tests -v
```

After changing the harness, run the test command above. Record repo changes in `CHANGELOG.md`.

## Hard rules

- Never edit or overwrite anything in `source/`.
- Run `approve-plan` and `approve` only after the user approves in chat.
- Run `start` before every generation. If it refuses, stop and tell the user. The loop may run `start` when a shot has no take yet.
- After plan, generate, review, or approve, run `loop`. Follow `next` in its JSON.
- Never edit `plan_approved`, `takes`, or `approved` in `shots.json` by hand.
- One shot is one clip. Never put several shots in one generation.
- The product must match `product-bible.md`. Never invent colors, logos, or parts.
- Do not ask the video model to write marketing text. Add text in editing.
- Do not use product claims that are missing from the brief.

## Product images

- Pure white background (`#FFFFFF`), centered, square, soft even light.
- One product part per image, saved in `images/`.
- No text overlays, watermarks, or price tags.
