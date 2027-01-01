# Skill: review a shot

Goal: decide whether a clip is good enough to show the user.

1. Run `python3 harness/video.py check <order> <shot>`. It checks size, frame rate, and length.
2. Extract frames and look at them:

```bash
mkdir -p /tmp/frames
ffmpeg -v error -y -i <clip> -vf fps=2 /tmp/frames/<order>-<shot>-%02d.png
```

3. Compare the frames with the product images, using `harness/qa-checklist.md` and `skills/shot-look.md`.
4. Add a line to `review.md`: shot, take, pass or fail, and the exact problem.
5. On a fail, go back to `skills/generate-shot.md`.
6. On a pass, show the user the clip and mention any small flaws. After they approve, run `approve`.
7. Run `python3 harness/video.py loop <order>` so the next shot or assemble can proceed.

Frames cannot show everything. Ask the user to watch the motion.
