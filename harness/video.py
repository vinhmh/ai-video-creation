#!/usr/bin/env python3
"""Video runtime: enforces approvals and take limits, checks clips, joins the final video."""

import argparse
import json
import re
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "harness" / "templates"
CONFIG = json.loads((ROOT / "harness" / "config.json").read_text())


def fail(message):
    sys.exit(f"STOP: {message}")


def order_dir(order):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", order):
        fail("order names use lowercase letters, numbers, and dashes")
    return ROOT / "projects" / order


def load(order):
    folder = order_dir(order)
    path = folder / "shots.json"
    if not path.exists():
        fail(f"order '{order}' does not exist. Run: video.py new {order}")
    try:
        return folder, json.loads(path.read_text())
    except json.JSONDecodeError as error:
        fail(f"shots.json is not valid JSON: {error}")


def save(folder, plan):
    text = json.dumps(plan, indent=2, ensure_ascii=False)
    (folder / "shots.json").write_text(text + "\n")


def find_shot(plan, shot_id):
    for shot in plan["shots"]:
        if shot["id"] == shot_id:
            return shot
    fail(f"shot '{shot_id}' is not in shots.json")


def clip_path(folder, shot):
    return folder / "clips" / f"shot-{shot['id']}-take-{shot['takes']}.mp4"


def plan_problems(folder, plan):
    if not plan["shots"]:
        return ["the plan has no shots"]
    problems = []
    seen = set()
    for number, shot in enumerate(plan["shots"], 1):
        missing = [
            key
            for key in ("id", "description", "prompt", "reference", "duration", "takes", "approved")
            if shot.get(key) in (None, "")
        ]
        if missing:
            problems.append(f"shot #{number} is missing: {', '.join(missing)}")
            continue
        if not re.fullmatch(r"[a-z0-9-]+", str(shot["id"])):
            problems.append(f"shot #{number} has an invalid id")
        if shot["id"] in seen:
            problems.append(f"shot id '{shot['id']}' is used twice")
        seen.add(shot["id"])
        if not (folder / shot["reference"]).is_file():
            problems.append(f"shot {shot['id']}: {shot['reference']} does not exist")
        if not isinstance(shot["duration"], int) or shot["duration"] < 1:
            problems.append(f"shot {shot['id']}: duration must be whole seconds")
    return problems


def clip_problems(folder, shot):
    clip = clip_path(folder, shot)
    if shot["takes"] == 0 or not clip.is_file():
        return [f"no clip at {clip.relative_to(ROOT)}"]
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height,r_frame_rate:format=duration",
            "-of", "json", str(clip),
        ],
        capture_output=True,
        text=True,
    )
    data = json.loads(result.stdout or "{}")
    if result.returncode or not data.get("streams"):
        return ["the file is not a readable video"]

    stream = data["streams"][0]
    duration = float(data["format"]["duration"])
    problems = []
    if (stream["width"], stream["height"]) != (CONFIG["width"], CONFIG["height"]):
        problems.append(
            f"size is {stream['width']}x{stream['height']}, "
            f"expected {CONFIG['width']}x{CONFIG['height']}"
        )
    fps = float(Fraction(stream["r_frame_rate"]))
    if abs(fps - CONFIG["fps"]) > 0.1:
        problems.append(f"frame rate is {fps:.2f}, expected {CONFIG['fps']}")
    if abs(duration - shot["duration"]) > CONFIG["duration_tolerance_s"]:
        problems.append(f"length is {duration:.2f}s, expected {shot['duration']}s")
    return problems


def cmd_new(args):
    folder = order_dir(args.order)
    if folder.exists():
        fail(f"{folder.relative_to(ROOT)} already exists")
    for name in ("source", "images", "clips", "final"):
        (folder / name).mkdir(parents=True)
    for template in TEMPLATES.iterdir():
        if template.suffix in (".md", ".json"):
            shutil.copy(template, folder / template.name)
    print(f"Created {folder.relative_to(ROOT)}. Put your photos in source/.")


def cmd_status(args):
    _, plan = load(args.order)
    print(f"Plan approved: {'yes' if plan['plan_approved'] else 'no'}")
    for shot in plan["shots"]:
        state = "approved" if shot["approved"] else "not approved"
        print(
            f"{shot['id']}  {shot['duration']}s  "
            f"take {shot['takes']}/{CONFIG['max_takes_per_shot']}  {state}  {shot['description']}"
        )
    print(f"Total: {sum(shot['duration'] for shot in plan['shots'])}s")


def cmd_approve_plan(args):
    folder, plan = load(args.order)
    problems = plan_problems(folder, plan)
    if problems:
        fail("fix the plan first:\n- " + "\n- ".join(problems))
    plan["plan_approved"] = True
    save(folder, plan)
    print("Plan approved.")


def cmd_start(args):
    folder, plan = load(args.order)
    shot = find_shot(plan, args.shot)
    if not plan["plan_approved"]:
        fail("the plan is not approved yet")
    if shot["approved"]:
        fail(f"shot {shot['id']} is already approved")
    if shot["takes"] >= CONFIG["max_takes_per_shot"]:
        fail(f"shot {shot['id']} used all {CONFIG['max_takes_per_shot']} takes. Ask the user.")
    shot["takes"] += 1
    save(folder, plan)
    print(f"Take {shot['takes']}/{CONFIG['max_takes_per_shot']}. Save the clip to:")
    print(clip_path(folder, shot))


def cmd_check(args):
    folder, plan = load(args.order)
    shot = find_shot(plan, args.shot)
    problems = clip_problems(folder, shot)
    if problems:
        fail(f"shot {shot['id']} failed:\n- " + "\n- ".join(problems))
    print(f"Shot {shot['id']} take {shot['takes']} passed the technical check.")


def cmd_approve(args):
    folder, plan = load(args.order)
    shot = find_shot(plan, args.shot)
    problems = clip_problems(folder, shot)
    if problems:
        fail(f"shot {shot['id']} cannot be approved:\n- " + "\n- ".join(problems))
    shot["approved"] = True
    save(folder, plan)
    print(f"Shot {shot['id']} approved.")


def cmd_assemble(args):
    folder, plan = load(args.order)
    if not plan["plan_approved"] or not plan["shots"]:
        fail("the plan is not approved yet")
    waiting = [shot["id"] for shot in plan["shots"] if not shot["approved"]]
    if waiting:
        fail(f"these shots are not approved: {', '.join(waiting)}")
    for shot in plan["shots"]:
        problems = clip_problems(folder, shot)
        if problems:
            fail(f"shot {shot['id']}:\n- " + "\n- ".join(problems))
    if args.music and not Path(args.music).is_file():
        fail(f"music file not found: {args.music}")

    count = len(plan["shots"])
    command = ["ffmpeg", "-v", "error", "-y"]
    for shot in plan["shots"]:
        command += ["-i", str(clip_path(folder, shot))]
    if args.music:
        command += ["-stream_loop", "-1", "-i", args.music]

    steps = [
        f"[{i}:v]fps={CONFIG['fps']},setsar=1,format=yuv420p,setpts=PTS-STARTPTS[v{i}]"
        for i in range(count)
    ]
    inputs = "".join(f"[v{i}]" for i in range(count))
    steps.append(f"{inputs}concat=n={count}:v=1:a=0[video]")
    command += ["-filter_complex", ";".join(steps), "-map", "[video]"]
    if args.music:
        command += ["-map", f"{count}:a", "-c:a", "aac", "-shortest"]

    output = folder / "final" / "final.mp4"
    command += ["-c:v", "libx264", "-crf", "18", "-movflags", "+faststart", str(output)]
    if subprocess.run(command).returncode:
        fail("ffmpeg could not join the clips")
    print(f"Created {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, function, needs_shot in (
        ("new", cmd_new, False),
        ("status", cmd_status, False),
        ("approve-plan", cmd_approve_plan, False),
        ("start", cmd_start, True),
        ("check", cmd_check, True),
        ("approve", cmd_approve, True),
        ("assemble", cmd_assemble, False),
        ("inspect", cmd_inspect, False),
        ("loop", cmd_loop, False),
    ):
        command = commands.add_parser(name)
        command.add_argument("order")
        if needs_shot:
            command.add_argument("shot")
        if name in ("assemble", "loop"):
            command.add_argument("--music")
        command.set_defaults(function=function)
    args = parser.parse_args()
    args.function(args)


def cmd_inspect(args):
    import loop

    loop.cmd_inspect(args)


def cmd_loop(args):
    import loop

    loop.cmd_loop(args)


if __name__ == "__main__":
    main()
