# Changelog

All notable changes to this repo are recorded here.

## 2027-01-01

### Added

- Cuti-style `inspect` and `loop` commands: one harness loop reads order state, runs ready `start`/`assemble` tools, logs each step to `loop.jsonl`, and stops at plan, generation, review, or approval gates.
- Loop tests that cover waiting gates, take admission, technical check, exhausted takes, and assemble, without calling a video model.
- Harness CLI tests in `tests/` for `new`, `status`, `approve-plan`, `start`, `check`, `approve`, and `assemble`.
- Temp harness trees and ffmpeg fixture clips so tests never write into real `projects/` orders.
- `CHANGELOG.md` and Cursor rules that require a changelog entry and harness tests on later tasks.

## 2026-12-31

### Added

- Shot look skill: every shot prompt must name camera, gaze, and light.

## 2026-12-29

### Added

- Video harness, skills, templates, and agent rules for planning, generating, reviewing, and assembling product videos.
