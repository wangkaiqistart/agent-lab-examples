"""所有参数都用从开始计时算起的整分钟。"""


def is_session_valid(now: int, expires_at: int) -> bool:
    return now < expires_at
