"""受控的长期线索和只读检索。用小词表及人工特征隔离检索实验，文件均为本地样本。"""

import json
import re
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from math import log, sqrt
from pathlib import Path
from tempfile import TemporaryDirectory

from search import Node, hybrid_retrieve

ROOT = Path(__file__).with_name("corpus")
WORDS = ("登录", "会话", "支付", "确认", "有效期", "SESSION_TTL_MINUTES")
FEATURES = (
    ("登录", "登入", "SESSION_TTL_MINUTES"),
    ("会话", "存活", "SESSION_TTL_MINUTES"),
    ("支付", "付款"),
    ("有效期", "多久", "分钟", "TTL"),
)


@dataclass(frozen=True)
class Chunk:
    key: str
    kind: str
    source: str
    line: int
    body: str

    @property
    def mark(self):
        return sha256(self.body.encode()).hexdigest()


def ingest(root):
    title = ""
    rows = []
    for n, line in enumerate((root / "policy.md").read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("## "):
            title = line[3:]
        elif line.strip() and not line.startswith("#"):
            rows.append(Chunk("p" + str(n), "doc", "policy.md", n, title + " " + line))
    for n, line in enumerate((root / "session.py").read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("SESSION_TTL_MINUTES"):
            rows.append(Chunk("c" + str(n), "code", "session.py", n, line))
    return rows


def tokens(text):
    return Counter({word: text.count(word) for word in WORDS if word in text})


def vector(text):
    raw = [int(any(term in text for term in group)) for group in FEATURES]
    norm = sqrt(sum(raw)) or 1
    return [x / norm for x in raw]


def rankings(question, chunks):
    docs = {row.key: tokens(row.body) for row in chunks}
    length = sum(q.total() for q in docs.values()) / max(len(docs), 1) or 1
    lexical = Counter()
    for word in tokens(question):
        df = sum(word in q for q in docs.values())
        idf = log(1 + (len(docs) - df + 0.5) / (df + 0.5))
        for key, q in docs.items():
            freq = q[word]
            if freq:
                lexical[key] += (
                    idf * freq * 2.2 / (freq + 1.2 * (0.25 + 0.75 * q.total() / length))
                )
    query = vector(question)
    dense = Counter()
    for item in chunks:
        score = sum(x * y for x, y in zip(query, vector(item.body), strict=True))
        if score > 0:
            dense[item.key] = score
    return [k for k, _ in dense.most_common()], [k for k, _ in lexical.most_common()]


class Notebook:
    def __init__(self, folder, project="mall", version="new", *, write=False):
        self.path = Path(folder) / "concept.json"
        self.project = project
        self.version = version
        self.write = write
        self.rows = ingest(ROOT) if (project, version) == ("mall", "new") else []
        self.audit = []

    def search(self, question, kind=None, k=3, vector_on=True, limit=300):
        rows = [item for item in self.rows if kind is None or item.kind == kind]
        nodes = [Node(r.key, self.project, self.version, r.kind) for r in rows]
        dense, keyword = rankings(question, rows)
        keys = hybrid_retrieve(
            nodes,
            dense if vector_on else [],
            keyword,
            project=self.project,
            version=self.version,
            kind=kind,
            k=k,
        )
        by_id = {r.key: r for r in rows}
        packed = []
        for key in keys:
            row = by_id[key]
            line = f"[{len(packed) + 1}] {row.source}:{row.line} {row.body}"
            if len(line) <= limit:
                packed.append((row, line))
                limit -= len(line)
        self.audit.append(("rag_query", [row.key for row, _ in packed]))
        return packed

    def remember(self, item):
        if not self.write:
            raise PermissionError("只读")
        if item not in self.rows:
            raise ValueError("无法核实来源")
        data = {
            "project": self.project,
            "version": self.version,
            "key": item.key,
            "mark": item.mark,
        }
        self.path.write_text(json.dumps(data), encoding="utf-8")
        self.audit.append(("memory_remember", item.key))

    def recall(self):
        if not self.path.is_file():
            return None
        note = json.loads(self.path.read_text())
        if (note["project"], note["version"]) != (self.project, self.version):
            return None
        found = next(
            (r for r in self.rows if r.key == note["key"] and r.mark == note["mark"]), None
        )
        self.audit.append(("memory_recall", found.key if found else None))
        return found


def compare_ttl(packed):
    """只核对固定主题。输出值来自对应行的数字，其他主题不参与判分。"""
    facts = {}
    for n, (row, _) in enumerate(packed, 1):
        match = re.search(r"(?:登录会话有效期为|SESSION_TTL_MINUTES\s*=)\s*(\d+)", row.body)
        if match:
            facts[n] = int(match.group(1))
    if not facts:
        return "no_evidence", facts
    return ("conflict" if len(set(facts.values())) > 1 else "found"), facts


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        first = Notebook(tmp, write=True)
        docs = first.search("登录会话有效期", kind="doc", k=1)
        first.remember(docs[0][0])
        second = Notebook(tmp)
        print("跨会话", second.recall().source)
        packed = second.search("登录会话有效期", k=2)
        for _, line in packed:
            print(line)
        print(compare_ttl(packed))
