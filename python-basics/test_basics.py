import asyncio
import unittest
from unittest.mock import Mock

from last_question import last_question
from parallel import demo
from pydantic import ValidationError
from request_model import Request, validate
from retry import LookupUnavailable, lookup


class Basics(unittest.TestCase):
    def test_ignore_empty(self):
        rows = [{"role": "user", "content": " 问题 "}, {"role": "user", "content": " "}]
        self.assertEqual(last_question(rows), "问题")
        self.assertEqual(rows[0]["content"], " 问题 ")
        self.assertIsNone(last_question(rows[1:]))

    def test_do_not_retry_wrong_data(self):
        read = Mock(side_effect=ValueError("参数错误"))
        with self.assertRaises(ValueError):
            lookup(read)
        read.assert_called_once()

    def test_keep_cause(self):
        """连续两次超时，调用方还能定位最初的失败原因吗？

        让读取函数每次都抛出 TimeoutError。
        检查调用次数恰好为 2，最终异常为 LookupUnavailable，且原始超时仍可从异常链找到。
        """
        read = Mock(side_effect=TimeoutError())
        with self.assertRaises(LookupUnavailable) as error:
            lookup(read)
        self.assertIsInstance(error.exception.__cause__, TimeoutError)
        self.assertEqual(read.call_count, 2)

    def test_join(self):
        self.assertEqual(asyncio.run(demo()), ("订单完成", "政策完成"))

    def test_invalid_message(self):
        for role, text in [("user", " "), ("assistant", "答复"), ("user", "问" * 501)]:
            with self.assertRaises(ValidationError):
                validate(role, text)
        with self.assertRaises(ValidationError):
            Request.model_validate({"messages": []})

    def test_user_can_add_another_line(self):
        rows = [
            {"role": "user", "content": text} for text in ("哪天发版？", "我问的是客户端。")
        ]
        self.assertEqual(Request(messages=rows).messages[-1].content, "我问的是客户端。")
        rows[-1]["content"] = None
        self.assertEqual(last_question(rows), "哪天发版？")
        with self.assertRaises(ValidationError):
            Request(messages=rows)
