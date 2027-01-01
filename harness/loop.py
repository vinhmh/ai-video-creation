#!/usr/bin/env python3
"""Cuti-style continuous loop: inspect the order, run ready runtime tools, stop at a gate.

The loop owns turn/step driving and tool choice. harness/video.py owns durable
order state, take limits, clip checks, approvals, and assemble. There is one
loop. Generation and human approval stay outside it.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

import video


WAITING_AGENT = "waiting_agent"
WAITING_EXTERNAL = "waiting_external"
COMPLETED = "completed"
FAILED = "failed"
RUNNING = "running"


def now():
    return datetime.now(timezone.utc).isoformat()


def log_path(folder):
    return folder / "loop.jsonl"


def append_event(folder, event):
    event = {"time": now(), **event}
    with log_path(folder).open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event, ensure_ascii=False) + "\n")
    return event


def plan_revision(plan):
    takes = sum(int(shot.get("takes") or 0) for shot in plan["shots"])
    approved = sum(1 for shot in plan["shots"] if shot.get("approved"))
    return {
        "plan_approved": bool(plan.get("plan_approved")),
        "shot_count": len(plan["shots"]),
        "takes": takes,
        "approved_shots": approved,
    }


def shot_snapshot(folder, shot):
    takes = int(shot.get("takes") or 0)
    clip = video.clip_path(folder, shot) if takes else None
    exists = bool(clip and clip.is_file())
    problems = video.clip_problems(folder, shot) if takes else []
    return {
        "id": shot["id"],
        "description": shot.get("description", ""),
        "duration": shot.get("duration"),
        "takes": takes,
        "approved": bool(shot.get("approved")),
        "clip": str(clip.relative_to(video.ROOT)) if clip else None,
        "clip_exists": exists,
        "check_problems": problems,
        "check_passed": bool(takes and exists and not problems),
    }


def inspect_order(order):
    folder, plan = video.load(order)
    problems = video.plan_problems(folder, plan)
    shots = [shot_snapshot(folder, shot) for shot in plan["shots"]]
    final = folder / "final" / "final.mp4"
    snapshot = {
        "order": order,
        "plan_approved": bool(plan.get("plan_approved")),
        "plan_problems": problems,
        "revision": plan_revision(plan),
        "shots": shots,
        "final_exists": final.is_file(),
        "max_takes_per_shot": video.CONFIG["max_takes_per_shot"],
    }
    snapshot["next"] = next_action(snapshot)
    snapshot["status"] = snapshot["next"]["status"]
    return folder, snapshot


def next_action(snapshot):
    if snapshot["plan_problems"] or not snapshot["shots"]:
        return {
            "status": WAITING_AGENT,
            "tool": "video_project_plan",
            "instruction": (
                "Write a valid shots.json from the brief and product bible, "
                "then run inspect again."
            ),
            "problems": snapshot["plan_problems"] or ["the plan has no shots"],
        }
    if not snapshot["plan_approved"]:
        return {
            "status": WAITING_AGENT,
            "tool": "approve-plan",
            "instruction": (
                "Show the plan to the user. After they approve in chat, "
                "run approve-plan. The loop never approves."
            ),
        }

    for shot in snapshot["shots"]:
        if shot["approved"]:
            continue
        if shot["takes"] == 0:
            return {
                "status": RUNNING,
                "tool": "start",
                "shot": shot["id"],
                "instruction": f"Admit take 1 for shot {shot['id']}.",
            }
        if not shot["clip_exists"]:
            return {
                "status": WAITING_EXTERNAL,
                "tool": "generate-shot",
                "shot": shot["id"],
                "clip": shot["clip"],
                "instruction": (
                    f"Generate shot {shot['id']} and save the clip to {shot['clip']}. "
                    "Then run the loop again."
                ),
            }
        if shot["check_problems"]:
            if shot["takes"] >= snapshot["max_takes_per_shot"]:
                return {
                    "status": FAILED,
                    "tool": "ask-user",
                    "shot": shot["id"],
                    "instruction": (
                        f"Shot {shot['id']} used all {snapshot['max_takes_per_shot']} takes. "
                        "Ask the user."
                    ),
                    "problems": shot["check_problems"],
                }
            return {
                "status": WAITING_AGENT,
                "tool": "review-shot",
                "shot": shot["id"],
                "instruction": (
                    f"Shot {shot['id']} failed the technical check. Record the problem "
                    "in review.md, change the prompt, then run start for a new take."
                ),
                "problems": shot["check_problems"],
            }
        return {
            "status": WAITING_AGENT,
            "tool": "approve",
            "shot": shot["id"],
            "instruction": (
                f"Shot {shot['id']} passed the technical check. Review the frames, "
                "show the clip to the user, and run approve only after they approve."
            ),
        }

    if not snapshot["final_exists"]:
        return {
            "status": RUNNING,
            "tool": "assemble",
            "instruction": "Join the approved clips into final/final.mp4.",
        }
    return {
        "status": COMPLETED,
        "tool": None,
        "instruction": "The order is complete. Play final/final.mp4.",
    }


def run_tool(order, action, music=None):
    args = type("Args", (), {"order": order, "shot": action.get("shot"), "music": music})()
    if action["tool"] == "start":
        video.cmd_start(args)
        return
    if action["tool"] == "assemble":
        video.cmd_assemble(args)
        return
    video.fail(f"loop cannot run tool '{action['tool']}'")


def emit(payload):
    print(json.dumps(payload, indent=2, ensure_ascii=False))


def cmd_inspect(args):
    folder, snapshot = inspect_order(args.order)
    append_event(
        folder,
        {
            "type": "checkpoint",
            "tool": "inspect",
            "status": snapshot["status"],
            "revision": snapshot["revision"],
            "next": snapshot["next"],
        },
    )
    emit(snapshot)


def cmd_loop(args):
    folder, snapshot = inspect_order(args.order)
    max_steps = int(video.CONFIG.get("max_loop_steps", 16))
    append_event(folder, {"type": "turn/start", "order": args.order, "revision": snapshot["revision"]})

    for step in range(1, max_steps + 1):
        action = snapshot["next"]
        append_event(
            folder,
            {
                "type": "step/start",
                "step": step,
                "status": action["status"],
                "tool": action.get("tool"),
                "shot": action.get("shot"),
            },
        )
        if action["status"] != RUNNING:
            append_event(
                folder,
                {"type": "turn/end", "reason": action["status"], "next": action},
            )
            snapshot["steps"] = step
            emit(snapshot)
            if action["status"] == FAILED:
                video.fail(action["instruction"])
            return

        append_event(
            folder,
            {
                "type": "tool/call",
                "step": step,
                "tool": action["tool"],
                "shot": action.get("shot"),
            },
        )
        run_tool(args.order, action, music=getattr(args, "music", None))
        folder, snapshot = inspect_order(args.order)
        append_event(
            folder,
            {
                "type": "tool/result",
                "step": step,
                "tool": action["tool"],
                "status": snapshot["status"],
                "revision": snapshot["revision"],
            },
        )
        append_event(folder, {"type": "step/end", "step": step})

    append_event(folder, {"type": "turn/end", "reason": "max_loop_steps"})
    video.fail(f"loop stopped after {max_steps} steps")
