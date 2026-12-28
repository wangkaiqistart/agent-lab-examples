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

    async def test_weather_follows_the_second_request(self):
        rainy = {"details": {"city": "北京", "weather": "雨", "temperature_c": 20}}
        turns = []

        async def read_back(messages):
            turns.append(agent.to_llm(messages))
            return replay_loop.scripted_reply(turns[-1])

        with (
            patch.object(agent, "llm_complete", read_back),
            patch.object(agent, "get_weather", return_value=rainy) as weather,
        ):
            result = await agent.agent_loop("查北京天气", verbose=False)
        weather.assert_awaited_once_with({"city": "北京"})
        self.assertEqual([len(turn) for turn in turns], [1, 3])
        self.assertEqual(
            replay_loop.read_receipt(turns[1][-1], "get_weather"), rainy["details"]
        )
        self.assertEqual(result["final_answer"], "北京雨")

    def test_repeated_keyword_is_not_an_exact_formula(self):
        case = replay_loop.evaluation.load_cases()[1]
        action = {"name": "run_python", "arguments": {"code": "print(12 * 1)"}}
        self.assertTrue(
            replay_loop.evaluation.arguments_match_contains(
                action, case["expect_arguments_contains"]
            )
        )
        # 即使最后写着正确答案，错误算式也应在核对回执前被拒绝。
        with self.assertRaisesRegex(ValueError, "固定回放参数不一致"):
            replay_loop.check_case(
                case, {"tool_calls": [action], "final_answer": "144"}, [[], []]
            )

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

    async def test_reject_incomplete_action(self):
        malformed = '{"type":"tool_call","name":"get_weather"}'
        ask = AsyncMock(return_value=malformed)
        with (
            patch.object(agent, "llm_complete", ask),
            patch.object(agent, "get_weather") as lookup,
        ):
            with self.assertRaisesRegex(ValueError, "invalid_tool_call"):
                await agent.agent_loop("查天气", verbose=False)
            lookup.assert_not_called()

    async def test_reply_and_request_share_an_id(self):
        ask = AsyncMock(side_effect=[replay_loop.call("get_weather", city="北京"), "晴"])
        with patch.object(agent, "llm_complete", ask):
            run = await agent.agent_loop("查天气", verbose=False)
        self.assertEqual(run["tool_calls"][0]["id"], run["tool_results"][0]["toolCallId"])
        self.assertEqual([len(c.args[0]) for c in ask.await_args_list], [1, 3])

    def test_incomplete_stream(self):
        from types import SimpleNamespace as Item

        for end in ["length", None, "content_filter"]:
            chunk = Item(choices=[Item(delta=Item(content="半条"), finish_reason=end)])
            with self.assertRaisesRegex(ValueError, "incomplete_reply"):
                agent.extract_response_text([chunk])


class CompactTests(unittest.TestCase):
    def test_actual_tool_result(self):
        """把乘法工具的返回值改成 21，第二轮还会说 144 吗？

        保持提问和脚本不变，只替换工具。
        断言最终文本为字符串“21”，能排除把常见答案写死在循环里的实现。
        """
        from compact import loop, scripted

        # 改成别的返回值，以免把写死的 144 当成真实回填。
        self.assertEqual(loop(scripted, {"multiply": lambda a, b: 21}, "试算"), "21")


class TextStreamTests(unittest.TestCase):
    def test_native_actions_cannot_be_flattened_into_text(self):
        from types import SimpleNamespace as Item

        for key in ("refusal", "tool_calls", "function_call"):
            with self.subTest(key=key):
                delta = Item(content="有正文", **{key: "指令或拒答"})
                chunk = Item(choices=[Item(delta=delta, finish_reason="stop")])
                shown = []
                with self.assertRaisesRegex(ValueError, "unexpected_reply"):
                    agent.extract_response_text([chunk], shown.append)
                self.assertEqual(shown, [])
