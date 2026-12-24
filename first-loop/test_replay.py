"""从调用历史核对结果，避免只看最后一句话。"""

import unittest
from unittest.mock import AsyncMock, patch

import agent_loop_demo as agent
import replay_loop
from sandbox_runner import run_python_in_sandbox


class ReplayTests(unittest.IsolatedAsyncioTestCase):
    async def test_roundtrip(self):
        report = {"cases": []}
        await replay_loop.replay(report)
        self.assertEqual([row["answer"] for row in report["cases"]], ["北京晴", "144"])

    async def test_bound(self):
        # 不给模型终态。硬上限必须在下一次外部调用前生效。
        ask = AsyncMock(return_value=replay_loop.call("get_weather", city="北京"))
        with patch.object(agent, "llm_complete", ask):
            with self.assertRaisesRegex(RuntimeError, "8"):
                await agent.agent_loop("再查一次", verbose=False)
        self.assertEqual(ask.await_count, 8)

    async def test_fixed_program_only(self):
        result = await run_python_in_sandbox("print(42)")
        self.assertEqual(result["error_type"], "not_allowed")
        self.assertIsNone(result["exit_code"])

    async def test_plain_reply(self):
        with patch.object(agent, "llm_complete", AsyncMock(return_value="你好")):
            out = await agent.agent_loop("问好", verbose=False)
        self.assertEqual(out["tool_calls"], [])
        self.assertEqual(out["final_answer"], "你好")


class CompactTests(unittest.TestCase):
    def test_actual_tool_result(self):
        """把乘法工具的返回值改成 21，第二轮还会说 144 吗？

        保持提问和脚本不变，只替换工具。
        断言最终文本为字符串“21”，能排除把常见答案写死在循环里的实现。
        """
        from compact import loop, scripted

        # 改成别的返回值，以免把写死的 144 当成真实回填。
        self.assertEqual(loop(scripted, {"multiply": lambda a, b: 21}, "试算"), "21")
