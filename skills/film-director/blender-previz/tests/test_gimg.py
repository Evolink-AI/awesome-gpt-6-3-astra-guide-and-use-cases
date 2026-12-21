"""gimg.py pieces that need no network and no money: the EvoLink CLI is faked, nothing is sent."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import gimg


class FakeCLI(gimg.evolink.Client):
    def __init__(self, budget=1.0, status="completed"):
        super().__init__(budget, binary="evolink-fake")
        self.calls, self.status = [], status

    def cli(self, args, timeout=600):
        self.calls.append(args)
        if args[0] == "upload":
            return {"ok": True, "file_url": "https://files.example.invalid/wm.png", "expires_at": "2099-01-01T00:00:00Z"}
        if args[0] == "estimate":
            return {"ok": True, "quote_id": "q1", "amounts": {"usd": "0.076", "credits": "5.17"},
                    "expires_at": "2099-01-01T00:00:00Z"}
        if args[0] == "generate":
            return {"ok": True, "task_id": "t1"}
        if args[0] == "tasks":
            return {"task": {"id": "t1", "status": self.status, "error": "refused" if self.status == "failed" else None}}
        if args[0] == "download":
            Path(args[args.index("--output") + 1]).write_bytes(b"\x89PNG")
            return {"ok": True}
        raise AssertionError(args)


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(gimg, "OUT", tmp_path / "keys")
    monkeypatch.setattr(gimg.evolink, "probe", lambda _p: {"streams": [{"width": 1280, "height": 720}]})
    (tmp_path / "wm.png").write_bytes(b"png")
    return tmp_path


def write(tmp, job):
    p = tmp / f"{job['name']}.json"
    p.write_text(json.dumps(job))
    return str(p)


def test_default_model_and_quality(project):
    payload = gimg.evolink.build_payload(gimg.image_job({"name": "x", "prompt": "p"}))
    assert payload["model"] == "gpt-image-2.6-sunburst" and payload["input"]["quality"] == "high"
    assert payload["input"]["size"] == "1536x864" and "image_urls" not in payload["input"]


def test_edit_uploads_estimates_then_generates_inside_the_budget(project):
    cli = FakeCLI()
    path = write(project, {"name": "k1", "prompt": "Image 1 as a film still", "images": ["wm.png"],
                           "model": "gpt-image-2.6-flare"})
    assert gimg.one(path, cli)
    assert [c[0] for c in cli.calls] == ["upload", "estimate", "generate", "tasks", "download"]
    assert cli.calls[1][2] == "gpt-image-2.6-flare"                     # the job's own model wins
    sent = json.loads((project / "logs" / "evolink" / "k1.input.json").read_text())
    assert sent["image_urls"] == ["https://files.example.invalid/wm.png"]
    state = json.loads((project / "keys" / "k1.json").read_text())
    assert state["ok"] and state["images"] == 1 and (project / "keys" / "k1.png").exists()
    again = FakeCLI()
    assert gimg.one(path, again) and again.calls == []                  # ok already: skipped


def test_no_budget_or_over_budget_generates_nothing(project):
    path = write(project, {"name": "k2", "prompt": "p"})
    with pytest.raises(SystemExit):
        gimg.main([path])
    poor = FakeCLI(budget=0.01)
    assert not gimg.one(path, poor)
    assert all(c[0] != "generate" for c in poor.calls)
    assert "over the approved" in json.loads((project / "keys" / "k2.json").read_text())["error"]


def test_a_failed_task_is_recorded_and_drawn_again_next_time(project):
    path = write(project, {"name": "k3", "prompt": "p"})
    assert not gimg.one(path, FakeCLI(status="failed"))
    assert json.loads((project / "keys" / "k3.json").read_text())["ok"] is False
    assert gimg.one(path, FakeCLI())                                    # failed tasks are not charged: run it again
