import os

# 供练习判断配置是否被实际引用。app/auth.py 没有导入此处的值。
TTL = int(os.environ.get("DEMO_LOGIN_MINUTES", "45"))
