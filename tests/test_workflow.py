"""Offline regression tests. Use python -B -m unittest discover -s tests."""
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
C = ROOT / "skills/cinematic-sound-design"
V = ROOT / "skills/video-to-skill"
for src in (V, C, ROOT):
    sys.path.insert(0, str(src / "scripts"))
import audit
import cue
import curate
import distill
import install
import measure
import run_text
import select_rules


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def cli(*args, ok=True):
    r = subprocess.run([sys.executable, "-B", *map(str, args)],
                       capture_output=True, encoding="utf-8", errors="replace",
                       env=dict(os.environ, PYTHONUTF8="1"), timeout=40)
    if (r.returncode == 0) != ok:
        raise AssertionError((r.returncode, r.stdout[-350:], r.stderr[-550:]))
    return r


class Folder(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(prefix="sound-test-")
        self.addCleanup(t.cleanup)
        self.p = Path(t.name)
        self.empty = self.p / "empty"
        self.empty.mkdir()

    def save(self, filename, data):
        path = self.p / filename
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
        return path


class Evidence(Folder):
    def prep(self, *args, **kw):
        defaults = dict(index=None, terms="", profile="general", budget=200, cap=500,
                        encoding="chars", inputs=args)
        return curate.prepare(SimpleNamespace(**{**defaults, **kw}))

    def test_timestamps(self):
        self.assertAlmostEqual(distill.seconds("01:01:10.250"), 3670.25)
        for stamp in ("1:90", "-1:02", "00:72:01.300", "4:"):
            with self.assertRaises(ValueError):
                distill.seconds(stamp)
        for content in ("00:00:02 --> 00:00:01\nx", "00:01.001 --> \nx"):
            with self.assertRaises(ValueError):
                distill.load(self.save("bad.srt", content))
        for rows in [[(1, "b"), (0, "a")], [(float("nan"), "x")], [(-.1, "x")]]:
            with self.assertRaises(ValueError):
                distill.clean(rows)

    def test_rolling_subtitles_and_empty(self):
        src = self.save("roll.vtt", "WEBVTT\n\n00:00:01.2 --> 00:00:03.3 align:start\n"
                        "<b>Follow the wind</b>\n\n00:03.300 --> 00:04.200\n"
                        "the wind stops\n\n00:04.210 --> 00:05.1\n[Music]\n")
        self.assertEqual([s for _, s in distill.clean(distill.load(src)[2])], ["Follow the wind", "stops"])
        empty = self.save("none.json", [{"start":0, "text":"[Music]"}])
        self.assertEqual(self.prep(empty)["catalog"]["none"]["status"], "no_evidence")
        self.assertEqual(self.prep(src, terms="unrelated")["catalog"]["roll"]["status"], "no_match")

    def test_json3_same_policy(self):
        a = dict(id="sound", evidence_kind="screen", duration=1, pins=[2],
                 events=[dict(tStartMs=2000, segs=[dict(utf8="Wind")])])
        with self.assertRaises(ValueError):
            self.prep(self.save("a.json3", a))
        a["duration"] = 5
        batch = self.prep(self.save("a.json3", a))
        self.assertEqual(batch["sources"]["sound"]["evidence_kind"], "screen")
        self.assertEqual(batch["sources"]["sound"]["evidence"], "2 Wind")
        a["pins"] = [3]
        with self.assertRaises(ValueError):
            self.prep(self.save("a.json3", a))

    def test_preserve_small_match(self):
        rows = [(0, "Avoid cut because the wind is too loud."), (5,"Sfx.")]
        self.assertEqual(distill.choose(rows, [], [], 9, len), "5 Sfx.")
        a = self.save("a.json", [{"start":0,"text":"subscribe for discounts"},
                                 {"start":1,"text":"use the wind"}])
        self.assertNotIn("subscribe", self.prep(a, terms="wind")["sources"]["a"]["evidence"])

    def test_duplicates_caps_review_and_dry_run(self):
        a = self.save("a.json", [{"start":0,"text":"one short selected point."}])
        b = self.save("b.json", [{"start":1,"text":"another selected point."}])
        d = self.save("dup.json", read(a))
        batch = self.prep(a, b, d, cap=38)
        self.assertEqual([x['status'] for x in batch["catalog"].values()],
                         ["selected","deferred","same_evidence"])
        f = self.save("batch.json", batch)
        run = cli(V/"scripts/run_text.py", f, "--workdir", self.empty, "--out", self.p/"none.json",
                  "--format", "grouped")
        obj = json.loads(run.stdout)
        self.assertEqual((obj["sources"], obj["total_sources"], obj["skipped"]), (1,3,2))
        self.assertFalse((self.p/"none.json").exists())
        with self.assertRaises(ValueError):
            curate.accept(SimpleNamespace(batch=f, accept=["b"], index=None))
        index = self.save("reviewed.json", curate.accept(SimpleNamespace(batch=f, accept=["a"], index=None)))
        after = self.prep(a,b,d,index=index,cap=39)
        self.assertEqual([v["status"] for v in after["catalog"].values()],
                         ["already_reviewed","selected","same_evidence"])
        self.assertEqual(self.prep(a,index=index)["block_units"],0)
        self.assertIn("a", self.prep(a,index=index, budget=300)["sources"])
        self.save("a.json", [{"start":0,"text":"changed evidence."}])
        self.assertIn("a", self.prep(a,index=index)["sources"])

    def test_bad_batch(self):
        item = self.save("demo.json", dict(rows=[dict(start=1,text="long line")],pins=[1]))
        self.assertEqual(self.prep(item,budget=3)["catalog"]["demo"]["status"], "pins_over_budget")
        batch = self.prep(item)
        for edit in ("digest","cap","size","source","source_digest"):
            clone=copy.deepcopy(batch)
            if edit=="digest":
                del clone["manifest_sha256"]
            else:
                if edit=="cap":
                    clone["cap"]=1
                if edit=="size":
                    clone["block_units"]=1
                if edit=="source":
                    clone["policy"][2]=1
                if edit=="source_digest":
                    clone["selection_sha256"]="0"*64
                clone["manifest_sha256"]=audit.manifest_digest(clone)
            with self.assertRaises(ValueError):
                audit.validate_batch(clone)
        with self.assertRaises(ValueError):
            self.prep(item,item)

    def test_sample_and_local_gaps(self):
        src=ROOT/"examples/lessons"
        batch=self.prep(src/"voice.srt",src/"window.json")
        answer=read(src/"handmade.json")
        summary=audit.audit(batch,answer)
        self.assertEqual((summary["items"],summary["missing"]),(3,[]))
        self.assertNotIn("model",summary)
        cards=json.loads(answer["messages"][0])
        answer["messages"]=[json.dumps(cards[:1])]
        self.assertEqual(audit.audit(batch,answer)["missing"],["voice"])
        for bad in ({"voice":[5]}, {"voice":[True]}, {"voice":[]},{"z":[2]}, {"window":[2,2]}):
            candidate=dict(cards[0],refs=bad)
            with self.assertRaises(ValueError):
                audit.audit(batch,dict(answer,messages=[json.dumps([candidate])]))

    def test_card_evidence_and_usage(self):
        batch=self.prep(self.save("t.json", [dict(start=10,text="test")]))
        entry={k:k for k in audit.FIELDS+audit.EXTRA}
        entry.update(id="t",at=[10])
        run={"schema_version":2,"messages":[json.dumps([entry])],
             "usage":[dict(input_tokens=12,output_tokens=8,cached_input_tokens=7,reasoning_output_tokens=1)]}
        m=audit.audit(batch,run)["model"]
        self.assertEqual((m["total"],m["uncached_input"]),(20,5))
        run["usage"][0]["cached_input_tokens"]=13
        with self.assertRaises(ValueError):
            audit.audit(batch,run)
        run.pop("usage")
        for bad in (dict(entry,at=[1]),dict(entry,check=" "),dict(entry,extra="x")):
            with self.assertRaises(ValueError):
                audit.audit(batch,dict(run,messages=[json.dumps([bad])]))

    def test_no_call_for_empty_or_dirty(self):
        empty=self.prep(self.save("e.json",[]))
        f=self.save("batch.json",empty)
        with patch.object(run_text, "invoke", side_effect=AssertionError("must not launch")):
            for dirty in (False, True):
                if dirty:
                    self.save("empty/data.txt","do not send")
                with patch.object(sys, "argv",["run_text",str(f),"--workdir",str(self.empty),
                                             "--out",str(self.p/"no.json"),"--execute"]):
                    with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                        run_text.main()

    def test_execution_guards(self):
        auth=SimpleNamespace(returncode=0,stdout=b"Logged in using ChatGPT",stderr=b"")
        for unexpected in ({"type":"item.completed","item":{"type":"command_execution"}},
                           {"type":"turn.failed"}):
            reply=SimpleNamespace(returncode=0,stdout=json.dumps(unexpected).encode())
            with patch.object(shutil,"which",return_value="mock"), patch.object(subprocess,"run",side_effect=[auth,reply]):
                with self.assertRaises(ValueError):
                    run_text.invoke("untrusted",self.empty)



    def test_local_char_counts_and_actual_receipt(self):
        batch=self.prep(self.save("chars.json",[dict(start=0,text="Air.")]))
        reply={"schema_version":3,"messages":["[]"],"usage":[dict(input_tokens=7,output_tokens=2)]}
        summary=audit.audit(batch,reply)
        self.assertEqual(summary["model"]["total"],9)
        self.assertNotIn("prompt_local", summary)
        self.assertNotIn("input_minus_prompt",summary)
        self.assertEqual(summary["missing"],["chars"])

    def test_windows_native_cli_fallback(self):
        auth=SimpleNamespace(returncode=0,stdout=b"Logged in using ChatGPT",stderr=b"")
        events=[{"type":"item.completed","item":{"type":"agent_message","text":"[]"}},
                {"type":"turn.completed","usage":{"input_tokens":2,"output_tokens":1}}]
        result=SimpleNamespace(returncode=0,stdout="\n".join(json.dumps(e) for e in events).encode())
        def locate(name):
            return "native-cli" if name=="codex.exe" else None
        with patch.object(run_text.os,"name","nt"), patch.object(shutil,"which",side_effect=locate), \
                patch.object(subprocess,"run",side_effect=[auth,result]) as launch:
            out=run_text.invoke("mock",str(self.empty))
            self.assertEqual(launch.call_args_list[0][0][0][0],"native-cli")
            self.assertEqual(out["messages"],["[]"])


class Catalog(unittest.TestCase):
    def test_integrity(self):
        rules, theory, scenes, prefs, source=select_rules.catalog()
        self.assertEqual((len(rules),len(theory),len(scenes),len(source['sources'])),(74,8,37,86))
        self.assertEqual(prefs,[])
        for row in [*rules.values(),*source['corroboration']]:
            for v in row["anchors"]:
                self.assertIn(source["sources"][v]["url"], (C/"references/sources.md").read_text(encoding="utf-8"))
        self.assertIn("R13", scenes["实景转场"])
        self.assertNotIn("R13",select_rules.select(rules,scenes,None,"实景转场",None,surprise=True))
        with self.assertRaises(ValueError):
            select_rules.select(rules,scenes,["R13"],None,None,surprise=True)
        for k in scenes:
            self.assertTrue(select_rules.select(rules,scenes,None,k,None))
        self.assertEqual(select_rules.select(rules,scenes,None,"文字动效",None,voice=True)[0],"R24")
        self.assertEqual(select_rules.select(rules,scenes,None,"配音对齐",None,voice=True)[0],"R52")
        self.assertNotIn("R58",select_rules.select(rules,scenes,None,"倒计时",None,no_tonal=True))
        self.assertIn("R2",select_rules.select(rules,scenes,None,None,"屏息"))

    def test_output_and_scope(self):
        f=C/"scripts/select_rules.py"
        brief=json.loads(cli(f,"--scene","地产片头","--brief","--json").stdout)
        self.assertEqual(len(brief["cards"]),3)
        self.assertNotIn("sources",brief["cards"][0])
        self.assertTrue(all(r["when"] and r["check"] and r["avoid"] for r in brief["cards"]))
        full=json.loads(cli(f,"--ids","R13","R24","--sources","--json").stdout)
        self.assertEqual([v["sources"][0]["kind"] for v in full["cards"]],["screen","transcript"])
        cli(f,"--ids","BAD",ok=False)
        cli(f,"--scene","不存在",ok=False)
        cli(f,"--scene","片头揭示","--limit","0",ok=False)


    def test_effects_and_soundscapes(self):
        rules, _, scenes, _, data = select_rules.catalog()
        self.assertEqual(select_rules.select(rules, scenes, None, "图卡压字", None, voice=True)[0], "R60")
        self.assertEqual(scenes["拍间衔接"][:2], ["R61", "R62"])
        for scene, first in (("主观沉浸", "R63"), ("空间穿越", "R65"), ("物理形变", "R66")):
            self.assertEqual(scenes[scene][0], first)
        for i in range(59, 71):
            k = f"R{i}"
            refs = select_rules.citations(k, rules[k], data)
            self.assertTrue(refs)
            for ref in refs:
                if i < 63:
                    self.assertEqual(ref["alias"], "F1")
                    self.assertIn(f"&t={ref['seconds'][0]}s", ref["link"])
                else:
                    self.assertEqual(ref["kind"], "article")
                    self.assertNotIn("seconds", ref)
                    self.assertTrue(ref["section"])
                    self.assertIn(ref["link"], (C/"references/sources.md").read_text(encoding="utf8"))

    def test_article_anchors(self):
        rows = read(C/"techniques/rules.json")
        original = select_rules.read
        for bad in ([], [30], ["unknown"], ["weightless", "weightless"]):
            next(r for r in rows if r["key"] == "R65")["anchors"] = {"openai-3d-audio": bad}
            with patch.object(select_rules, "read", lambda name: rows if name == "techniques/rules.json" else original(name)):
                with self.assertRaisesRegex(ValueError, "Bad evidence for R65"):
                    select_rules.catalog()

    def test_locked_interview(self):
        tool = C / "scripts/select_rules.py"
        args = ["--scene", "口播访谈", "--voice", "--no-tonal", "--json"]
        regular = json.loads(cli(tool, *args).stdout)
        self.assertIn("R25", [r["key"] for r in regular["cards"]])
        self.assertNotIn("现有配乐不动", "".join(regular["constraints"]))
        for mode in ([], ["--brief"]):
            locked = json.loads(cli(tool, *args, "--lock-music", *mode).stdout)
            self.assertEqual([r["key"] for r in locked["cards"]], ["R24", "R26"])
            self.assertIn("配乐锁定", "".join(locked["constraints"]))
            self.assertIn("没有独立层", locked["cards"][0]["do"])
            self.assertNotIn("撤掉音乐", str(locked["cards"]))
        self.assertIn("原话", cli(tool, "--ids", "R12", "--voice", "--brief").stdout)
        self.assertNotIn("拉开人声", cli(tool, "--ids", "R12", "--voice", "--brief").stdout)

    def test_constraints_on_explicit_ids(self):
        tool = C / "scripts/select_rules.py"
        for code, flag in (("R10","--surprise"), ("R58","--surprise"),
                           ("R12","--no-tonal"), ("R37","--lock-music"),
                           ("R62","--surprise"), ("R62","--no-tonal"),
                           ("R68","--lock-music"), ("R68","--no-tonal"), ("R68","--surprise")):
            result = cli(tool, "--ids", "R14", code, flag, ok=False)
            self.assertIn(code, result.stderr)
            self.assertEqual(result.stdout, "")
        result = cli(tool, "--scene", "音乐收尾", "--lock-music", ok=False)
        self.assertIn("--lock-music", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_bridge_honors_score_and_pitch(self):
        tool = C / "scripts/select_rules.py"
        for flags in (["--no-tonal"], ["--lock-music"],
                      ["--voice", "--no-tonal", "--lock-music", "--surprise"]):
            out = cli(tool, "--scene", "音乐换段", "--brief", "--json", *flags)
            row = next(c for c in json.loads(out.stdout)["cards"] if c["key"] == "R35")
            self.assertIn("起止不动", row["do"])
            self.assertIn("无明确音高", row["do"])
            self.assertIn("没有空档", row["avoid"])
            self.assertNotIn("再引下一段", row["do"])
        self.assertIn("再引下一段", cli(tool, "--ids", "R35", "--brief").stdout)

    def test_scene_constraint_matrix(self):
        from itertools import product
        rules, _, scenes, _, _ = select_rules.catalog()
        edits = set("P1 R4 R6 R9 R10 R12 R23 R25 R27 R31 R32 R33 R34 R36 R37 R40 R47 R55".split())
        for scene, flags in product(scenes, product((False, True), repeat=4)):
            voice, surprise, tonal, locked = flags
            ids = select_rules.select(rules, scenes, None, scene, None, *flags)
            self.assertEqual(len(ids), len(set(ids)))
            if not locked:
                self.assertTrue(ids, (scene, flags))
            if locked:
                self.assertFalse(edits.intersection(ids), (scene, flags))
                self.assertNotIn("R68", ids)
            if surprise or tonal:
                self.assertFalse({"R62", "R68"}.intersection(ids))
            if surprise:
                self.assertFalse(select_rules.ANTICIPATION.intersection(ids))
            if tonal:
                self.assertFalse(select_rules.TONAL.intersection(ids))
            if not any(flags):
                self.assertEqual(ids, scenes[scene])


class Timing(Folder):
    def test_source_focus(self):
        doc=read(ROOT/"examples/voice/plan.json")
        n,rows=cue.sheet(doc)
        frame_samples=lambda f: round(f*48000*1001/30000)
        self.assertEqual(n,frame_samples(250))
        click=next(r for r in rows if r["track"]=="foley")
        self.assertLessEqual(abs(click["a"]-frame_samples(114)),1)
        self.assertEqual(click["focus_at"],frame_samples(120))
        for update in (dict(start=1),dict(focus_frame=-1),dict(offset_frame=10),dict(source_focus_frame=126)):
            bad=copy.deepcopy(doc)
            bad["events"][2].update(update)
            with self.assertRaises(ValueError):
                cue.sheet(bad)

    def test_constraints(self):
        x=dict(track="vo",label="One",start=0,end=2)
        for change in (dict(start_frame=0),dict(end=2.1),dict(gain_db=float("inf")),dict(gain_db=True),
                       dict(fade_in=1,fade_out=2),dict(focus=2),dict(balance=1.01),dict(label=" "),
                       dict(track="xyz"),dict(end=0),dict(focus_at=123)):
            with self.assertRaises(ValueError):
                cue.sheet(dict(fps=25,duration=2,events=[dict(x,**change)]))
        for path in ("https://example.org/a.wav","//server/asset",r"\\server\asset"):
            with self.assertRaises(ValueError):
                cue.local(path,self.p)
        doc=dict(duration=2,events=[x,dict(x,track="silence",start=1)])
        plan=self.save("bad.json",doc)
        self.assertIn("silence conflict",cli(C/"scripts/cue.py",plan,"--strict-silence",ok=False).stderr)
        self.assertIn("silence conflict",cli(C/"scripts/cue.py",plan,"--mix",self.p/"never.wav",ok=False).stderr)

    def test_one_sample(self):
        a=dict(duration=1.0,sample_rate=48000,channels=2,lufs_i=-21)
        c=measure.compare(a,dict(a,duration=1.000021,lufs_i=-21.5))
        self.assertTrue(c["duration_within_one_sample"] and c["level_within_tolerance"])
        self.assertFalse(measure.compare(a,dict(a,duration=1.000042))["duration_within_one_sample"])
        self.assertIsNone(measure.compare(a,dict(a,lufs_i=None))["level_within_tolerance"])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg not installed")
    def test_render_meter_silence_and_placement(self):
        src=self.p/"sample.wav"
        with wave.open(str(src),'wb')as stream:
            stream.setparams((2,2,48000,0,"NONE","not compressed"))
            stream.writeframes(struct.pack('<hh',3500,-3000)*48000)
        base=dict(label="Layer",file="sample.wav",track="foley",start=.5,end=1,balance=-1,fade_in=.025,fade_out=.025)
        plan=dict(duration=2,events=[base,dict(base,start=1.4,end=1.8,balance=1,track="sfx")])
        out=self.p/"mix.wav"
        f=self.save("test.json",plan)
        cli(C/"scripts/cue.py",f,"--mix",out)
        pcm=subprocess.check_output(["ffmpeg","-v","error","-i",str(out),"-f","s16le","pipe:1"])
        self.assertEqual(len(pcm),48000*2*4)
        self.assertEqual(pcm[:24000*4],bytes(24000*4))
        self.assertEqual(pcm[48000*4:67200*4],bytes(19200*4))
        self.assertEqual(struct.unpack_from("<hh",pcm,30000*4),(3500,0))
        self.assertEqual(struct.unpack_from("<hh",pcm,75000*4),(0,-3000))
        self.assertLess(abs(struct.unpack_from("<h",pcm,24010*4)[0]),100)
        self.assertIsNone(measure.analyze(out,0,.49)["lufs_i"])
        self.assertIsNotNone(measure.analyze(out)["dbtp"])
        cli(C/"scripts/cue.py",f,"--mix",out,ok=False)
        first=self.p/"foley.wav"
        cli(C/"scripts/cue.py",f,"--mix",first,"--only","foley")
        self.assertIsNone(measure.analyze(first,1.1,1.95)["dbtp"])
        plan["events"][0]["offset"]=.8
        cli(C/"scripts/cue.py",self.save("truncated.json",plan),"--mix",self.p/"short.wav",ok=False)


class Installer(Folder):
    def test_plan_install_verify_and_keep(self):
        target=self.p/"skills"
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(install.run(target,install.NAMES),0)
            self.assertFalse(target.exists())
            self.assertEqual(install.run(target,install.NAMES,"verify"),1)
            self.assertEqual(install.run(target,install.NAMES,"install"),0)
            taste=target/install.PERSONAL
            taste.write_text('[{"status":"revoked"}]',encoding="utf8")
            self.assertEqual(install.run(target,install.NAMES,"install"),0)
            self.assertEqual(read(taste),[{"status":"revoked"}])
            self.assertEqual(install.run(target,install.NAMES,"verify"),0)

    def test_detect_conflict_before_other_skill(self):
        target=self.p/"skills"
        item=target/"cinematic-sound-design/SKILL.md"
        item.parent.mkdir(parents=True)
        item.write_bytes(b"custom")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(install.run(target,install.NAMES,"install"),2)
        self.assertEqual(item.read_bytes(),b"custom")
        self.assertFalse((target/"video-to-skill").exists())

    def test_reject_bad_package_and_unsafe_dest(self):
        p=self.p/"fake"
        p.mkdir()
        (p/"manifest.json").write_text(json.dumps({"version": install.VERSION, "files": {}}), encoding="utf8")
        with self.assertRaises(ValueError):
            install.package(p)
        for dest in (ROOT, ROOT/"skills", Path("relative")):
            with self.assertRaises(ValueError):
                install.inspect(ROOT,dest,install.NAMES)

    def test_link_guard_if_supported(self):
        link=self.p/"linked"
        try:
            link.symlink_to(self.empty, target_is_directory=True)
        except OSError:
            self.skipTest("Symlinks unavailable")
        with self.assertRaises(ValueError):
            install.inspect(ROOT,link/"skills",install.NAMES)


if __name__=="__main__":
    unittest.main()
