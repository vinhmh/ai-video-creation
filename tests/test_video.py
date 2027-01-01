"""CLI tests for harness/video.py."""

import unittest
from pathlib import Path

from helpers import HarnessRepo, shot


class HarnessTest(unittest.TestCase):
    def setUp(self):
        self.repo = HarnessRepo()

    def tearDown(self):
        self.repo.close()

    def assert_ok(self, result, *needles):
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        for needle in needles:
            self.assertIn(needle, result.stdout)

    def assert_stop(self, result, *needles):
        self.assertNotEqual(result.returncode, 0)
        text = (result.stderr or "") + (result.stdout or "")
        self.assertIn("STOP:", text)
        for needle in needles:
            self.assertIn(needle, text)

    def create_order(self, order="demo"):
        self.assert_ok(self.repo.run("new", order), f"projects/{order}")
        return order

    def ready_plan(self, order="demo", shots=None):
        self.create_order(order)
        reference = self.repo.add_reference(order)
        plan = self.repo.load_plan(order)
        plan["shots"] = shots or [shot(reference=reference)]
        self.repo.save_plan(order, plan)
        return order

    def approve_ready_plan(self, order="demo", shots=None):
        self.ready_plan(order, shots)
        self.assert_ok(self.repo.run("approve-plan", order), "Plan approved.")
        return order

    def save_take_clip(self, order, shot_id, **clip_kwargs):
        plan = self.repo.load_plan(order)
        current = next(item for item in plan["shots"] if item["id"] == shot_id)
        path = (
            self.repo.order_dir(order)
            / "clips"
            / f"shot-{shot_id}-take-{current['takes']}.mp4"
        )
        duration = clip_kwargs.pop("duration", current["duration"])
        return self.repo.make_clip(path, duration, **clip_kwargs)

    def approve_shot_with_clip(self, order, shot_id="01"):
        self.assert_ok(self.repo.run("start", order, shot_id), "Take 1/")
        self.save_take_clip(order, shot_id)
        self.assert_ok(self.repo.run("check", order, shot_id), "passed the technical check")
        self.assert_ok(self.repo.run("approve", order, shot_id), f"Shot {shot_id} approved.")


class NewAndStatusTests(HarnessTest):
    def test_new_creates_folders_and_templates(self):
        order = self.create_order()
        folder = self.repo.order_dir(order)
        for name in ("source", "images", "clips", "final"):
            self.assertTrue((folder / name).is_dir(), name)
        for name in ("brief.md", "product-bible.md", "shots.json", "review.md"):
            self.assertTrue((folder / name).is_file(), name)
        plan = self.repo.load_plan(order)
        self.assertFalse(plan["plan_approved"])
        self.assertEqual(plan["shots"], [])

    def test_new_rejects_invalid_order_names(self):
        for name in ("Demo", "my_order", "has space", "bad!"):
            self.assert_stop(self.repo.run("new", name), "lowercase letters")

    def test_new_rejects_existing_order(self):
        self.create_order()
        self.assert_stop(self.repo.run("new", "demo"), "already exists")

    def test_status_missing_order_stops(self):
        self.assert_stop(self.repo.run("status", "missing"), "does not exist")

    def test_status_reports_plan_and_takes(self):
        self.approve_ready_plan()
        result = self.repo.run("status", "demo")
        self.assert_ok(result, "Plan approved: yes", "01  1s", "take 0/3", "Total: 1s")

    def test_invalid_shots_json_stops(self):
        self.create_order()
        (self.repo.order_dir("demo") / "shots.json").write_text("{")
        self.assert_stop(self.repo.run("status", "demo"), "not valid JSON")


class ApprovePlanTests(HarnessTest):
    def test_empty_plan_stops(self):
        self.create_order()
        self.assert_stop(self.repo.run("approve-plan", "demo"), "the plan has no shots")

    def test_missing_fields_stop(self):
        self.create_order()
        self.repo.write_shot("demo", {"id": "01"})
        self.assert_stop(self.repo.run("approve-plan", "demo"), "missing:")

    def test_duplicate_ids_stop(self):
        self.create_order()
        reference = self.repo.add_reference("demo")
        plan = self.repo.load_plan("demo")
        plan["shots"] = [shot("01", reference=reference), shot("01", reference=reference)]
        self.repo.save_plan("demo", plan)
        self.assert_stop(self.repo.run("approve-plan", "demo"), "used twice")

    def test_invalid_id_stops(self):
        self.create_order()
        reference = self.repo.add_reference("demo")
        self.repo.write_shot("demo", shot("Shot 01", reference=reference))
        self.assert_stop(self.repo.run("approve-plan", "demo"), "invalid id")

    def test_missing_reference_stops(self):
        self.create_order()
        self.repo.write_shot("demo", shot(reference="images/missing.png"))
        self.assert_stop(self.repo.run("approve-plan", "demo"), "does not exist")

    def test_non_integer_duration_stops(self):
        self.create_order()
        reference = self.repo.add_reference("demo")
        bad = shot(reference=reference)
        bad["duration"] = 1.5
        self.repo.write_shot("demo", bad)
        self.assert_stop(self.repo.run("approve-plan", "demo"), "whole seconds")

    def test_valid_plan_is_approved(self):
        self.ready_plan()
        self.assert_ok(self.repo.run("approve-plan", "demo"), "Plan approved.")
        self.assertTrue(self.repo.load_plan("demo")["plan_approved"])


class StartTests(HarnessTest):
    def test_start_requires_approved_plan(self):
        self.ready_plan()
        self.assert_stop(self.repo.run("start", "demo", "01"), "plan is not approved")

    def test_start_unknown_shot_stops(self):
        self.approve_ready_plan()
        self.assert_stop(self.repo.run("start", "demo", "99"), "is not in shots.json")

    def test_start_increments_takes_and_prints_clip_path(self):
        self.approve_ready_plan()
        result = self.repo.run("start", "demo", "01")
        self.assert_ok(result, "Take 1/3", "shot-01-take-1.mp4")
        self.assertEqual(self.repo.load_plan("demo")["shots"][0]["takes"], 1)

    def test_start_stops_after_max_takes(self):
        self.approve_ready_plan()
        for _ in range(self.repo.config["max_takes_per_shot"]):
            self.assert_ok(self.repo.run("start", "demo", "01"))
        self.assert_stop(self.repo.run("start", "demo", "01"), "used all 3 takes")

    def test_start_stops_when_shot_already_approved(self):
        self.approve_ready_plan()
        self.approve_shot_with_clip("demo")
        self.assert_stop(self.repo.run("start", "demo", "01"), "already approved")


class CheckAndApproveTests(HarnessTest):
    def test_check_missing_clip_stops(self):
        self.approve_ready_plan()
        self.assert_ok(self.repo.run("start", "demo", "01"))
        self.assert_stop(self.repo.run("check", "demo", "01"), "no clip at")

    def test_check_unreadable_file_stops(self):
        self.approve_ready_plan()
        self.assert_ok(self.repo.run("start", "demo", "01"))
        clip = self.repo.order_dir("demo") / "clips" / "shot-01-take-1.mp4"
        clip.write_text("not a video")
        self.assert_stop(self.repo.run("check", "demo", "01"), "not a readable video")

    def test_check_wrong_size_stops(self):
        self.approve_ready_plan()
        self.assert_ok(self.repo.run("start", "demo", "01"))
        self.save_take_clip("demo", "01", width=640, height=480)
        self.assert_stop(self.repo.run("check", "demo", "01"), "size is 640x480")

    def test_check_wrong_fps_stops(self):
        self.approve_ready_plan()
        self.assert_ok(self.repo.run("start", "demo", "01"))
        self.save_take_clip("demo", "01", fps=12)
        self.assert_stop(self.repo.run("check", "demo", "01"), "frame rate is 12.00")

    def test_check_wrong_duration_stops(self):
        self.approve_ready_plan()
        self.assert_ok(self.repo.run("start", "demo", "01"))
        self.save_take_clip("demo", "01", duration=3)
        self.assert_stop(self.repo.run("check", "demo", "01"), "length is")

    def test_check_and_approve_valid_clip(self):
        self.approve_ready_plan()
        self.approve_shot_with_clip("demo")
        self.assertTrue(self.repo.load_plan("demo")["shots"][0]["approved"])

    def test_approve_stops_when_check_fails(self):
        self.approve_ready_plan()
        self.assert_ok(self.repo.run("start", "demo", "01"))
        self.assert_stop(self.repo.run("approve", "demo", "01"), "cannot be approved")
        self.assertFalse(self.repo.load_plan("demo")["shots"][0]["approved"])


class AssembleTests(HarnessTest):
    def ready_two_shots(self):
        shots = [shot("01"), shot("02", description="Second fixture shot")]
        self.approve_ready_plan(shots=shots)
        return shots

    def test_assemble_requires_approved_plan(self):
        self.ready_plan()
        self.assert_stop(self.repo.run("assemble", "demo"), "plan is not approved")

    def test_assemble_requires_approved_shots(self):
        self.ready_two_shots()
        self.assert_stop(self.repo.run("assemble", "demo"), "not approved: 01, 02")

    def test_assemble_joins_approved_clips(self):
        self.ready_two_shots()
        self.approve_shot_with_clip("demo", "01")
        self.approve_shot_with_clip("demo", "02")
        result = self.repo.run("assemble", "demo")
        output = self.repo.order_dir("demo") / "final" / "final.mp4"
        self.assert_ok(result, "Created")
        self.assertTrue(output.is_file())
        self.assertGreater(output.stat().st_size, 0)

    def test_assemble_missing_music_stops(self):
        self.approve_ready_plan()
        self.approve_shot_with_clip("demo")
        missing = self.repo.root / "missing.m4a"
        self.assert_stop(
            self.repo.run("assemble", "demo", "--music", str(missing)),
            "music file not found",
        )

    def test_assemble_with_music(self):
        self.approve_ready_plan()
        self.approve_shot_with_clip("demo")
        music = self.repo.make_audio(self.repo.root / "tone.m4a")
        result = self.repo.run("assemble", "demo", "--music", str(music))
        output = Path(self.repo.order_dir("demo") / "final" / "final.mp4")
        self.assert_ok(result, "Created")
        self.assertTrue(output.is_file())


if __name__ == "__main__":
    unittest.main()
