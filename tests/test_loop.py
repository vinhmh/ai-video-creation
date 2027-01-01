"""CLI tests for the Cuti-style inspect and loop commands."""

import json
import unittest

from helpers import shot
from test_video import HarnessTest


class LoopHarnessTest(HarnessTest):
    def events(self, order="demo"):
        path = self.repo.order_dir(order) / "loop.jsonl"
        if not path.is_file():
            return []
        return [json.loads(line) for line in path.read_text().splitlines() if line]

    def last_json(self, result):
        text = result.stdout.strip()
        start = text.find("{")
        self.assertNotEqual(start, -1, result.stdout)
        return json.loads(text[start:])


class InspectTests(LoopHarnessTest):
    def test_inspect_missing_order_stops(self):
        self.assert_stop(self.repo.run("inspect", "missing"), "does not exist")

    def test_inspect_empty_plan_waits_for_agent(self):
        self.create_order()
        result = self.repo.run("inspect", "demo")
        self.assert_ok(result)
        payload = self.last_json(result)
        self.assertEqual(payload["status"], "waiting_agent")
        self.assertEqual(payload["next"]["tool"], "video_project_plan")
        self.assertTrue(self.events())

    def test_inspect_unapproved_plan_waits_for_approve_plan(self):
        self.ready_plan()
        payload = self.last_json(self.repo.run("inspect", "demo"))
        self.assertEqual(payload["status"], "waiting_agent")
        self.assertEqual(payload["next"]["tool"], "approve-plan")
        self.assertFalse(self.repo.load_plan("demo")["plan_approved"])


class LoopTests(LoopHarnessTest):
    def test_loop_does_not_approve_the_plan(self):
        self.ready_plan()
        result = self.repo.run("loop", "demo")
        self.assert_ok(result)
        payload = self.last_json(result)
        self.assertEqual(payload["next"]["tool"], "approve-plan")
        self.assertFalse(self.repo.load_plan("demo")["plan_approved"])

    def test_loop_starts_a_take_then_waits_for_the_clip(self):
        self.approve_ready_plan()
        result = self.repo.run("loop", "demo")
        self.assert_ok(result, "Take 1/3")
        payload = self.last_json(result)
        self.assertEqual(payload["status"], "waiting_external")
        self.assertEqual(payload["next"]["tool"], "generate-shot")
        self.assertEqual(self.repo.load_plan("demo")["shots"][0]["takes"], 1)
        tools = [event.get("tool") for event in self.events() if event["type"] == "tool/call"]
        self.assertEqual(tools, ["start"])

    def test_loop_does_not_start_a_second_take_while_the_clip_is_missing(self):
        self.approve_ready_plan()
        self.assert_ok(self.repo.run("loop", "demo"), "Take 1/3")
        result = self.repo.run("loop", "demo")
        self.assert_ok(result)
        payload = self.last_json(result)
        self.assertEqual(payload["status"], "waiting_external")
        self.assertEqual(self.repo.load_plan("demo")["shots"][0]["takes"], 1)

    def test_loop_checks_a_good_clip_and_waits_for_shot_approval(self):
        self.approve_ready_plan()
        self.assert_ok(self.repo.run("loop", "demo"))
        self.save_take_clip("demo", "01")
        result = self.repo.run("loop", "demo")
        self.assert_ok(result)
        payload = self.last_json(result)
        self.assertEqual(payload["status"], "waiting_agent")
        self.assertEqual(payload["next"]["tool"], "approve")
        self.assertFalse(self.repo.load_plan("demo")["shots"][0]["approved"])

    def test_loop_failed_check_waits_for_review(self):
        self.approve_ready_plan()
        self.assert_ok(self.repo.run("start", "demo", "01"))
        self.save_take_clip("demo", "01", width=640, height=480)
        result = self.repo.run("loop", "demo")
        self.assert_ok(result)
        payload = self.last_json(result)
        self.assertEqual(payload["next"]["tool"], "review-shot")
        self.assertIn("size is 640x480", payload["next"]["problems"][0])
        self.assertEqual(self.repo.load_plan("demo")["shots"][0]["takes"], 1)

    def test_loop_stops_when_takes_are_exhausted(self):
        self.approve_ready_plan()
        for _ in range(self.repo.config["max_takes_per_shot"]):
            self.assert_ok(self.repo.run("start", "demo", "01"))
        self.save_take_clip("demo", "01", fps=12)
        self.assert_stop(self.repo.run("loop", "demo"), "used all 3 takes")

    def test_loop_assembles_after_every_shot_is_approved(self):
        shots = [shot("01"), shot("02", description="Second fixture shot")]
        self.approve_ready_plan(shots=shots)
        self.approve_shot_with_clip("demo", "01")
        self.approve_shot_with_clip("demo", "02")
        result = self.repo.run("loop", "demo")
        output = self.repo.order_dir("demo") / "final" / "final.mp4"
        self.assert_ok(result, "Created")
        payload = self.last_json(result)
        self.assertEqual(payload["status"], "completed")
        self.assertTrue(output.is_file())

    def test_loop_is_completed_when_final_already_exists(self):
        self.approve_ready_plan()
        self.approve_shot_with_clip("demo")
        self.assert_ok(self.repo.run("assemble", "demo"), "Created")
        payload = self.last_json(self.repo.run("loop", "demo"))
        self.assertEqual(payload["status"], "completed")


if __name__ == "__main__":
    unittest.main()
