"""复用四份独立小程序。每一份末尾都含可以单独执行的最小断言。"""

import asyncio

from last_question import history, last_question
from parallel import demo
from request_model import validate
from retry import lookup

if __name__ == "__main__":
    question = last_question(history)
    message = validate("user", question).messages[0]
    print("有效提问", message.content)
    print("查询结果", lookup(lambda: "已就绪"))
    print("并发读取", asyncio.run(demo()))
