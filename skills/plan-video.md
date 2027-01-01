# Skill: plan a video

Goal: a shot plan the user can approve before any video is generated.

1. If the order does not exist, run `python3 harness/video.py new <order>`.
2. Look at every image in `source/` and `images/`. If `source/` is empty, ask for photos.
3. Fill in `brief.md`. Ask only for what you cannot infer: goal, length, audience.
4. Fill in `product-bible.md` from what is visible in the photos. Mark anything unclear as `UNKNOWN` and ask.
5. Create any missing clean product images in `images/`, following `AGENTS.md`.
6. Read `skills/shot-look.md`. Write the shots in `shots.json`:

```json
{
  "id": "01",
  "description": "Closed gift box on a dark wooden desk",
  "prompt": "Slow push-in on the closed gift box, warm side light, shallow depth of field",
  "reference": "images/closed-box.png",
  "duration": 5,
  "takes": 0,
  "approved": false
}
```

- `reference` is a path inside the order folder.
- `duration` is whole seconds. The shots should add up to the length in the brief.
- Give each shot one subject, one action, and one camera move.
- Put camera, gaze, and light in the prompt, using `skills/shot-look.md`.
- Start with the strongest image and end on the product.

7. Show the user the plan as a table. After they approve, run `approve-plan`.
8. Run `python3 harness/video.py loop <order>` and follow `skills/run-loop.md`.
