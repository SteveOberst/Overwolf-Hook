"""Test the compatibility watcher's decisions without network or Overwolf files."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "compat"))
import watch


def entry(version, **changes):
    setup = {"url": f"https://setup.overwolf.com/{version}/OverwolfSetup.7z", "md5": "a" * 32, **changes}
    return {"version": version, "fullSetup": setup}


CURRENT = {"channel": "current", "version": "0.318.0.12", "percent": 100}
RELEASE = {"name": "v1.0.2", "ref": "v1.0.2", "fingerprint": "release"}
MAIN = {"name": "main", "ref": "HEAD", "fingerprint": "main"}


def state_with(**results):
    return {"schema": 1, "results": {"0.318.0.12": {
        key: {"sdk": key, "checked_at": "", "passed": ok, "checks": {"overlay_lifecycle": ok}}
        for key, ok in results.items()}}}


class WatchTests(unittest.TestCase):
    def test_reads_current_and_rollout(self):
        found = watch.published_versions({"updateVersionInfo64": entry("0.318.0.12"),
                                          "updatePhasedVersionInfo64": entry("0.319.0.6"), "phasedPercent": 15})
        self.assertEqual([(v["version"], v["percent"]) for v in found], [("0.318.0.12", 100), ("0.319.0.6", 15)])

    def test_same_version_is_listed_once(self):
        found = watch.published_versions({"updateVersionInfo64": entry("0.318.0.12"),
                                          "updatePhasedVersionInfo64": entry("0.318.0.12")})
        self.assertEqual(len(found), 1)

    def test_rejects_unexpected_responses(self):
        for info in ({}, {"updateVersionInfo64": entry("../x")},
                     {"updateVersionInfo64": entry("0.318.0.12", url="https://example.com/a.7z")},
                     {"updateVersionInfo64": entry("0.318.0.12", md5="")}):
            with self.subTest(info=info), self.assertRaises(watch.CheckError):
                watch.published_versions(info)

    def test_only_missing_combinations_are_pending(self):
        self.assertEqual(watch.pending(state_with(release=True), [CURRENT], [RELEASE, MAIN]), [(CURRENT, MAIN)])
        self.assertEqual(watch.pending(state_with(release=False, main=True), [CURRENT], [RELEASE, MAIN]), [])
        same_code = {**MAIN, "fingerprint": "release"}
        self.assertEqual(len(watch.pending(state_with(), [CURRENT], [RELEASE, same_code])), 1)

    def badge(self, state):
        watch.update_state(state, [CURRENT], [RELEASE, MAIN], "2026-12-22T10:00:00+00:00")
        with tempfile.TemporaryDirectory() as folder:
            watch.write_outputs(state, Path(folder))
            badge = json.loads((Path(folder) / "badge-compat.json").read_text(encoding="utf-8"))
        return badge["label"], badge["message"], badge["color"]

    def test_badge_reports_the_release_result(self):
        label = "Overwolf 0.318.0.12"
        self.assertEqual(self.badge(state_with(release=True, main=False)), (label, "no problems found", "brightgreen"))
        self.assertEqual(self.badge(state_with(release=False, main=True)), (label, "problems found", "red"))
        self.assertEqual(self.badge(state_with(main=True)), (label, "not checked", "lightgrey"))

    def test_old_versions_are_pruned_numerically(self):
        state = {"schema": 1, "results": {f"0.{n}.0.0": {} for n in range(90, 90 + watch.KEPT_VERSIONS + 5)}}
        watch.update_state(state, [CURRENT], [MAIN], "now")
        self.assertEqual(len(state["results"]), watch.KEPT_VERSIONS)
        self.assertNotIn("0.90.0.0", state["results"])
        self.assertIn("0.114.0.0", state["results"])

    def test_problems_are_grouped_per_version(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "problems.json"
            checks = {"overlay_lifecycle": False, "game_state": True}
            watch.write_problems([("0.319.0.6", "v1.0.2", checks), ("0.319.0.6", "main", checks)], path)
            issues = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(len(issues), 1)
        self.assertIn("`overlay_lifecycle`", issues[0]["body"])
        self.assertNotIn("game_state", issues[0]["body"])


if __name__ == "__main__":
    unittest.main()
