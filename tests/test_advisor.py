import json
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import MagicMock, patch

from frontier_advisor.contract import validate
from frontier_advisor.core import capture, consult, doctor, stale
from frontier_advisor.process import execute
from frontier_advisor.providers import decode, provider_env

FAKE = Path(__file__).with_name("fake_cli.py").resolve()
# Spelled out rather than imported, so a dropped or altered key fails the tests.
GROK_ISOLATION = {
    "GROK_DISABLE_EXPERIMENTS": "1", "GROK_SESSION_REGISTRY": "0", "GROK_BACKEND_SEARCH": "0",
    "GROK_WORKFLOWS": "0", "GROK_MANAGED_MCPS_ENABLED": "0",
    "GROK_CLAUDE_HOOKS_ENABLED": "0", "GROK_CLAUDE_MCPS_ENABLED": "0",
    "GROK_CLAUDE_RULES_ENABLED": "0", "GROK_CLAUDE_SKILLS_ENABLED": "0",
    "GROK_CLAUDE_AGENTS_ENABLED": "0",
    "GROK_CURSOR_HOOKS_ENABLED": "0", "GROK_CURSOR_MCPS_ENABLED": "0",
    "GROK_CURSOR_RULES_ENABLED": "0", "GROK_CURSOR_SKILLS_ENABLED": "0",
    "GROK_CURSOR_AGENTS_ENABLED": "0",
}
GROK_POLLUTED = {key: "0" if value == "1" else "1" for key, value in GROK_ISOLATION.items()}
# The parent environment of the environment tests: synthetic, so nothing real can be printed.
GROK_SYNTHETIC_PARENT = {"FRONTIER_ADVISOR_TEST_MARKER": "kept", **GROK_POLLUTED}
# Every other test runs with this one. A real child process on Windows needs the system
# directory, which is not a secret; nothing else is carried over from the real environment.
SUITE_ENVIRON = {"FRONTIER_ADVISOR_TEST_MARKER": "kept",
                 **{key: os.environ[key] for key in ("SYSTEMROOT",) if key in os.environ}}


class AdvisorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        # No test ever holds the real environment. Grok is launched with a copy of os.environ,
        # and a failure can print that copy (with --locals, every local variable in every
        # frame), so os.environ is a synthetic mapping for the whole of every test.
        suite_environ = self.synthetic_environ(SUITE_ENVIRON)
        suite_environ.start()
        self.addCleanup(suite_environ.stop)
        self.root = Path(self.temp.name)
        self.brief = self.root / "brief.md"
        self.brief.write_text("Review the supplied function. $(echo unsafe) & | ` %PATH%", encoding="utf-8")
        self.source = self.root / "source.py"
        self.source.write_text("def double(x):\n    return x * 2\n", encoding="utf-8")

    def run_review(self, modes=None, **kwargs):
        modes = modes or {"codex": "ok"}
        config = {"executables": {p: [sys.executable, str(FAKE), mode] for p, mode in modes.items()}}
        return consult(self.root, self.brief, ["source.py"], list(modes), self.root / "runs",
                       config=config, **kwargs)

    def test_each_adapter_uses_real_subprocess_transport(self):
        for provider in ("codex", "claude", "gemini", "grok"):
            with self.subTest(provider=provider):
                result = self.run_review({provider: "ok"})
                self.assertEqual(result["status"], "APPROVED")
                self.assertEqual(len(result["attempts"]), 1)

    def sure(self, condition, message):
        # Every environment check in these tests goes through here. unittest's own comparison
        # methods print both operands on failure, so only a fixed message may reach the output.
        self.assertTrue(condition is True, message)

    def synthetic_environ(self, values=None):
        # Swaps the mapping for a new dict instead of editing the real one in place, so nothing
        # keeps a copy of the real values to put back and a stray reference stays synthetic.
        return patch.object(os, "environ", dict(GROK_SYNTHETIC_PARENT if values is None else values))

    def popen_env(self, provider):
        # OSError stops at the launch boundary, so no provider process ever starts.
        with self.synthetic_environ():
            with patch("frontier_advisor.process.subprocess.Popen", side_effect=OSError("not launched")) as popen:
                self.run_review({provider: "ok"})
            launches = popen.call_count
            passed = popen.call_args.kwargs["env"] if launches == 1 else None
            return launches, passed is os.environ, None if passed is None else dict(passed)

    def test_grok_isolation_overrides_polluted_environment(self):
        self.sure(len(GROK_ISOLATION) == 15, "the expected switch list is not 15 entries")
        launches, is_environ, env = self.popen_env("grok")
        self.sure(launches == 1, "Grok was not launched exactly once")
        self.sure(env is not None, "Grok launched with the inherited environment")
        self.sure(not is_environ, "Grok was handed os.environ itself, not a copy")
        wrong = sorted(key for key, value in GROK_ISOLATION.items() if env.get(key) != value)
        # Switch names are not secret, so naming the ones that are wrong is safe.
        self.sure(wrong == [], f"switches not overridden: {', '.join(wrong)}")
        self.sure(env.get("FRONTIER_ADVISOR_TEST_MARKER") == "kept",
                  "an ordinary inherited variable did not reach Grok")
        self.sure(env == {"FRONTIER_ADVISOR_TEST_MARKER": "kept", **GROK_ISOLATION},
                  "Grok's environment is not the parent's variables plus the switches")

    def test_other_providers_inherit_environment(self):
        for provider in ("codex", "claude", "gemini"):
            with self.subTest(provider=provider):
                launches, _is_environ, env = self.popen_env(provider)
                self.sure(launches == 1, "the provider was not launched exactly once")
                self.sure(env is None, "provider was launched with an explicit environment")

    def test_provider_env_does_not_mutate_its_source(self):
        with self.synthetic_environ():
            before = dict(os.environ)
            child = provider_env("grok")
            aliased = child is os.environ
            if not aliased:
                child["FRONTIER_ADVISOR_CHILD_ONLY"] = "child only"
            child = None
            self.sure(not aliased, "provider_env returned os.environ itself, not a copy")
            self.sure(dict(os.environ) == before, "provider_env changed os.environ")
            base = {"KEEP": "yes", **GROK_POLLUTED}
            before = dict(base)
            self.sure(provider_env("grok", base) == {"KEEP": "yes", **GROK_ISOLATION},
                      "an explicit base_env was not used as given, plus the switches")
            self.sure(base == before, "provider_env changed its base_env")
            self.sure(provider_env("grok", {}) == GROK_ISOLATION,
                      "an empty base_env did not yield exactly the switches")
            # Pin each platform's path: on Windows the case handling removes an inherited switch
            # before the overrides are applied, which would hide a missing override elsewhere.
            for system in ("posix", "nt"):
                with patch("frontier_advisor.providers.os.name", system):
                    self.sure(provider_env("grok", dict(GROK_POLLUTED)) == GROK_ISOLATION,
                              f"with os.name {system}, an inherited switch value survived")

    def test_windows_drops_other_spellings_of_a_switch(self):
        with self.synthetic_environ():
            base = {"Grok_Workflows": "1", "grok_claude_hooks_enabled": "1", "KEEP": "yes"}
            names = sorted(base)
            with patch("frontier_advisor.providers.os.name", "nt"):
                env = provider_env("grok", base)
            self.sure(sorted(key for key in env if key.upper().startswith("GROK_")) == sorted(GROK_ISOLATION),
                      "on Windows another spelling of a switch survived beside the override")
            self.sure(env.get("KEEP") == "yes", "an ordinary base_env variable was lost")
            self.sure(sorted(base) == names, "provider_env changed its base_env")
            # Elsewhere names are case-sensitive: a differently spelled variable is a different one.
            with patch("frontier_advisor.providers.os.name", "posix"):
                env = provider_env("grok", base)
            self.sure(env.get("Grok_Workflows") == "1", "a differently spelled variable was dropped off Windows")
            self.sure(env.get("GROK_WORKFLOWS") == "0", "the switch was not set off Windows")

    def test_grok_launch_restricts_tools_and_mcp(self):
        with patch("frontier_advisor.process.subprocess.Popen", side_effect=OSError("not launched")) as popen:
            self.run_review({"grok": "ok"})
        self.assertEqual(popen.call_count, 1)
        argv = popen.call_args.args[0]
        # Spelled out rather than imported, so a dropped or altered limit fails the test.
        for flag, value in (("--tools", "todo_write"), ("--disallowed-tools", "search_tool,use_tool"),
                            ("--deny", "MCPTool(*)"), ("--permission-mode", "dontAsk")):
            with self.subTest(flag=flag):
                self.assertEqual(argv.count(flag), 1)
                self.assertEqual(argv[argv.index(flag) + 1], value)
        for flag in ("--always-approve", "--allow", "--allowed-tools", "--allowedTools"):
            self.assertNotIn(flag, argv)

    def test_doctor_requires_each_grok_flag_as_a_whole_option(self):
        config = {"executables": {"grok": [sys.executable, str(FAKE), "ok"]}}
        # Spelled out rather than imported, so a flag dropped from the requirement fails the test.
        required = ["--prompt-file", "--sandbox", "--no-subagents", "--disable-web-search",
                    "--json-schema", "--tools", "--disallowed-tools", "--deny"]

        def check(help_text):
            with patch("frontier_advisor.core.execute") as run:
                run.return_value = {"status": "completed", "exit_code": 0, "stderr": "", "stdout": help_text}
                return doctor(["grok"], config)["checks"][0]

        full = check("  " + " <VALUE>\n      ".join(required) + " <VALUE>\n")
        self.assertEqual((full["status"], full["missing_flags"]), ("compatible_help", []))
        for flag in required:
            with self.subTest(missing=flag):
                result = check(" ".join(other for other in required if other != flag))
                self.assertEqual((result["status"], result["missing_flags"]),
                                 ("incompatible_or_unavailable", [flag]))
            with self.subTest(longer_name=flag):
                # A longer option that merely starts or ends with the name is a different option.
                lookalikes = " ".join([flag + "-list", "--no" + flag[1:]] + [o for o in required if o != flag])
                self.assertEqual(check(lookalikes)["missing_flags"], [flag])

    def test_sanitized_live_grok_response(self):
        text = (FAKE.parent / "fixtures/grok-build-1.0.67.json").read_text(encoding="utf-8")
        review, usage = decode("grok", text, self.root, 262144)
        validate(review, review["artifact_hash"])
        self.assertEqual(review["verdict"], "CHANGES_REQUIRED")
        self.assertIsInstance(usage, dict)

    def test_thread_start_failure_cleans_up_real_child(self):
        launched = []
        original = subprocess.Popen
        def track(*args, **kwargs):
            proc = original(*args, **kwargs)
            launched.append(proc)
            return proc
        with patch("frontier_advisor.process.subprocess.Popen", side_effect=track), patch(
                "frontier_advisor.process.threading.Thread.start", side_effect=RuntimeError("cannot start thread")):
            with self.assertRaises(RuntimeError):
                execute([sys.executable, "-c", "import time; time.sleep(30)"], self.root, None, 1)
        self.assertTrue(launched)
        self.assertIsNotNone(launched[0].poll())

    def test_selected_symlink_retarget_is_stale(self):
        link = self.root / "selected.py"
        other = self.root / "other.py"
        other.write_bytes(self.source.read_bytes())
        try:
            link.symlink_to(self.source)
        except OSError:
            self.skipTest("Creating symlinks requires OS permission")
        originals = capture(self.root, self.brief, ["selected.py"], "code", 32768)[2]
        link.unlink()
        link.symlink_to(other)
        self.assertEqual(stale(originals), [str(link)])

    def test_duplicate_target_still_tracks_selected_alias(self):
        link = self.root / "alias.py"
        other = self.root / "other.py"
        other.write_bytes(self.source.read_bytes())
        try:
            link.symlink_to(self.source)
        except OSError:
            self.skipTest("Creating symlinks requires OS permission")
        packet, _, originals, _ = capture(self.root, self.brief, ["source.py", "alias.py"], "code", 32768)
        self.assertEqual(len(packet["evidence"]), 2)  # Brief and one unique source.
        link.unlink()
        link.symlink_to(other)
        self.assertEqual(stale(originals), [str(link)])

    def test_start_failure_attempts_tree_cleanup_after_parent_exits(self):
        proc = MagicMock()
        proc.stdout, proc.stderr = io.BytesIO(), io.BytesIO()
        proc.poll.return_value = 0
        with patch("frontier_advisor.process.subprocess.Popen", return_value=proc), patch(
                "frontier_advisor.process.threading.Thread.start", side_effect=RuntimeError("failure")), patch(
                "frontier_advisor.process.terminate_tree") as cleanup:
            with self.assertRaises(RuntimeError):
                execute(["unused"], self.root, None, 1)
        cleanup.assert_called_once_with(proc)

    def test_more_than_eight_findings_rejected(self):
        result = self.run_review({"codex": "changes"})
        answer = result["attempts"][0]["review"]
        answer["findings"] *= 9
        with self.assertRaises(ValueError):
            validate(answer, result["artifact_hash"])

    def test_fallback_only_on_execution_failure(self):
        result = self.run_review({"codex": "fail", "claude": "ok"})
        self.assertEqual([a["status"] for a in result["attempts"]], ["failed", "completed"])
        self.assertEqual(result["status"], "APPROVED")

    def test_negative_review_does_not_shop_for_approval(self):
        result = self.run_review({"codex": "changes", "claude": "ok"})
        self.assertEqual(result["status"], "CHANGES_REQUIRED")
        self.assertEqual(len(result["attempts"]), 1)

    def test_insufficient_evidence_does_not_trigger_fallback(self):
        result = self.run_review({"codex": "insufficient", "claude": "ok"})
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertEqual(len(result["attempts"]), 1)

    def test_invalid_outputs_never_approve(self):
        for mode in ("empty", "narration", "wrong_hash", "fail"):
            with self.subTest(mode=mode):
                self.assertEqual(self.run_review({"claude": mode})["status"], "INCOMPLETE")

    def test_budget_stops_fallback(self):
        result = self.run_review({"codex": "fail", "claude": "ok"}, max_calls=1)
        self.assertEqual(len(result["attempts"]), 1)
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_duplicate_providers_do_not_cycle(self):
        result = consult(self.root, self.brief, [], ["grok", "grok", "grok"], self.root / "runs",
                         config={"executables": {"grok": [sys.executable, str(FAKE), "fail"]}}, max_calls=3)
        self.assertEqual(len(result["attempts"]), 1)

    def test_council_retains_dissent(self):
        result = self.run_review({"codex": "ok", "claude": "changes"}, mode="council")
        self.assertEqual(result["status"], "CHANGES_REQUIRED")
        self.assertEqual(len(result["attempts"]), 2)

    def test_partial_council_is_incomplete(self):
        result = self.run_review({"codex": "ok", "claude": "fail"}, mode="council")
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_overbudget_council_rejected_before_call(self):
        with self.assertRaises(ValueError):
            self.run_review({"codex": "ok", "claude": "ok"}, mode="council", max_calls=1)

    def test_changes_while_reviewing_mark_result_stale(self):
        result = self.run_review({"claude": "mutate=" + str(self.source)})
        self.assertEqual(result["status"], "STALE")
        self.assertEqual(result["changed_inputs"], [str(self.source)])

    def test_context_budget_rejects_instead_of_truncating(self):
        with self.assertRaises(ValueError):
            self.run_review(max_bytes=10)

    def test_path_escape_rejected(self):
        with self.assertRaises(ValueError):
            capture(self.root, self.brief, [str(FAKE)], "code", 32768)

    def test_binary_input_rejected(self):
        self.source.write_bytes(b"a\x00b")
        with self.assertRaises(ValueError):
            self.run_review()

    def test_snapshot_hash_deterministic_and_sensitive(self):
        first = capture(self.root, self.brief, ["source.py"], "code", 32768)[1]
        self.assertEqual(first, capture(self.root, self.brief, ["source.py"], "code", 32768)[1])
        self.source.write_text("different", encoding="utf-8")
        self.assertNotEqual(first, capture(self.root, self.brief, ["source.py"], "code", 32768)[1])

    def test_dry_run_invokes_nothing(self):
        result = self.run_review({"codex": "fail"}, dry_run=True)
        self.assertEqual(result["status"], "DRY_RUN")
        self.assertEqual(result["attempts"], [])

    def test_followup_preserves_round_limit(self):
        first = self.run_review({"codex": "changes"})
        self.source.write_text("fixed", encoding="utf-8")
        second = self.run_review(follow_up=Path(first["run_directory"]) / "result.json")
        self.assertEqual(second["round"], 2)
        self.assertEqual(first["chain_id"], second["chain_id"])
        self.source.write_text("changed again", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.run_review(follow_up=Path(second["run_directory"]) / "result.json", max_rounds=100)

    def test_followup_rejects_unchanged_evidence(self):
        first = self.run_review()
        with self.assertRaises(ValueError):
            self.run_review(follow_up=Path(first["run_directory"]) / "result.json")

    def test_timeout_is_bounded_and_not_approved(self):
        start = time.monotonic()
        result = self.run_review({"claude": "timeout"}, timeout=0.2)
        self.assertEqual(result["attempts"][0]["status"], "timeout")
        self.assertLess(time.monotonic() - start, 8)

    def test_global_deadline_stops_extra_calls(self):
        result = self.run_review({"claude": "timeout", "grok": "ok"}, deadline=0.1)
        self.assertEqual(len(result["attempts"]), 1)

    def test_output_limit_stops_chatty_process(self):
        result = self.run_review({"claude": "overflow"}, output_limit=1024)
        self.assertEqual(result["attempts"][0]["status"], "output_limit")

    def test_contradictory_approval_rejected(self):
        result = self.run_review({"codex": "changes"})
        answer = result["attempts"][0]["review"]
        answer["verdict"] = "APPROVED"
        with self.assertRaises(ValueError):
            validate(answer, result["artifact_hash"])

    def test_nonzero_exit_preserved_even_with_output(self):
        result = self.run_review({"claude": "fail"})
        self.assertEqual(result["attempts"][0]["exit_code"], 7)

    def test_doctor_does_not_call_model(self):
        result = doctor(["claude"], {"executables": {"claude": [sys.executable, str(FAKE), "fail"]}})
        self.assertEqual(result["checks"][0]["status"], "compatible_help")

    def test_cli_returns_changes_exit_code(self):
        config = self.root / "config.json"
        config.write_text(json.dumps({"executables": {"grok": [sys.executable, str(FAKE), "changes"]}}), encoding="utf-8")
        proc = subprocess.run([sys.executable, "-m", "frontier_advisor", "--config", str(config),
                               "consult", "--brief", str(self.brief), "--provider", "grok",
                               "--runs", str(self.root / "runs")], capture_output=True, text=True,
                              env=dict(os.environ))
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["status"], "CHANGES_REQUIRED")


if __name__ == "__main__":
    unittest.main()
