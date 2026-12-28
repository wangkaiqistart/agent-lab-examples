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

assert citation("A", "a") == "v2"
assert citation("B", "a") == "v1"
pilots.clear()
assert citation("A", "a") == "v2"
assert citation("A", "b") == "v1"
assert route("A", "b") == stable
print("在途任务保留 v2，新任务恢复 v1")
