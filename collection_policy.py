"""Offline boundary. There is deliberately no credential or environment override."""
from functools import wraps

NOTICE = '外部収集は停止中です。取得・保存・公開の許諾を確認してください。'


def paused(function):
    @wraps(function)
    def blocked(*args, **kwargs):
        raise SystemExit(NOTICE)
    return blocked


def deny(*args, **kwargs):
    raise PermissionError(NOTICE)
