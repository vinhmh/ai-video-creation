# Skill: generate a shot

Goal: one clip for one shot.

1. Read `product-bible.md`, the shot in `shots.json`, and `skills/shot-look.md`.
2. Run `python3 harness/video.py loop <order>`. If `next.tool` is `start`, the loop already counted the take. If `next.tool` is `generate-shot`, save the clip to `next.clip`. If the loop refuses, stop and tell the user.
3. Generate the clip with the available video tool:
   - Use the shot's `reference` image.
   - Use the shot's `prompt`, plus the product details that must not change, plus the camera, gaze, and light from `skills/shot-look.md`.
   - Use the shot's `duration`, and the aspect ratio and size in `harness/config.json`.
   - Ask for no added text, logos, or extra products.
4. Save the clip to `next.clip`. Keep earlier takes.
5. Run `python3 harness/video.py loop <order>` again, then continue with `skills/review-shot.md` if the loop asks for review or approval.

A square white-background image makes a poor first frame for a vertical scene. Use it as a product reference, or first make a vertical still of the scene in `images/` and animate that.

For a new take, change the prompt to fix the problem recorded in `review.md`. Do not repeat the same prompt.
