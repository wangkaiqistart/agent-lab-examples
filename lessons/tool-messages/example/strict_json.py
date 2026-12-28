"""校验工具请求的 JSON 文本。调用方另行检查字段、参数类型和权限。"""

import json
from math import isfinite


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("同一对象里出现重复字段")
    return obj


def _finite(text):
    value = float(text)
    if not isfinite(value):
        raise ValueError("数值必须有限")
    return value


def load_action(text):
    if not isinstance(text, str):
        raise ValueError("工具请求必须是 JSON 文本")
    # parse_constant 处理 NaN、Infinity，parse_float 还要拦住 1e500 这样的溢出。
    return json.loads(
        text, object_pairs_hook=_unique, parse_constant=_finite, parse_float=_finite
    )
