from unittest import TestCase

test = TestCase()

stable = ("prompt1", "model1", "index1")
candidate = ("prompt2", "model2", "index2")
pilots = {"A"}
bound = {}
index = {"index1": "v1", "index2": "v2"}

def route(tenant, run):
    release = candidate if tenant in pilots else stable
    return bound.setdefault((tenant, run), release)

def citation(tenant, run):
    return index[route(tenant, run)[2]]

# 先启动两个租户的任务，再撤回灰度。断言只检查已经发生的事。
pilot = route("A", "a")
control = route("B", "a")
test.assertEqual(pilot, candidate)
test.assertEqual(citation("A", "a"), "v2")
test.assertEqual(control, stable)
test.assertEqual(citation("B", "a"), "v1")
pilots.clear()
pending = citation("A", "a")
fresh = citation("A", "b")
test.assertEqual(route("A", "a"), candidate)
test.assertEqual(pending, "v2")
test.assertEqual(route("A", "b"), stable)
test.assertEqual(fresh, "v1")
test.assertEqual(len(bound), 3)
print(f"在途任务保留 {pending}，新任务恢复 {fresh}")
