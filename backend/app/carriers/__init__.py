from .maersk import Maersk
from .cmacgm import CmaCgm
from .msc import Msc
from .terminal49 import Terminal49

# Terminal49 en dernier: il couvre toutes les compagnies (repli)
CARRIERS = [Maersk(), CmaCgm(), Msc(), Terminal49()]


def track_any(number: str):
    for c in CARRIERS:
        try:
            t = c.track(number)
        except Exception:
            t = None
        if t:
            return t
    return None
