import json
import os
import redis

_r = None


def r():
    global _r
    if _r is None:
        _r = redis.from_url(os.environ["REDIS_URL"], decode_responses=True)
    return _r


def get(key):
    if not os.getenv("REDIS_URL"):
        return None
    try:
        v = r().get(key)
        return json.loads(v) if v else None
    except Exception:
        return None  # Redis indisponible: on continue sans cache


def put(key, value, ttl=900):
    if not os.getenv("REDIS_URL"):
        return
    try:
        r().set(key, json.dumps(value, default=str), ex=ttl)
    except Exception:
        pass
