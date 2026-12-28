#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 1 || ! $1 =~ ^[a-zA-Z][a-zA-Z0-9_-]*$ ]]; then
    echo "需要一个合法项目名" >&2
    exit 2
fi

project=$1
mkdir "$project"
cd "$project"
mkdir src tests
touch src/__init__.py
cat > .gitignore <<'EOF'
.venv/
.env
__pycache__/
*.py[cod]
.pytest_cache/
.coverage
build/
dist/
*.log
EOF

cat > requirements.txt <<'EOF'
fastapi==0.168.4
pydantic==2.14.4
uvicorn==0.58.0
EOF

cat > requirements-dev.txt <<'EOF'
-r requirements.txt
httpx2==2.18.2
pytest==9.2.0
EOF

cat > src/main.py <<'PY'
from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/agents")
def agents(limit: int = Query(10, ge=1, le=50)):
    return {"limit": limit, "items": []}
PY

cat > tests/test_api.py <<'PY'
import pytest
from fastapi.testclient import TestClient
from src.main import app

@pytest.fixture
def client():
    with TestClient(app) as session:
        yield session

def test_health(client):
    response = client.get("/health")
    assert (response.status_code, response.json()) == (200, {"status": "ok"})
    defaults = client.get("/agents")
    assert defaults.status_code == 200 and defaults.json() == {"limit": 10, "items": []}

@pytest.mark.parametrize("limit", [1, 50])
def test_valid_limit(client, limit):
    response = client.get("/agents", params={"limit": limit})
    assert response.status_code == 200
    assert response.json() == {"limit": limit, "items": []}

@pytest.mark.parametrize("limit", [0, 51, "one"])
def test_invalid_limit(client, limit):
    response = client.get("/agents", params={"limit": limit})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "limit"]
PY

cat > README.md <<'EOF'
在项目根目录使用 Python 3.12 和 Git。执行以下命令安装依赖，再验证健康检查和分页上下界。

    .venv/bin/python -m pip install -r requirements-dev.txt
    .venv/bin/python -m pytest -q

若从 Git 新检出项目，先执行 python3.12 -m venv .venv。虚拟环境不进仓库。
EOF

git init -b main -q
python3.12 -m venv .venv
printf '已创建 %s，请按 README 安装依赖并测试。\n' "$project"
