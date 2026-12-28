import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

from decision import Cache, run, validate_decision

BAD = '{"action":"search_docs","answer":null}'
QUERY = '{"action":"search_docs","answer":null,"query":"登录"}'
DONE = '{"action":"finish","query":null,"answer":"完成"}'


class Rules(unittest.TestCase):
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    cache = Cache("登录", "v1", now, "旧回答")

    def test_errors(self):
        for raw, expected in [
            ("{", "json_invalid"),
            (BAD, "missing"),
            (QUERY.replace('"登录"', "null"), "value_error"),
        ]:
            decision, issues = validate_decision(raw)
            self.assertIsNone(decision)
            self.assertEqual(issues[0][1], expected)

    def test_never_search_on_failure(self):
        """修复次数耗尽时，有缓存就能继续执行搜索吗？

        让模型连续交回无效决策。
        无缓存时失败，有缓存时降级，两组都调用模型三次，搜索零次。
        检查副作用才能分辨降级与误执行。
        """
        for cache, status in [(None, "failed"), (self.cache, "degraded")]:
            ask = Mock(return_value=BAD)
            search = Mock()
            self.assertEqual(run("登录", ask, search, self.now, cache)[0], status)
            self.assertEqual(ask.call_count, 3)
            search.assert_not_called()

    def test_success_after_repair(self):
        ask = Mock(side_effect=[BAD, QUERY, DONE])
        search = Mock(return_value="依据")
        self.assertEqual(run("登录", ask, search, self.now), ("completed", "完成"))
        search.assert_called_once_with("登录")
        self.assertEqual(ask.call_args_list[1].args[2]["issues"], [(["query"], "missing")])
        self.assertEqual(ask.call_args.args[1:], (("依据",), None))

    def test_no_cache_after_new_observation(self):
        ask = Mock(side_effect=[QUERY, BAD, BAD, BAD])
        self.assertEqual(run("登录", ask, lambda _: [], self.now, self.cache), ("failed", None))

    def test_expiry(self):
        for age in [-1, 0, 300, 301]:
            self.assertEqual(
                self.cache.matches("登录", self.now + timedelta(seconds=age)), age in (0, 300)
            )
        self.assertFalse(
            replace(self.cache, created=self.now.replace(tzinfo=None)).matches("登录", self.now)
        )
        self.assertFalse(replace(self.cache, version="v0").matches("登录", self.now))
        self.assertFalse(self.cache.matches("另一个任务", self.now))

    def test_blank_query_never_triggers_search(self):
        search = Mock()
        ask = Mock(return_value=QUERY.replace("登录", "  "))
        self.assertEqual(run("登录", ask, search, self.now), ("failed", None))
        self.assertEqual(ask.call_count, 3)
        search.assert_not_called()
        self.assertFalse(replace(self.cache, answer="  ").matches("登录", self.now))

    def test_transport_not_repaired(self):
        ask = Mock(side_effect=TimeoutError)
        with self.assertRaises(TimeoutError):
            run("登录", ask, Mock(), self.now)
        ask.assert_called_once()

    def test_limit(self):
        search = Mock(return_value=[])
        self.assertEqual(
            run("登录", Mock(return_value=QUERY), search, self.now), ("limit", None)
        )
        self.assertEqual(search.call_count, 3)


class RealDecision(unittest.TestCase):
    def test_file(self):
        from pathlib import Path

        from decision import validate_decision

        item, errors = validate_decision(Path(__file__).with_name("decision.json").read_bytes())
        self.assertEqual(errors, [])
        self.assertEqual(item.query, "差旅报销")
