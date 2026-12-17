"""Fast unit tests (no audio, no models, no network). Run: python3 -m unittest discover tests"""
import importlib.machinery, importlib.util, json, os, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "packages", "listen-voice"), os.path.join(ROOT, "packages", "kokoro-voice"),
                os.path.join(ROOT, "claude"), os.path.join(ROOT, "claude", "hooks")]
os.environ["VOICEKIT_STATE_DIR"] = tempfile.mkdtemp()
os.environ["VOICEKIT_CONFIG_DIR"] = tempfile.mkdtemp()


def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, os.path.join(ROOT, path))
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


class Polish(unittest.TestCase):
    def test_punctuation_and_case(self):
        from polish import polish
        self.assertEqual(polish("do everything plan for all "), "Do everything plan for all.")
        self.assertEqual(polish("  is it done"), "Is it done?")
        self.assertEqual(polish("what's happening"), "What's happening?")
        self.assertEqual(polish("do you know"), "Do you know?")
        self.assertEqual(polish("i think it works , right"), "I think it works, right?")

    def test_vocabulary(self):
        from polish import polish
        self.assertEqual(polish("tell harder to run the tests", ["herdr"], {"harder": "herdr"}),
                         "Tell herdr to run the tests.")


class MarkdownToSpeech(unittest.TestCase):
    def test_blocks(self):
        voiced = load("voiced", "packages/kokoro-voice/voiced.py")
        md = "## Plan\n- step **one**\n```\ncode\n```\n| Key | Does |\n|---|---|\n| ⌃⌥F | full read |\nSee /opt/project/src/a/file.md"
        blocks = voiced.to_blocks(md)
        texts = [t for t, _ in blocks]
        self.assertEqual(blocks[0], ("Plan.", True))
        self.assertIn("step one", texts)
        self.assertIn("Code block skipped.", texts)
        self.assertIn("Key: Control Option F, Does: full read.", texts)
        self.assertIn("See file.md", texts)


try:
    import numpy  # noqa: F401
    HAVE_NUMPY = True
except ImportError:
    HAVE_NUMPY = False


@unittest.skipUnless(HAVE_NUMPY, "numpy not installed (run with packages/listen-voice/.venv/bin/python)")
class WakePhrase(unittest.TestCase):
    def test_handle_phrase(self):
        listend = load("listend", "packages/listen-voice/listend.py")
        base = listend.config
        listend.config = lambda: {**base(), "wake": {**base()["wake"], "command": [], "barge_in_command": [],
                                                     "chime": ""}}
        self.assertEqual(listend.handle_phrase("Hey Claude, what's happening?"), ("command", "What's happening?"))
        self.assertEqual(listend.handle_phrase("Stop."), ("barge_in", "stop"))
        self.assertEqual(listend.handle_phrase("The build finished and Claude needs you.")[0], "ignored")
        self.assertEqual(listend.handle_phrase("Hey Claude."), ("wake", ""))
        self.assertEqual(listend.handle_phrase("Tell api to run the tests.")[0], "command")


class Approval(unittest.TestCase):
    def test_describe_and_risk(self):
        va = load("voice_approval", "claude/hooks/voice_approval.py")
        self.assertEqual(va.short_paths(va.describe("Bash", {"command": "rm /a/b/c/x.txt"})), "run rm x.txt")
        self.assertEqual(va.describe("ExitPlanMode", {"plan": "x"}), "approve the plan")
        pats = json.loads(json.dumps(load("vkc", "claude/voicekit_common.py").DEFAULTS["control"]["risky_patterns"]))
        self.assertTrue(va.is_risky("git push --force", pats))
        self.assertFalse(va.is_risky("npm test", pats))


class Router(unittest.TestCase):
    def test_resolve_names(self):
        vc = load("voicectl", "claude/voicectl")
        sess = [{"session_id": "s1", "name": "api", "state": "idle", "updated": 1},
                {"session_id": "s2", "name": "docs", "state": "waiting", "updated": 2},
                {"session_id": "s3", "name": "api 2", "state": "idle", "updated": 3}]
        self.assertEqual(vc.resolve("docs", sess)["session_id"], "s2")
        self.assertEqual(vc.resolve("s3", sess)["session_id"], "s3")          # exact id (notification buttons)
        self.assertEqual(vc.resolve("agent 2", sess)["session_id"], "s2")
        self.assertIsNone(vc.resolve("nonexistent thing", sess))


class ReviewFixes(unittest.TestCase):
    """Regressions for the code review: approvals must never reach the wrong or an expired request."""

    def setUp(self):
        self.vc = load("voicectl", "claude/voicectl")
        self.vk = load("vkc2", "claude/voicekit_common.py")
        os.makedirs(self.vk.PENDING_DIR, exist_ok=True)

    def _pending(self, rid, age=0, risky=False):
        p = {"id": rid, "session_id": "s1", "name": "api", "desc": "run rm x", "risky": risky,
             "created": __import__("time").time() - age}
        p["expires"] = p["created"] + 20
        with open(os.path.join(self.vk.PENDING_DIR, rid + ".json"), "w") as f:
            json.dump(p, f)

    def test_button_answers_only_its_own_live_request(self):
        vc = self.vc
        self._pending("live-1")
        with self.assertRaises(vc.Reply) as r:
            vc.answer_request("live-1", "deny")
        self.assertEqual(r.exception.text, "Denied.")
        self.assertTrue(os.path.exists(os.path.join(self.vk.PENDING_DIR, "live-1.decision")))
        with self.assertRaises(vc.Reply) as r:
            vc.answer_request("gone-2", "allow")
        self.assertFalse(r.exception.ok)                      # unknown request: nothing is approved

    def test_expired_requests_are_ignored_and_removed(self):
        self._pending("old-3", age=120)
        self.assertNotIn("old-3", [p["id"] for p in self.vc.pending_approvals()])
        self.assertFalse(os.path.exists(os.path.join(self.vk.PENDING_DIR, "old-3.json")))

    def test_bare_always_does_not_skip_the_risky_check(self):
        vc = self.vc
        self._pending("risky-4", risky=True)
        with self.assertRaises(vc.Reply) as r:
            vc.do_approve("always", None, [], said_yes=False)
        self.assertIn("risky", r.exception.text)
        os.remove(os.path.join(self.vk.PENDING_DIR, "risky-4.json"))

    def test_listen_only_keeps_the_microphone_off(self):
        vc, vk = self.vc, self.vk
        vk.set_handsfree(True)
        vk.set_listen_only(True)
        try:
            self.assertFalse(vk.handsfree())                  # turning it on switches hands-free off
            self.assertFalse(vc.vk.handsfree())               # ...and the approval hook sees that too
            with self.assertRaises(vc.Reply) as r:
                vc.set_handsfree(True)                        # hands-free can't come back on
            self.assertFalse(r.exception.ok)
            self.assertFalse(vk.handsfree())
        finally:
            vk.set_listen_only(False)
        self.assertFalse(vk.listen_only())

    def test_window_route_needs_a_verified_tab(self):
        ad = load("adapters2", "claude/adapters.py")
        self.assertFalse(ad.front_tab_is({"terminal": {"app_bundle": "com.mitchellh.ghostty", "tty": "/dev/ttys001"}}))
        self.assertFalse(ad.front_tab_is({"terminal": {"app_bundle": "com.apple.Terminal"}}))   # no tty known


@unittest.skipUnless(HAVE_NUMPY, "numpy not installed")
class EchoGuard(unittest.TestCase):
    def test_own_speech_is_ignored_but_stop_still_works(self):
        listend = load("listend2", "packages/listen-voice/listend.py")
        base = listend.config
        listend.config = lambda: {**base(), "wake": {**base()["wake"], "command": [], "barge_in_command": [],
                                                     "chime": "", "busy_command": ["true"]}}   # "speakers busy"
        self.assertEqual(listend.handle_phrase("Hey Claude, approve.")[0], "ignored")
        self.assertEqual(listend.handle_phrase("Stop.")[0], "barge_in")


class Shortcuts(unittest.TestCase):
    def setUp(self):
        import shortcuts, voicekit_common as vk
        self.sc, self.vk = shortcuts, vk
        if os.path.exists(vk.CONFIG_FILE):
            os.remove(vk.CONFIG_FILE)

    def test_parse_spellings(self):
        n = self.sc.normalize
        self.assertEqual(n("Control+Option+v"), "ctrl+alt+V")
        self.assertEqual(n("⌃⌥space"), "ctrl+alt+space")
        self.assertEqual(n("cmd+shift+f1"), "shift+cmd+F1")
        self.assertEqual(n("F5"), "F5")
        self.assertEqual(self.sc.pretty("ctrl+alt+V"), "⌃⌥V")

    def test_rejects_unsafe_or_unknown(self):
        for bad in ("v", "shift+a", "ctrl+alt+foo", "ctrl+alt", ""):
            with self.assertRaises(self.sc.ShortcutError, msg=bad):
                self.sc.normalize(bad)
        with self.assertRaises(self.sc.ShortcutError):
            self.sc.check_change("read_full", "cmd+Q")                 # macOS / app shortcut
        with self.assertRaises(self.sc.ShortcutError):
            self.sc.check_change("read_full", "ctrl+alt+V")            # already "voice on/off"

    def test_save_off_and_reset(self):
        self.sc.save("read_full", "ctrl+alt+L")
        self.sc.save("read_selection", None)
        eff = self.sc.effective()
        self.assertEqual(eff["read_full"], "ctrl+alt+L")
        self.assertIsNone(eff["read_selection"])
        self.assertEqual(eff["replay"], "ctrl+alt+R")
        self.sc.reset("read_full")
        self.assertEqual(self.sc.effective()["read_full"], "ctrl+alt+F")
        self.sc.reset()
        self.assertEqual(self.sc.effective(), {a: self.sc.normalize(d) for a, d in self.sc.DEFAULTS.items()})

    def test_invalid_config_falls_back_to_default(self):
        self.assertEqual(self.sc.effective({"shortcuts": {"stop": "nonsense"}})["stop"], "ctrl+alt+S")

    def test_save_keeps_other_settings(self):
        self.vk.save_config({"alerts": {"idle": True}})
        self.sc.save("stop", "ctrl+alt+X")
        with open(self.vk.CONFIG_FILE) as f:
            cfg = json.load(f)
        self.assertEqual(cfg["alerts"], {"idle": True})
        self.assertEqual(cfg["shortcuts"], {"stop": "ctrl+alt+X"})


class Installer(unittest.TestCase):
    """Regression: hooks from a copy in another folder must be recognised, replaced and removed, and a
    missing hook script must never block Claude Code (exit code 2 = block)."""

    def setUp(self):
        self.vk = load("voicekit_bin", "bin/voicekit")

    def test_recognises_hooks_in_any_folder(self):
        vk = self.vk
        self.assertTrue(vk.is_ours(vk.hook_cmd("/any/folder/name/claude/hooks/session_event.py")))
        self.assertTrue(vk.is_ours('python3 "/tmp/fresh/claude/hooks/speak_alert.py"'))      # older format
        self.assertFalse(vk.is_ours("node /opt/other-tool/hooks/claude-hook.js"))
        self.assertFalse(vk.is_ours("sh ~/.other/agent-hooks/claude-hook.sh"))

    def test_hook_never_blocks(self):
        import subprocess
        cmd = self.vk.hook_cmd("/no/such/folder/claude/hooks/session_event.py")
        self.assertEqual(subprocess.run(["sh", "-c", cmd], capture_output=True).returncode, 0)

    def test_detects_missing_scripts(self):
        vk = self.vk
        d = {"hooks": {"Stop": [{"hooks": [{"command": vk.hook_cmd("/no/such/x/claude/hooks/speak_summary.py")},
                                            {"command": "echo ok"}]}]}}
        self.assertEqual(len(vk.missing_hook_scripts(d)), 1)

    def test_strip_replaces_only_ours(self):
        vk = self.vk
        d = {"hooks": {"Stop": [{"matcher": "", "hooks": [{"command": vk.hook_cmd("/a/claude/hooks/speak_summary.py")}]},
                                {"matcher": "", "hooks": [{"command": "node other.js"}]}]}}
        out = vk.strip_our_hooks(d)
        self.assertEqual([h["command"] for e in out["hooks"]["Stop"] for h in e["hooks"]], ["node other.js"])


class VolumeCheck(unittest.TestCase):
    """An app with a silent audio channel open (e.g. a Discord tab in Safari) must not hold messages."""
    def run_check(self, procs, levels, audible_db=-50):
        import audio_activity as aa
        saved = aa.processes, aa._command, aa._ancestors, aa.output_level
        aa.processes = lambda: procs
        aa._command = lambda pid: f"/Applications/App{pid}.app/Contents/MacOS/App{pid}"
        aa._ancestors = lambda pid: {pid}
        aa.output_level = lambda pids, ms=250: levels.get(tuple(pids))
        try:
            report = {}
            names = [p["name"] for p in aa.other_audio_active(audible_db=audible_db, report=report)]
            return names, [p["name"] for p in report.get("silent", [])]
        finally:
            aa.processes, aa._command, aa._ancestors, aa.output_level = saved

    def test_silent_output_is_ignored(self):
        self.assertEqual(self.run_check([{"pid": 1, "output": True, "input": False}], {(1,): -120.0}),
                         ([], ["App1"]))

    def test_loud_output_counts(self):
        self.assertEqual(self.run_check([{"pid": 1, "output": True, "input": False}], {(1,): -6.0}), (["App1"], []))

    def test_names_the_loud_app_when_several_are_open(self):
        procs = [{"pid": 1, "output": True, "input": False}, {"pid": 2, "output": True, "input": False}]
        self.assertEqual(self.run_check(procs, {(1, 2): -6.0, (1,): -120.0, (2,): -6.0}), (["App2"], ["App1"]))

    def test_microphone_always_counts(self):
        self.assertEqual(self.run_check([{"pid": 1, "output": False, "input": True}], {}), (["App1"], []))

    def test_unmeasurable_counts_as_playing(self):
        self.assertEqual(self.run_check([{"pid": 1, "output": True, "input": False}], {}), (["App1"], []))

    def test_check_off_keeps_old_behaviour(self):
        self.assertEqual(self.run_check([{"pid": 1, "output": True, "input": False}], {(1,): -120.0}, None),
                         (["App1"], []))


if __name__ == "__main__":
    unittest.main()


class RexTabNames(unittest.TestCase):
    """Rex: a renamed tab's name wins; otherwise the conversation title Claude Code set, never a shell's title."""

    def setUp(self):
        self.ad = load("adapters_rex", "claude/adapters.py")

    def fake(self, window_label, title, owner):
        replies = {"block": {"session_id": "session:s", "block": {"window_id": "window:w"}},
                   "window": {"label": window_label}, "api": {"title": title, "owner": {"pid": owner}}}
        self.ad.rex = lambda *a, **k: (True, replies[a[0]])

    def test_renamed_tab_wins(self):
        self.fake("docs", "Some conversation", 10)
        self.assertEqual(self.ad.rex_tab_label("block:b", 10), "docs")

    def test_default_tab_uses_claude_title(self):
        self.fake("Window 0a1b2c3d", "\u2733 Fix the tests", 10)
        self.assertEqual(self.ad.rex_tab_label("block:b", 10), "Fix the tests")

    def test_title_from_another_process_is_ignored(self):
        self.fake("Window 0a1b2c3d", "Some conversation", 99)
        self.assertEqual(self.ad.rex_tab_label("block:b", 10), "")

    def test_shell_titles_are_not_names(self):
        for t in ("~/files/x", "/usr/bin", "me@mac: ~/x", "zsh", "Claude Code", "42"):
            self.assertEqual(self.ad.clean_title(t), "", t)

    def test_unreachable_rex_keeps_previous_name(self):
        self.ad.rex = lambda *a, **k: (False, "rex not found")
        self.assertIsNone(self.ad.rex_tab_label("block:b", 10))


class StartStop(unittest.TestCase):
    """`voicekit stop` (and the menu's Quit) must leave nothing that can talk: voice muted, the voice service
    unloaded AND disabled (Claude Code's hooks start it on demand otherwise). `voicekit start` undoes both."""

    def setUp(self):
        from unittest import mock
        self.mock = mock
        self.vk = load("voicekit_startstop", "bin/voicekit")
        self.calls = []
        self.loaded = False

        def fake_run(cmd, *a, **k):
            cmd = list(cmd)
            self.calls.append(cmd)
            rc = 0
            if cmd[:2] == ["launchctl", "print"]:
                rc = 0 if self.loaded else 113
            elif cmd[:2] == ["launchctl", "bootstrap"]:
                self.loaded = True
            elif cmd[:2] == ["launchctl", "bootout"]:
                self.loaded = False
            elif cmd[:1] == ["pgrep"]:
                rc = 1                                     # Hammerspoon isn't running
            return __import__("subprocess").CompletedProcess(cmd, rc, "", "")
        self.patch = mock.patch.object(self.vk.subprocess, "run", side_effect=fake_run)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.label = f"gui/{os.getuid()}/{self.vk.LABEL}"

    def launchctl(self):
        return [c[1] for c in self.calls if c[0] == "launchctl" and c[1] != "print"]

    def test_stop_mutes_and_disables_the_service(self):
        self.vk.vk.set_muted(False)
        self.vk.stop(["--keep-hammerspoon"])
        self.assertTrue(self.vk.vk.is_muted())
        self.assertIn(["launchctl", "disable", self.label], self.calls)
        self.assertIn(["launchctl", "bootout", self.label], self.calls)
        self.assertNotIn("osascript", [c[0] for c in self.calls])      # --keep-hammerspoon: the menu quits itself

    def test_start_undoes_stop(self):
        self.vk.vk.set_muted(True)
        with self.mock.patch.object(self.vk, "HS_INIT", __file__), \
                self.mock.patch.object(self.vk, "KIT", "StartStop"), \
                self.mock.patch.object(self.vk.os.path, "exists", return_value=True), \
                self.mock.patch.object(self.vk, "hs_query", return_value="1"):
            self.vk.start([])
        self.assertFalse(self.vk.vk.is_muted())
        self.assertEqual(self.launchctl()[:2], ["enable", "bootstrap"])  # enabled before it's loaded
        self.assertTrue(self.loaded)
        self.assertIn(["open", "-g", "-a", "Hammerspoon"], self.calls)

