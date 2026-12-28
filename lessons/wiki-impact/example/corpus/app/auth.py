"""只模拟时间和生命周期，不能用作真实凭证。"""

from .session import is_session_valid

TTL = 30


def issue_token(now):
    return {"expires_at": now + TTL}


def check(token, now):
    return is_session_valid(now, token["expires_at"])


def touch(token, now):
    if check(token, now):
        return issue_token(now)
    return None


def logout(token):
    raise NotImplementedError("需求尚未落地")
