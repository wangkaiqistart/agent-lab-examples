from copy import deepcopy
from datetime import datetime, timezone
from itertools import count

class FakeDB:
    def __init__(self):
        self.rows = {}
        self.ids = count(1)

    def create(self, item):
        key = next(self.ids)
        now = datetime.now(timezone.utc)
        row = dict(deepcopy(item), id=key, status="active", created_at=now, updated_at=now)
        self.rows[key] = row
        return deepcopy(row)

    def get(self, key):
        return deepcopy(self.rows.get(key))

    def list_all(self):
        return deepcopy(list(self.rows.values()))

    def update(self, key, changes):
        if key not in self.rows:
            return None
        row = self.rows[key]
        row.update(deepcopy(changes))
        row["updated_at"] = datetime.now(timezone.utc)
        return deepcopy(row)

    def delete(self, key):
        return self.rows.pop(key, None) is not None

agent_db = FakeDB()
