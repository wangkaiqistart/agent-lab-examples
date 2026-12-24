"""把四个独立的规则接到同一个命令行入口，便于改变样本进行对照。"""

from choose import choose
from delivery import decide
from shipping import next_step
from tickets import rank

if __name__ == "__main__":
    print("配送", next_step({"stock": 8, "warehouse": "BJ"}))
    print("候选", rank((1, 0)), "证据冲突", choose("普通", [1, 2], 1, True))
    state = {"A": "verified", "B": "verified", "C": "timeout"}
    print("验收", decide(state, 1), decide(state, 0))
