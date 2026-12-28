from unittest import TestCase

test = TestCase()

def stream(routes, trace):
    sent = False
    for name, provider in routes:
        trace.append(name)
        try:
            for piece in provider():
                if piece:
                    sent = True
                    yield piece
            if not sent:
                raise RuntimeError("空流")
            return
        except TimeoutError:
            if sent:
                raise
    raise RuntimeError("候选耗尽")

def primary(text):
    yield text
    raise TimeoutError()

def run(first):
    attempts, visible = [], []
    routes = [("A", lambda: primary(first)), ("B", lambda: iter(["备用"]))]
    try:
        visible.extend(stream(routes, attempts))
        return attempts, visible, "done"
    except TimeoutError:
        return attempts, visible, "interrupted"

test.assertEqual(run(""), (["A", "B"], ["备用"], "done"))
test.assertEqual(run("半句"), (["A"], ["半句"], "interrupted"))
for parts in ([], [""]):
    trace = []
    try:
        list(stream([("A", lambda: iter(parts)), ("B", lambda: iter(["备用"]))], trace))
    except RuntimeError as exc:
        test.assertEqual(str(exc), "空流")
        test.assertEqual(trace, ["A"])
    else:
        raise AssertionError("空流被当成可重试的超时")
attempts = []
try:
    list(stream([(name, lambda: primary("")) for name in ("A", "B")], attempts))
except RuntimeError as exc:
    test.assertEqual(str(exc), "候选耗尽")
    test.assertEqual(attempts, ["A", "B"])
else:
    raise AssertionError("全部超时后没有报告失败")
print("首段前切换，首段后中止")
