"""Temp harness trees and fixture clips for CLI tests."""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HARNESS = REPO / "harness"


class HarnessRepo:
    """Copy of harness/ in a temp folder so tests never touch real orders."""

    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="harness-test-")
        self.root = Path(self._tmp.name)
        shutil.copytree(
            HARNESS,
            self.root / "harness",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        (self.root / "projects").mkdir()
        self.video = self.root / "harness" / "video.py"
        self.config = json.loads((self.root / "harness" / "config.json").read_text())

    def close(self):
        self._tmp.cleanup()

    def run(self, *args):
        return subprocess.run(
            [sys.executable, str(self.video), *args],
            cwd=self.root,
            capture_output=True,
            text=True,
        )

    def order_dir(self, order):
        return self.root / "projects" / order

    def load_plan(self, order):
        return json.loads((self.order_dir(order) / "shots.json").read_text())

    def save_plan(self, order, plan):
        path = self.order_dir(order) / "shots.json"
        path.write_text(json.dumps(plan, indent=2) + "\n")

    def add_reference(self, order, relative="images/ref.png"):
        path = self.order_dir(order) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"ref")
        return relative

    def write_shot(self, order, shot):
        plan = self.load_plan(order)
        plan["shots"] = [shot]
        self.save_plan(order, plan)

    def make_clip(
        self,
        path,
        duration,
        width=None,
        height=None,
        fps=None,
    ):
        width = self.config["width"] if width is None else width
        height = self.config["height"] if height is None else height
        fps = self.config["fps"] if fps is None else fps
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        result = subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "lavfi",
                "-i",
                f"color=c=black:s={width}x{height}:r={fps}:d={duration}",
                "-c:v",
                "libx264",
                "-preset",
                "ultrafast",
                "-pix_fmt",
                "yuv420p",
                str(path),
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode:
            raise RuntimeError(result.stderr or "ffmpeg could not write the fixture clip")
        return path

    def make_audio(self, path, duration=2):
        path = Path(path)
        result = subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "lavfi",
                "-i",
                f"sine=frequency=440:duration={duration}",
                "-c:a",
                "aac",
                str(path),
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode:
            raise RuntimeError(result.stderr or "ffmpeg could not write the fixture audio")
        return path


def shot(
    shot_id="01",
    duration=1,
    reference="images/ref.png",
    takes=0,
    approved=False,
    description="Fixture shot",
    prompt="Locked camera, product stays in frame",
):
    return {
        "id": shot_id,
        "description": description,
        "prompt": prompt,
        "reference": reference,
        "duration": duration,
        "takes": takes,
        "approved": approved,
    }
