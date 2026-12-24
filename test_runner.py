import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from unittest.mock import patch

from run_model import ask, cases, evaluate, main


class Adapter(unittest.TestCase):
    @patch("run_model.post")
    def test_replay_has_no_network(self, post):
        with patch("sys.argv", ["run_model.py"]), redirect_stdout(StringIO()) as out:
            main()
        post.assert_not_called()
        self.assertIn('"exact_correct": 3', out.getvalue())

    @patch("run_model.post")
    def test_remote_requires_explicit_flag(self, post):
        args = [
            "run_model.py",
            "--provider",
            "grok",
            "--model",
            "test",
            "--out",
            "unused.json",
        ]
        with (
            patch("sys.argv", args),
            redirect_stderr(StringIO()),
            self.assertRaises(SystemExit),
        ):
            main()
        post.assert_not_called()

    @patch.dict(os.environ, {"GROK_API_KEY": "dummy"})
    @patch("run_model.post")
    def test_local_prompts_only(self, post):
        post.return_value = {
            "choices": [{"finish_reason": "stop", "message": {"content": "HOLD\n"}}]
        }
        rows = cases()
        got = evaluate(lambda q: ask("local", "fixture", q), rows)
        self.assertEqual(list(got.values()), ["HOLD"] * 6)
        self.assertEqual(post.call_count, 6)
        for call, row in zip(post.call_args_list, rows):
            url, body = call.args
            self.assertEqual(url, "http://127.0.0.1:8080/v1/chat/completions")
            self.assertEqual(
                body["messages"], [{"role": "user", "content": row["prompt"]}]
            )

    @patch.dict(os.environ, {"GROK_API_KEY": "dummy"})
    @patch("run_model.post")
    def test_responses_protocol(self, post):
        msg = {"type": "message", "content": [{"type": "output_text", "text": "KEEP"}]}
        post.return_value = {
            "status": "completed",
            "output": [{"type": "reasoning"}, msg],
        }
        self.assertEqual(ask("grok", "fixture", "test"), "KEEP")
        self.assertEqual(post.call_args.args[0], "https://api.grok.com/v1/responses")
        self.assertFalse(post.call_args.args[1]["store"])
        post.return_value["status"] = "incomplete"
        with self.assertRaises(ValueError):
            ask("grok", "fixture", "test")

    def test_explanations_do_not_count(self):
        for answer in ("KEEP because", "keep", None, "", "KEEP REVIEW"):
            with self.assertRaises(ValueError):
                evaluate(lambda _: answer, cases())
