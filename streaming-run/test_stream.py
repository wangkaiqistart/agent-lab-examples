import unittest
from unittest.mock import Mock

from app import RunState, execute_run, sample
from frames import encode_sse, latency


class StreamTests(unittest.TestCase):
    def setUp(self):
        self.run_state = RunState()

    def test_reconnect(self):
        src = Mock(side_effect=sample)
        s = self.run_state
        execute_run(s, src)
        self.assertEqual([len(s.subscribe(i)) for i in (-1, 17, -1)], [20, 2, 20])
        self.assertEqual(s.subscribe(17), s.events[18:])
        self.assertEqual(s.subscribe(19), [])
        src.assert_called_once()

    def test_usage(self):
        execute_run(self.run_state, sample)
        self.assertEqual(self.run_state.events[-1]["data"]["usage"], {"total_tokens": 12})

    def test_partial(self):
        """已经发出“除数”后断流，页面应该保留什么？

        让上游在首段之后超时。
        最后事件是 run.failed，partial_text 仍为“除数”，发送次数为 1。
        这样可以同时发现丢失正文和重复执行。
        """

        def broken():
            yield {"text": "除数"}
            raise TimeoutError

        send = Mock(side_effect=broken)
        execute_run(self.run_state, send)
        send.assert_called_once()
        end = self.run_state.events[-1]
        self.assertEqual((end["kind"], end["data"]["partial_text"]), ("run.failed", "除数"))

    def test_retry_before_output(self):
        source = Mock(side_effect=[TimeoutError(), sample()])
        execute_run(self.run_state, source)
        self.assertEqual(source.call_count, 2)
        self.assertTrue(self.run_state.closed)

    def test_progress_or_empty_chunk_closes_retry(self):
        for chunk in ({"progress": 1}, {"text": ""}):

            def timeout_after_first(part=chunk):
                yield part
                raise TimeoutError

            state = RunState()
            source = Mock(side_effect=timeout_after_first)
            execute_run(state, source)
            source.assert_called_once()
            self.assertEqual(state.events[-1]["kind"], "run.failed")
            self.assertEqual(state.events[-1]["data"]["partial_text"], "")

    def test_missing_usage_remains_unknown(self):
        execute_run(self.run_state, lambda: [{"text": "好", "finish_reason": "stop"}])
        self.assertEqual(self.run_state.events[-1]["kind"], "run.completed")
        self.assertEqual(self.run_state.events[-1]["data"], {"text": "好", "usage": None})

    def test_no_retry_past_limit(self):
        source = Mock(side_effect=TimeoutError)
        execute_run(self.run_state, source)
        self.assertEqual(source.call_count, 3)

    def test_cancel(self):
        s = self.run_state

        def stream():
            yield {"text": "开头"}
            self.assertEqual(s.cancel_run(), "cancelling")
            yield {"text": "后续"}

        execute_run(s, stream)
        self.assertEqual(s.events[-1]["data"], {"partial_text": "开头"})
        self.assertEqual(s.cancel_run(), "finished")

    def test_no_completion_without_stop(self):
        execute_run(self.run_state, lambda: [{"text": "半句"}])
        self.assertEqual(self.run_state.events[-1]["kind"], "run.failed")

    def test_closed(self):
        s = self.run_state
        execute_run(s, sample)
        with self.assertRaises(ValueError):
            s.append("text.delta")
        with self.assertRaises(ValueError):
            execute_run(s, sample)
        with self.assertRaises(ValueError):
            s.subscribe(20)

    def test_frame_and_copy(self):
        s = self.run_state
        s.append("text.delta", text="a\nb")
        view = s.subscribe()
        self.assertEqual(
            encode_sse(view[0]), 'id: 0\nevent: text.delta\ndata: {"text":"a\\nb"}\n\n'
        )
        view[0]["data"]["text"] = "变更"
        self.assertEqual(s.events[0]["data"]["text"], "a\nb")

    def test_latency(self):
        self.assertEqual(latency([(0.1, {}), (2.4, {"text": "好"})])["first_text"], 2.4)
        self.assertIsNone(latency([(0.1, {})])["first_text"])


class EncodedFrame(unittest.TestCase):
    def test_example_frame(self):
        from pathlib import Path

        from app import RunState, execute_run, sample
        from frames import encode_sse

        state = RunState()
        execute_run(state, sample)
        self.assertEqual(
            encode_sse(state.events[17]), Path(__file__).with_name("example.sse").read_text()
        )


class TextStreamTests(unittest.TestCase):
    def test_only_usage_can_follow_the_end_of_text(self):
        for tail in (
            [{"finish_reason": "length"}, {"finish_reason": "stop"}],
            [{"finish_reason": "stop"}, {"text": "续写"}],
            [{"finish_reason": "stop"}, {"progress": 3}],
            [{"refusal": "拒答", "finish_reason": "stop"}],
            [{"tool_calls": ["查询"], "finish_reason": "stop"}],
            [{"function_call": {"name": "查单"}, "finish_reason": "stop"}],
            [{"text": 3, "finish_reason": "stop"}],
        ):
            with self.subTest(tail=tail):
                run = RunState()
                execute_run(run, lambda rest=tail: [{"text": "已发"}, *rest])
                self.assertEqual(
                    [r["kind"] for r in run.events], ["run.started", "text.delta", "run.failed"]
                )
                self.assertEqual(run.events[-1]["data"]["partial_text"], "已发")

    def test_stop_needs_text(self):
        for part in ("", "  ", None):
            run = RunState()
            execute_run(run, lambda text=part: [{"text": text, "finish_reason": "stop"}])
            self.assertEqual(run.events[-1]["kind"], "run.failed")
