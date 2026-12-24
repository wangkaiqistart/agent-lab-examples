"""一个生产者、任意多个只读游标。每次订阅只读取当下窗口，不自动启动新任务。"""

from collections import deque


class Stream:
    def __init__(self, thread, run, capacity=2):
        if type(capacity) is not int or capacity < 1:
            raise ValueError("窗口至少保留一条")
        self.identity = (thread, run)
        self.events = deque(maxlen=capacity)
        self.last = 0
        self.status = "running"

    def publish(self, value):
        """序号只增不减，哪怕最早的内容已被丢弃，仍然可以识别客户端落后了多少。"""
        if self.status != "running":
            raise ValueError("运行已结束")
        self.last += 1
        self.events.append((self.last, value))
        return self.last

    def resume(self, thread, run, cursor=None):
        """先核对线程和运行，再比对最早序号。
        上一条已淘汰不等于一定有缺口，要看下一条还在不在。"""
        if (thread, run) != self.identity:
            raise LookupError("线程与运行不匹配")
        if cursor is not None and (type(cursor) is not int or not 0 <= cursor <= self.last):
            raise ValueError("无效的游标")
        seen = 0 if cursor is None else cursor
        oldest = self.events[0][0] if self.events else self.last + 1
        # 丢失的条数要由序号推断。收到相同的两个后缀，不代表客户端拥有相同的前缀。
        missing = max(0, oldest - seen - 1)
        return missing, [item for seq, item in self.events if seq > seen], self.status

    def disconnect(self, policy):
        """继续运行和取消需要明确的策略，结束后再次断开不会改写终态。"""
        if policy not in ("cancel", "continue"):
            raise ValueError("未知断线策略")
        if policy == "cancel" and self.status == "running":
            self.status = "cancelled"


if __name__ == "__main__":
    stream = Stream("chat", "job")
    for char in "ABCD":
        stream.publish(char)
    for cursor in [3, 4, 1, 2, None]:
        print("游标", cursor, stream.resume("chat", "job", cursor))
