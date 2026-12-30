"""Kontrak mode episode. Tanpa Blender. Jalankan bersama motion_validator dan benchmark_15s."""

import importlib.util
import sys

sys.dont_write_bytecode = True
import csv, json, os, unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

import motion_validator as mv
import render_orchestrator_v6 as ro

EP = os.environ.get("V6_TEST_EPISODE", "SB01_P02")
CLOSED = [False, True, True, True]


def row(i, **kw):
    r = dict(frame=i, miss=0.0, socket=None, stance={}, bones={"head": [1.0, 0, 0, 0]}, role="narration",
             hidden=CLOSED, v=0.0, shape="closed", contacts={})
    return {**r, **kw}


class EpisodeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ep = ro.load_episode(EP)
        part = cls.ep["part"]
        tag = cls.ep["tag"]
        cls.timeline = json.loads((part / f"Audio/timeline_{tag}.json").read_text())
        with (part / f"Audio/lipsync_{tag}.csv").open() as f:
            cls.csv = list(csv.DictReader(f))

    def test_timing_matches_real_sources(self):
        shots = self.ep["shots"]
        n = self.timeline["total_frames"]
        self.assertEqual(sum(s["duration_frames"] for s in shots), n)
        self.assertEqual([s["start"] for s in shots], [s["start_frame"] for s in self.timeline["shots"]])
        self.assertEqual(len(self.csv), n)
        self.assertEqual(ro.wav_frames(self.ep["audio"], 24), n)

    def test_preview_sampling_never_drifts(self):
        n = self.timeline["total_frames"]
        frames = [s["start"] + k - 1 for s in self.ep["shots"] for k in ro.samples(s["start"], s["duration_frames"], 12)]
        self.assertEqual(frames, list(range(1, n + 1, 2)))
        for s in self.ep["shots"]:
            self.assertEqual(ro.samples(s["start"], s["duration_frames"], 24), list(range(1, s["duration_frames"] + 1)))

    def test_only_the_timeline_speaker_opens_mouth(self):
        lines = self.timeline["lines"]
        for s in self.ep["shots"]:
            for who, track in s["speech"].items():
                self.assertEqual(len(track), s["duration_frames"])
                for i, (v, shape, role) in enumerate(track):
                    t = (s["start"] + i - 0.5) / 24
                    active = [l["speaker"] for l in lines if l["start"] <= t < l["end"]]
                    if who.lower() not in active:
                        self.assertEqual((v, shape), (0, "closed"), (s["id"], who, i))
                        self.assertNotEqual(role, "dialogue")

    def test_every_dialogue_line_is_visible_as_speech(self):
        for line in self.timeline["lines"]:
            if line["speaker"] == "narator":
                continue
            found = [
                (v, shape)
                for s in self.ep["shots"]
                for who, track in s["speech"].items()
                if who.lower() == line["speaker"]
                for i, (v, shape, _) in enumerate(track)
                if line["start"] <= (s["start"] + i - 0.5) / 24 < line["end"]
            ]
            self.assertTrue(found, line["id"])
            self.assertEqual({x for _, x in found}, {"closed", "narrow", "wide"}, line["id"])

    def test_visemes_follow_isolated_dialogue(self):
        # CSV dibuat terpisah dari stem dialog. Dipakai sebagai pembanding, bukan sumber.
        agree = total = 0
        for s in self.ep["shots"]:
            for who, track in s["speech"].items():
                if who.lower() not in self.csv[0]:
                    continue
                for i, (v, _, _) in enumerate(track):
                    ref = float(self.csv[s["start"] + i - 1][who.lower()])
                    if ref > 0.15:
                        total += 1
                        agree += v > 0 or track[min(i + 1, len(track) - 1)][0] > 0
        self.assertGreater(total, 300)
        self.assertGreater(agree / total, 0.9)

    def test_cuts_land_on_beats(self):
        beats = {k: round(v * 24) + 1 for k, v in self.timeline["beats"].items()}
        for s in self.ep["shots"]:
            cuts = [c["from"] for c in s["cuts"]]
            self.assertEqual(cuts[0], 1)
            self.assertEqual(cuts, sorted(set(cuts)))
            for raw, cut in zip(self.ep["raw"]["shots"][s["id"]]["cuts"], cuts):
                name = raw["at"]
                if name in beats:
                    self.assertEqual(s["start"] + cut - 1, beats[name])

    def test_contacts_name_real_targets(self):
        for s in self.ep["shots"]:
            for c in s["cuts"]:
                known = set(c["actors"]) | set(c["props"])
                for who, a in c["actors"].items():
                    self.assertTrue(set(a["hands"]) == {"l", "r"}, (s["id"], who))
                    for keys in a["hands"].values():
                        for _, h, *_ in keys:
                            if isinstance(h["to"], str):
                                self.assertIn(h["to"].split(":")[0], known, (s["id"], who, h))

    def test_signature_isolates_one_shot(self):
        base = self.ep["shots"]
        key = lambda s: ro.episode_signature(s, "env", "light")
        diff = lambda new: [a["id"] for a, b in zip(base, new) if key(a) != key(b)]
        self.assertEqual(diff(deepcopy(base)), [])
        for edit in (
            lambda s: s["cuts"][0]["camera"].update(lens=99),
            lambda s: next(iter(s["cuts"][0]["actors"].values()))["gaze"].append([5, [0, 0, 0]]),
            lambda s: next(iter(s["cuts"][-1]["actors"].values()))["hands"]["l"][0][1].update(grip=0.123),
            lambda s: s["cuts"][0].update(stage="Lain"),
            lambda s: s["cuts"][0].update(lights={"X": {}}),
            lambda s: next(iter(s["speech"].values())).__setitem__(0, [0.4, "wide", "dialogue"]),
        ):
            new = deepcopy(base)
            edit(new[1])
            self.assertEqual(diff(new), [base[1]["id"]])
        new = deepcopy(base)
        for s in new:
            s.update(subtitle="revisi", mix_db=-3)
        self.assertEqual(diff(new), [])

    def test_same_shot_moved_by_whole_preview_steps_is_reused(self):
        s = self.ep["shots"][2]
        moved = {**s, "start": s["start"] + 48}
        odd = {**s, "start": s["start"] + 1}
        key = lambda x: ro.episode_signature(x, "env", "light")
        self.assertEqual(key(s), key(moved))
        self.assertNotEqual(key(s), key(odd))
        self.assertEqual(ro.episode_signature(s, "env", "hd"), ro.episode_signature(odd, "env", "hd"))

    def test_resume_only_requests_missing_frames(self):
        with TemporaryDirectory(dir=ro.HERE / "Output") as d:
            root = Path(d)
            jobs = ro.episode_plan(self.ep["shots"], root, "light", "env")
            self.assertTrue(all(len(j["missing"]) == j["count"] for j in jobs))
            j = jobs[3]
            f = Path(j["folder"])
            f.mkdir(parents=True)
            (f / ".hash").write_text(j["key"])
            for i in range(1, j["count"] + 1):
                if i not in (4, 9):
                    (f / f"frame_{i:04d}.jpg").write_bytes(b"\xff\xd8" + bytes(6000) + b"\xff\xd9")
            again = ro.episode_plan(self.ep["shots"], root, "light", "env")[3]
            self.assertEqual(again["missing"], [4, 9])
            changed = deepcopy(self.ep["shots"])
            changed[3]["cuts"][0]["camera"]["lens"] = 50
            plan = ro.episode_plan(changed, root, "light", "env")
            self.assertEqual(len(plan[3]["missing"]), plan[3]["count"])
            self.assertEqual(plan[2]["key"], jobs[2]["key"])

    def test_captions_follow_speech(self):
        cues = self.ep["captions"]
        lines = {l["id"]: l for l in self.timeline["lines"]}
        end = 0
        for c in cues:
            words = " ".join(c["lines"]).split()
            self.assertTrue(1 <= len(words) <= 6, c)
            self.assertLessEqual(len(c["lines"]), 2)
            self.assertFalse(set("[]/") & set("".join(c["lines"])), c)
            self.assertGreaterEqual(c["start"], end)
            self.assertGreaterEqual(c["end"] - c["start"], 0.5, c)
            l = lines[c["line"]]
            self.assertGreaterEqual(c["start"], l["start"] - 0.05)
            self.assertLessEqual(c["end"], l["end"] + 0.45)
            if c.get("accent"):
                self.assertTrue(any(c["accent"] in x for x in c["lines"]))
            end = c["end"]
        self.assertEqual({c["line"] for c in cues}, set(lines))
        for k, l in lines.items():
            raw = l["sub_id"].translate(str.maketrans("", "", "[]/\"")).split()
            got = " ".join(" ".join(c["lines"]) for c in cues if c["line"] == k).replace('"', "").split()
            self.assertEqual(raw, got)


class EpisodeCommandTests(unittest.TestCase):
    def tree(self):
        return sorted(str(p) for p in (ro.HERE / "Output").rglob("*"))

    def test_plan_writes_nothing(self):
        before = self.tree()
        ro.episode_main(["--episode", EP, "--plan"], echo=lambda *a: None)
        self.assertEqual(before, self.tree())

    @unittest.skipUnless(importlib.util.find_spec("numpy"), "numpy hanya ada di Python Blender/Codex")
    def test_inside_layered_head(self):
        """Tengkorak dan cangkang rambut bertumpuk: titik di antara keduanya tetap terhitung di dalam rambut."""
        import numpy as np
        from motion_validator import inside

        def cube(r):
            v = np.array([(x, y, z) for x in (-r, r) for y in (-r, r) for z in (-r, r)], float)
            quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
            return np.array([v[[a, b, c]] for q in quads for a, b, c in (q[:3], (q[0], q[2], q[3]))])

        mesh = np.concatenate([cube(1), cube(1.2)])
        points = np.array([(0, 0, 0), (0, 0, 1.1), (0, 0, 1.3), (3, 0, 0)], float)
        self.assertEqual(inside(points, mesh).tolist(), [True, True, False, False])

    def test_gaze_change_blinks_unless_beat_forbids(self):
        from character_acting import blink_times

        gaze = lambda extra: [[-30, "A"], [40, "B", extra]]
        self.assertIn(41, blink_times("x", 1, 60, gaze({}), []))
        self.assertFalse([t for t in blink_times("x", 1, 60, gaze({"blink": False}), []) if 25 <= t <= 60])

    def test_caption_position_per_cue(self):
        lines = ro.load_episode(EP)["raw"], ro.read(ro.ROOT / ro.load_episode(EP)["raw"]["part"] / "Audio/timeline_p02.json")
        cues = ro.caption_cues(lines[1]["lines"], {"L01": 1000, "L01#2": 304})
        self.assertEqual([c.get("y") for c in cues if c["line"] == "L01"], [1000, 304, 1000, 1000])
        self.assertEqual({c.get("y") for c in cues if c["line"] != "L01"}, {None})

    def test_solid_change_invalidates_checks(self):
        from copy import deepcopy

        shot = ro.load_episode(EP)["shots"][3]
        other = deepcopy(shot)
        other["solids"]["props"]["MapBiru"][1][2] += 0.01
        a, b = (ro.episode_signature(x, {}, "light") for x in (shot, other))
        self.assertEqual([k for k in a if a[k] != b[k]], ["props"])

    def test_hd_refuses_without_approval(self):
        with self.assertRaisesRegex(SystemExit, "ACC"):
            ro.episode_main(["--episode", EP, "--hd"], echo=lambda *a: None)

    def test_outputs_stay_in_part_folder(self):
        self.assertEqual(ro.episode_root("SB01_P02", "light"), ro.OUTPUT / "SB01" / "P02" / "light")
        with self.assertRaises(SystemExit):
            ro.load_episode("../SB01_P02")

    def test_caption_conflict_reports_face_and_evidence(self):
        layout = [dict(start=0.0, end=1.0, bounds=[100, 420, 260, 450])]
        shot = [dict(id="Sh01", start=1, duration_frames=24)]
        box = lambda y: {"Damar": [0.3, y, 0.7, y + 0.2, 1.0]}
        self.assertEqual(ro.caption_conflicts(layout, shot, {"Sh01": [box(0.1)] * 24}, 360), [])
        hit = ro.caption_conflicts(layout, shot, {"Sh01": [box(0.6)] * 24}, 360)
        self.assertEqual([(h["object"], h["frames"]) for h in hit], [("Damar", 24)])


class EpisodeValidatorTests(unittest.TestCase):
    ok = staticmethod(lambda n=4: {"Damar": [row(i) for i in range(1, n + 1)]})

    def test_wrong_speaker(self):
        t = self.ok()
        t["Damar"][1].update(role="dialogue", v=0.4, shape="wide", hidden=[False] * 4)
        with self.assertRaises(mv.MotionError):
            mv.validate_episode(t, 4, [1], {"Damar": ["narration"] * 4})
        mv.validate_episode(t, 4, [1], {"Damar": ["narration", "dialogue", "narration", "narration"]})

    def test_narration_keeps_mouth_closed(self):
        t = self.ok()
        t["Damar"][2].update(v=0.3, shape="wide", hidden=[False] * 4)
        with self.assertRaises(mv.MotionError):
            mv.validate_episode(t, 4, [1], {"Damar": ["narration"] * 4})

    def test_cut_is_not_continuous_motion(self):
        t = self.ok()
        for r in t["Damar"][2:]:
            r["bones"] = {"head": [0.0, 1, 0, 0]}
        roles = {"Damar": ["narration"] * 4}
        with self.assertRaises(mv.MotionError):
            mv.validate_episode(t, 4, [1], roles)
        mv.validate_episode(t, 4, [1, 3], roles)

    def test_contact_error_is_reported_per_action(self):
        t = self.ok()
        t["Damar"][0]["contacts"] = {"r Bubur": 0.004}
        t["Damar"][1]["contacts"] = {"r Bubur": 0.009}
        q = mv.validate_episode(t, 4, [1], {"Damar": ["narration"] * 4})
        self.assertEqual(q["contacts"]["Damar r Bubur"], {"frames": 2, "max_m": 0.009})
        t["Damar"][1]["contacts"] = {"r Bubur": 0.0151}
        with self.assertRaisesRegex(mv.MotionError, "Bubur"):
            mv.validate_episode(t, 4, [1], {"Damar": ["narration"] * 4})

    def test_actor_absent_from_a_cut(self):
        t = self.ok()
        t["Damar"] = t["Damar"][:2]
        q = mv.validate_episode(t, 4, [1, 3], {"Damar": ["narration"] * 4})
        self.assertEqual(q["actors"]["Damar"]["frames"], 2)


if __name__ == "__main__":
    unittest.main()
