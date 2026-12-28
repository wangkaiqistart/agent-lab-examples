from datetime import datetime, timedelta, timezone
import os
import jwt

def signing_key():
    value = os.environ["JWT_SIGNING_KEY"]
    if len(value.encode()) < 32:
        raise ValueError("请使用独立生成的随机密钥")
    return value

def issue(subject, role, seconds=300):
    # 只有已认证的服务端身份才能进入这一步。
    now = datetime.now(timezone.utc)
    claims = {"iss": "local-id", "aud": "orders", "sub": subject, "role": role, "iat": now,
              "exp": now + timedelta(seconds=seconds)}
    return jwt.encode(claims, signing_key(), algorithm="HS256")

def verify(value):
    return jwt.decode(value, signing_key(), algorithms=["HS256"],
                      issuer="local-id", audience="orders",
                      options={"require": ["iss", "aud", "exp", "iat", "sub", "role"]})
