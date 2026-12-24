def refresh_expiry(now):
    """刻意保留旧规则，供核对规则变更与实际行为之间的差距。"""
    return now + 30 * 60
