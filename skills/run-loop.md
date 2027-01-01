# Skill: run the loop

Goal: let the harness drive ready runtime work and stop at the next gate.

This follows Cuti Harness: one loop inspects durable order state, runs the next ready tool, writes the result, and repeats until a human or a generator must act. The video runtime (`harness/video.py`) stays the only writer of `plan_approved`, `takes`, and `approved`.

1. Run `python3 harness/video.py inspect <order>` to read the checkpoint.
2. Run `python3 harness/video.py loop <order>`.
3. Read `status` and `next` in the JSON:
   - `waiting_agent` + `video_project_plan`: write the plan with `skills/plan-video.md`.
   - `waiting_agent` + `approve-plan`: show the plan. After the user approves, run `approve-plan`.
   - `waiting_external` + `generate-shot`: generate one clip with `skills/generate-shot.md` and save it to the printed path.
   - `waiting_agent` + `review-shot`: follow `skills/review-shot.md`. On a fail, change the prompt and run `start` before the next take.
   - `waiting_agent` + `approve`: show the clip. After the user approves, run `approve`.
   - `completed`: the final video is ready.
4. After any plan write, generation, review, or approval, run `loop` again.

The loop may call `start` and `assemble`. It never calls `approve-plan` or `approve`. It never writes `source/`.
