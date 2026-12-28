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

assert route("A", "a") == candidate and citation("A", "a") == "v2"
assert route("B", "a") == stable and citation("B", "a") == "v1"
pilots.clear()
pending = citation("A", "a")
fresh = citation("A", "b")
assert route("A", "a") == candidate and pending == "v2"
assert route("A", "b") == stable and fresh == "v1"
assert len(bound) == 3
print(f"在途任务保留 {pending}，新任务恢复 {fresh}")
