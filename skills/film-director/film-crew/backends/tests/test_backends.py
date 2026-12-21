"""Unit tests, no network, no money: Seedance / HappyHorse prompt rewrites are idempotent, video/image and feed
detection, which EvoLink model each sheet goes to and the refusals, every input JSON uses only the fields (and enum
values) of that model's EvoLink schema (tests/evolink-schemas.json, read 2026-12-20), a job estimated, generated once
inside the budget, waited and downloaded (fake CLI), and `request` runs no command.

    python3 -B -m unittest discover -s tests -v      (in the backends folder)
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import socket
import struct
import subprocess
import sys
import tempfile
import unittest
import urllib.request
import zlib
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
PLUGIN = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PLUGIN / "scripts"), str(PLUGIN / "local")]

import evolink  # noqa: E402
import filmgen  # noqa: E402
import sheets  # noqa: E402

SCHEMAS = json.loads((Path(__file__).with_name("evolink-schemas.json")).read_text(encoding="utf-8"))


def png(path: Path, w: int = 640, h: int = 360) -> None:
    raw = (b"\x00" + bytes([200, 200, 205]) * w) * h
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))  # noqa: E731
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


class Rewrite(unittest.TestCase):
    plain = {"name": "u1", "seed": 3, "duration": 5, "resolution": "720P", "ratio": "16:9", "audio": True,
             "prompt": "图1是一只猫，图2是一只狗；图10是一张木桌，@图片3 是旧写法；视频1是走位。",
             "reference_images": ["a.png", "b.png"], "model": "seedance-2.6"}

    def test_plain_sheet_is_rewritten(self):
        r = evolink.rewrite_seedance(self.plain)
        self.assertNotIn("seed", r)
        self.assertEqual(r["resolution"], "720p")
        self.assertEqual(r["prompt"], "@image1是一只猫，@image2是一只狗；@image10是一张木桌，@image3 是旧写法；@video1是走位。")
        self.assertEqual(self.plain["resolution"], "720P")  # the sheet itself is not touched

    def test_idempotent(self):
        once = evolink.rewrite_seedance(self.plain)
        twice = evolink.rewrite_seedance(once)
        self.assertEqual(json.dumps(twice, ensure_ascii=False), json.dumps(once, ensure_ascii=False))
        hh = evolink.rewrite_happyhorse_refs("[Image 1] walks to 图2")
        self.assertEqual(hh, "character1 walks to character2")
        self.assertEqual(evolink.rewrite_happyhorse_refs(hh), hh)


class KindAndFeed(unittest.TestCase):
    def test_kind(self):
        self.assertEqual(sheets.kind({"name": "a", "prompt": "p"}), "video")
        self.assertEqual(sheets.kind({"name": "a", "prompt": "p", "size": "1536x864"}), "image")
        self.assertEqual(sheets.kind({"name": "a", "prompt": "p", "images": ["x.png"]}), "image")
        self.assertEqual(sheets.kind({"name": "a", "prompt": "p", "model": "gpt-image-2.6-flare"}), "image")
        self.assertEqual(sheets.kind({"name": "a", "prompt": "p", "kind": "image"}), "image")
        self.assertEqual(sheets.kind({"name": "a", "prompt": "p", "kind": "video", "n": 1}), "video")

    def test_feed(self):
        f = lambda **kw: sheets.feed({"name": "a", "prompt": "p", **kw})  # noqa: E731
        self.assertEqual(f(), "t2v")
        self.assertEqual(f(first_frame="a.png"), "first_frame")
        self.assertEqual(f(first_frame="a.png", last_frame="b.png"), "first_last")
        self.assertEqual(f(reference_images=["a.png"]), "refs")
        self.assertEqual(f(reference_video="v.mp4"), "ref_video")
        self.assertEqual(f(reference_video="v.mp4", reference_images=["a.png"]), "ref_video")
        self.assertEqual(f(size="1536x864"), "t2i")
        self.assertEqual(f(images=["a.png"]), "edit")
        for bad in ({"last_frame": "b.png"}, {"first_frame": "a.png", "reference_images": ["c.png"]},
                    {"first_frame": "a.png", "reference_video": "v.mp4"}):
            with self.assertRaises(ValueError):
                f(**bad)


class ModelChoice(unittest.TestCase):
    def test_every_name_goes_to_evolink_and_unknown_ones_are_refused(self):
        b = lambda **kw: sheets.backend({"name": "a", "prompt": "p", **kw})  # noqa: E731
        for model in (None, "wan3.0-video", "wan3.0-video-prime", "wan3.0", "happyhorse-1.1", "happyhorse-1.1-r2v",
                      "seedance-2.6", "seedance-2.5", "doubao-seedance-2-5-260628", "seedance-2.6-video-extend",
                      "minimax-h3", "MiniMax-H3-Max", "seedance-2.6-image-to-video", "minimax-h3-max-text-to-video"):
            self.assertIs(b(model=model), evolink, model)
        self.assertIs(b(size="1536x864"), evolink)
        self.assertIs(b(model="gpt-image-2.6-sunburst"), evolink)
        for bad in ({"model": "kling-4.0"}, {"model": "seedance-9"}, {"size": "1536x864", "model": "wan3.0-video"}):
            with self.assertRaises(ValueError):
                b(**bad)

    def test_family_and_feed_pick_the_model(self):
        expect = {
            (None, "t2v"): "wan3.0-text-to-video", ("wan3.0-video", "first_last"): "wan3.0-image-to-video",
            ("wan3.0-video-prime", "refs"): "wan3.0-prime-reference-video",
            ("happyhorse-1.1", "first_frame"): "happyhorse-1.1-image-to-video",
            ("happyhorse-1.1-r2v", "refs"): "happyhorse-1.1-reference-to-video",
            ("seedance-2.6", "t2v"): "seedance-2.6-text-to-video",
            ("seedance-2.6", "first_last"): "seedance-2.6-image-to-video",
            ("seedance-2.6", "ref_video"): "seedance-2.6-reference-to-video",
            ("seedance-2.6-video-extend", "ref_video"): "seedance-2.6-video-extend",
            ("seedance-2.5", "refs"): "seedance-2.5-reference-to-video",
            ("minimax-h3", "first_frame"): "minimax-h3-max-image-to-video",
            ("MiniMax-H3-Max", "ref_video"): "minimax-h3-max-reference-to-video",
        }
        for (model, feed), want in expect.items():
            self.assertEqual(evolink.video_model({"name": "a", "model": model}, feed)[1], want, (model, feed))
        for model, feed in (("happyhorse-1.1", "first_last"), ("happyhorse-1.1", "ref_video"),
                            ("seedance-2.6-image-to-video", "t2v"), ("happyhorse-1.1-t2v", "first_frame"),
                            ("seedance-2.6-video-extend", "refs"), ("seedance-2.0", "t2v")):
            with self.assertRaises(ValueError):
                evolink.video_model({"name": "a", "model": model}, feed)

    def test_problem(self):
        job = {"name": "a", "prompt": "p", "duration": 4}
        self.assertIn("duration must be 5..15 s", evolink.problem({**job, "model": "minimax-h3"}))
        self.assertIn("ratio other than adaptive", evolink.problem({**job, "model": "minimax-h3", "duration": 5,
                                                                     "ratio": "adaptive"}))
        self.assertEqual(evolink.problem({**job, "model": "seedance-2.6"}), "")
        self.assertIn("duration must be 4..30 s", evolink.problem({**job, "model": "seedance-2.6", "duration": 31}))
        self.assertIn("resolution", evolink.problem({**job, "model": "seedance-2.6", "resolution": "480P"}))  # 2.6: no 480p
        self.assertEqual(evolink.problem({**job, "model": "seedance-2.5", "resolution": "480P"}), "")
        self.assertIn("seedance-2.6", evolink.problem({**job, "model": "seedance-2.0"}))
        self.assertIn("at most 16", evolink.problem({"name": "i", "prompt": "p", "images": ["a.png"] * 17}))
        self.assertIn("multiples of 16", evolink.problem({"name": "i", "prompt": "p", "size": "1000x1000"}))
        self.assertIn("duration must be 2..15 s", evolink.problem({"name": "a", "prompt": "p", "duration": 16}))
        self.assertEqual(evolink.problem({"name": "a", "prompt": "p", "duration": 2, "resolution": "480P"}), "")
        self.assertIn("resolution", evolink.problem({"name": "a", "prompt": "p", "model": "happyhorse-1.1",
                                                     "resolution": "480P"}))


class Inputs(unittest.TestCase):
    """Every input JSON, feed by feed, against the EvoLink schema of its model: only known fields, required ones
    present, enum values allowed."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        for n in ("a", "b"):
            png(self.dir / f"{n}.png")
        (self.dir / "v.mp4").write_bytes(b"\x00\x00\x00\x18ftypmp42")

    def tearDown(self):
        self.tmp.cleanup()

    def sheets(self):
        a, b, v = (str(self.dir / x) for x in ("a.png", "b.png", "v.mp4"))
        common = {"duration": 5, "resolution": "720P", "ratio": "16:9", "audio": True, "prompt_extend": False, "seed": 3}
        feeds = {"t2v": {}, "first_frame": {"first_frame": a}, "first_last": {"first_frame": a, "last_frame": b},
                 "refs": {"reference_images": [a, b]}, "ref_video": {"reference_video": v, "reference_images": [a]}}
        for family, table in evolink.VIDEO.items():
            for feed in table:
                extra = {"resolution": "768P"} if family == "minimax-h3" else {}
                yield {"name": f"{family}-{feed}", "model": family, "prompt": "图1 and 视频1", **common, **extra,
                       **feeds[feed]}
        yield {"name": "ext", "model": "seedance-2.6-video-extend", "prompt": "将视频1向后延长 5 秒", **common,
               "reference_video": v}
        yield {"name": "img-t2i", "prompt": "a cup", "size": "1536x864", "quality": "high", "n": 1}
        yield {"name": "img-edit", "prompt": "Image 1 as a photo", "images": [a, b], "model": "gpt-image-2.6-flare"}

    def test_inputs_match_the_schemas(self):
        seen = set()
        for job in self.sheets():
            payload = evolink.build_payload(job)
            model, inp = payload["model"], payload["input"]
            schema = SCHEMAS.get(model)
            if schema is None and model.startswith("wan3.0-prime"):
                schema = SCHEMAS[model.replace("-prime", "")]   # the prime queue takes the same fields
            self.assertIsNotNone(schema, model)
            self.assertLessEqual(set(inp), set(schema["fields"]), (job["name"], set(inp) - set(schema["fields"])))
            self.assertLessEqual(set(schema["required"]), set(inp), job["name"])
            for k, allowed in schema["enums"].items():
                if k in inp:
                    self.assertIn(inp[k], allowed, (job["name"], k))
            seen.add(model)
        self.assertGreaterEqual(len(seen), 18)

    def test_files_stay_references_until_sent(self):
        a = str(self.dir / "a.png")
        p = evolink.build_payload({"name": "f", "model": "seedance-2.6", "prompt": "p", "duration": 4, "first_frame": a,
                                   "last_frame": str(self.dir / "b.png"), "ratio": "16:9", "return_last_frame": True})
        self.assertEqual(p["input"]["aspect_ratio"], "adaptive")              # image-to-video takes adaptive only
        self.assertEqual(p["input"]["image_urls"][0], {"path": a, "sha256": evolink.sha256(a)})
        self.assertEqual(p["dropped"], ["return_last_frame"])                 # EvoLink returns no last frame
        chained = evolink.build_payload({"name": "n2", "model": "wan3.0", "prompt": "p", "first_frame": "@n1"})
        self.assertEqual(chained["input"]["image_start"], {"last_frame_of": "n1"})
        with self.assertRaises(ValueError):
            evolink.wire_input(chained["input"], self.dir, None)               # n1 has no clip yet
        wire, used = evolink.wire_input(chained["input"], self.dir, None, placeholder_ok=True)
        self.assertTrue(used and wire["image_start"].startswith("https://example.invalid/n1"))

    def test_values_follow_the_sheet(self):
        p = evolink.build_payload({"name": "m", "model": "minimax-h3", "prompt": "图1", "duration": 6,
                                   "resolution": "768P", "audio": False, "seed": 1})
        self.assertEqual(p["input"], {"prompt": "图1", "duration": 6, "quality": "768p", "aspect_ratio": "16:9"})
        self.assertEqual(p["dropped"], ["seed", "audio"])                      # no such switch on EvoLink
        hh = evolink.build_payload({"name": "h", "model": "happyhorse-1.1", "prompt": "[Image 1] runs", "duration": 3,
                                    "reference_images": [str(self.dir / "a.png")], "seed": 4, "ratio": "adaptive"})
        self.assertEqual((hh["model"], hh["input"]["prompt"], hh["input"]["aspect_ratio"], hh["input"]["seed"]),
                         ("happyhorse-1.1-reference-to-video", "character1 runs", "16:9", 4))
        wan = evolink.build_payload({"name": "w", "prompt": "p", "duration": 15})
        self.assertEqual(wan["input"], {"prompt": "p", "duration": 15, "quality": "1080p", "aspect_ratio": "16:9",
                                        "generate_audio": True})
        img = evolink.build_payload({"name": "i", "prompt": "p", "size": "1536x864"})
        self.assertEqual((img["model"], img["input"]), ("gpt-image-2.6-sunburst",
                                                         {"prompt": "p", "size": "1536x864", "quality": "high", "n": 1}))


class FakeCLI(evolink.Client):
    """Answers the evolink commands from a script; records every call; writes the downloaded file."""

    def __init__(self, budget, usd=1.0, gen=None, waits=None, video=b"\x00\x00\x00\x18ftypmp42"):
        super().__init__(budget, binary="evolink-fake")
        self.usd, self.gen, self.video, self.calls = usd, gen, video, []
        self.waits = list(waits or [{"task": {"id": "t1", "status": "completed"}}])

    def cli(self, args, timeout=600):
        self.calls.append(args[0])
        if args[0] == "upload":
            return {"ok": True, "file_url": f"https://files.example.invalid/{Path(args[1]).name}",
                    "upload_id": "u1", "expires_at": "2099-01-01T00:00:00Z"}
        if args[0] == "estimate":
            return {"ok": True, "quote_id": "q1", "amounts": {"usd": str(self.usd), "credits": str(self.usd * 68)},
                    "expires_at": "2099-01-01T00:00:00Z", "input_valid": True, "problems": [], "warnings": []}
        if args[0] == "generate":
            return self.gen if self.gen is not None else {"ok": True, "task_id": "t1"}
        if args[0] == "tasks":
            return self.waits.pop(0) if len(self.waits) > 1 else self.waits[0]
        if args[0] == "download":
            Path(args[args.index("--output") + 1]).write_bytes(self.video)
            return {"ok": True}
        raise AssertionError(args)


class TaskFlow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cwd = os.getcwd()
        os.chdir(self.root)  # logs/ lands here
        png(self.root / "a.png")
        self.out = self.root / "clips"
        self.patches = [mock.patch.object(evolink.time, "sleep", lambda _s: None),
                        mock.patch.object(evolink, "log", lambda *_a, **_k: None),
                        mock.patch.object(evolink, "probe", lambda _v: {"format": {"duration": "5.04"},
                                                                         "streams": [{"width": 640, "height": 360}]})]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        os.chdir(self.cwd)
        self.tmp.cleanup()

    def line(self) -> dict:
        return json.loads((self.root / "logs" / "results.jsonl").read_text().splitlines()[-1])

    def test_estimate_generate_wait_download(self):
        job = {"name": "k1", "model": "seedance-2.6", "prompt": "p", "duration": 5, "first_frame": "a.png"}
        cli = FakeCLI(5.0, usd=1.56, waits=[{"task": {"id": "t1", "status": "processing"}},
                                             {"task": {"id": "t1", "status": "completed"}}])
        self.assertTrue(evolink.one(job, cli, self.out, self.root / "logs" / "results.jsonl"))
        state = json.loads((self.out / "k1.json").read_text())
        self.assertEqual((state["status"], state["task_id"], state["payload"]["model"]),
                         ("DOWNLOADED", "t1", "seedance-2.6-image-to-video"))
        self.assertEqual((state["usage"]["duration"], state["usage"]["usd"]), (5, 1.56))
        self.assertEqual(set(state["timing"]), {"submit_time", "end_time"})
        self.assertEqual(cli.calls, ["upload", "estimate", "generate", "tasks", "tasks", "download"])
        sent = json.loads((self.root / "logs" / "evolink" / "k1.input.json").read_text())
        self.assertEqual(sent["image_urls"], ["https://files.example.invalid/a.png"])
        self.assertAlmostEqual(cli.spent, 1.56)
        self.assertTrue(self.line()["ok"])
        again = FakeCLI(5.0)
        self.assertTrue(evolink.run_job(job, self.out, again)["status"] == "DOWNLOADED" and again.calls == [])
        with self.assertRaises(RuntimeError):
            evolink.run_job({**job, "prompt": "another"}, self.out, again)   # same name, other parameters

    def test_over_budget_is_never_generated(self):
        job = {"name": "k2", "model": "seedance-2.6", "prompt": "p", "duration": 5}
        cli = FakeCLI(1.0, usd=1.56)
        self.assertFalse(evolink.one(job, cli, self.out, self.root / "logs" / "results.jsonl"))
        self.assertNotIn("generate", cli.calls)
        self.assertIn("over the approved", self.line()["error"])
        no_budget = FakeCLI(None)
        self.assertFalse(evolink.one({**job, "name": "k3"}, no_budget, self.out, self.root / "r.jsonl"))
        self.assertNotIn("generate", no_budget.calls)

    def test_lost_generate_answer_is_never_resent(self):
        job = {"name": "k4", "model": "minimax-h3", "prompt": "p", "duration": 5}
        cli = FakeCLI(10.0, gen={"ok": False, "error": {"message": "timeout"}})
        self.assertFalse(evolink.one(job, cli, self.out, self.root / "r.jsonl"))
        self.assertFalse(evolink.one(job, cli, self.out, self.root / "r.jsonl"))
        self.assertEqual(cli.calls.count("generate"), 1)
        self.assertEqual(json.loads((self.out / "k4.json").read_text())["status"], "dispatching")

    def test_failed_task_is_recorded(self):
        job = {"name": "k5", "model": "wan3.0", "prompt": "p", "duration": 2}
        cli = FakeCLI(10.0, waits=[{"task": {"id": "t1", "status": "failed", "error": {"message": "sensitive"}}}])
        self.assertFalse(evolink.one(job, cli, self.out, self.root / "r.jsonl"))
        state = json.loads((self.out / "k5.json").read_text())
        self.assertEqual((state["status"], state["failure"]["status"]), ("FAILED", "failed"))
        self.assertEqual(cli.calls.count("generate"), 1)

    def test_chained_first_frame_is_cut_and_uploaded(self):
        self.out.mkdir()
        (self.out / "n1.mp4").write_bytes(b"clip")
        cut = mock.patch.object(evolink, "last_frame", lambda v, dst: (png(dst), dst)[1])
        with cut:
            job = {"name": "n2", "model": "seedance-2.5", "prompt": "p", "duration": 4, "first_frame": "@n1"}
            self.assertTrue(evolink.one(job, FakeCLI(5.0), self.out, self.root / "r.jsonl"))
        sent = json.loads((self.root / "logs" / "evolink" / "n2.input.json").read_text())
        self.assertEqual(sent["image_urls"], ["https://files.example.invalid/n1.last_frame.png"])

    def test_image_job(self):
        job = {"name": "k_s1", "prompt": "p", "images": ["a.png"], "n": 2}
        cli = FakeCLI(1.0, usd=0.06)
        self.assertTrue(evolink.run_image(job, self.root / "keys", cli))
        self.assertTrue((self.root / "keys" / "k_s1.png").exists() and (self.root / "keys" / "k_s1_2.png").exists())
        self.assertTrue(json.loads((self.root / "keys" / "k_s1.json").read_text())["ok"])
        self.assertTrue(evolink.run_image(job, self.root / "keys", FakeCLI(1.0)))  # ok already: skipped
        pp = json.loads((self.root / "logs" / "evolink" / "k_s1.quote.json").read_text())["pricing_parameters"]
        self.assertEqual((pp["image_output_tokens"], pp["image_input_tokens"]),
                         (2 * 2223, 85 + 170 * 2))   # high at 1536x864, n = 2; one 640x360 input image


def refuse(*_a, **_k):
    raise AssertionError("request tried to reach the network or run a command")


class RequestRunsNothing(unittest.TestCase):
    def test_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            png(tmp / "a.png")
            png(tmp / "b.png")
            (tmp / "v.mp4").write_bytes(b"mp4")
            sheets_ = {
                "wan.json": {"name": "w", "prompt": "p", "duration": 2, "resolution": "480P", "first_frame": "a.png"},
                "hh.json": {"name": "h", "prompt": "p [Image 1]", "duration": 3, "model": "happyhorse-1.1",
                            "reference_images": ["a.png"]},
                "sd.json": {"name": "s", "prompt": "图1", "duration": 4, "resolution": "720P", "seed": 1,
                            "model": "seedance-2.6", "reference_images": ["a.png", "b.png"]},
                "rv.json": {"name": "r", "prompt": "视频1", "duration": 5, "model": "seedance-2.5",
                            "reference_video": "v.mp4"},
                "mm.json": {"name": "m", "prompt": "p", "duration": 5, "model": "minimax-h3", "first_frame": "@w"},
                "img.json": {"name": "i", "prompt": "p", "size": "1536x864", "images": ["a.png", "b.png"]},
                "t2i.json": {"name": "t", "prompt": "p", "kind": "image"},
            }
            for f, s in sheets_.items():
                (tmp / f).write_text(json.dumps(s, ensure_ascii=False))
            before = sorted(p.name for p in tmp.rglob("*"))
            out = io.StringIO()
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                with mock.patch.object(socket.socket, "connect", refuse), \
                        mock.patch.object(socket, "create_connection", refuse), \
                        mock.patch.object(urllib.request, "urlopen", refuse), \
                        mock.patch.object(subprocess, "run", refuse), mock.patch.object(subprocess, "Popen", refuse), \
                        mock.patch.object(evolink.Client, "cli", refuse), \
                        contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                    code = filmgen.main(["request", *sheets_])
            finally:
                os.chdir(cwd)
            text = out.getvalue()
            self.assertEqual(code, 0, text)
            self.assertNotIn("problem", text)
            self.assertEqual(sorted(p.name for p in tmp.rglob("*")), before)  # nothing written
            shown = [json.loads(chunk) for chunk in text.replace("}\n{", "}\x00{").split("\x00")]
            self.assertEqual({s["backend"] for s in shown}, {"evolink"})
            self.assertEqual([s["model"] for s in shown],
                             ["wan3.0-image-to-video", "happyhorse-1.1-reference-to-video",
                              "seedance-2.6-reference-to-video", "seedance-2.5-reference-to-video",
                              "minimax-h3-max-image-to-video", "gpt-image-2.6-sunburst", "gpt-image-2.6-sunburst"])
            self.assertEqual(shown[1]["input"]["prompt"], "p character1")
            self.assertEqual(shown[2]["input"]["prompt"], "@image1")
            self.assertEqual(shown[2]["input"]["image_urls"], ["<upload: a.png>", "<upload: b.png>"])
            self.assertTrue(any("--pricing-parameters" in c for c in shown[3]["commands"]))
            self.assertTrue(shown[4]["commands"][0].startswith("ffmpeg"))            # @w: last frame of clips/w.mp4
            self.assertTrue(any(c.startswith("evolink estimate --model seedance-2.6-reference-to-video")
                                for c in shown[2]["commands"]))
            self.assertTrue(all(any("--confirm" in c for c in s["commands"]) for s in shown))
            self.assertTrue(all(s.get("input_sha256") for s in shown))


if __name__ == "__main__":
    unittest.main()
