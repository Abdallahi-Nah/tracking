from .base import Carrier


class Msc(Carrier):
    name = "msc"

    def track(self, number):
        # MSC n'a pas d'API publique. Options: agregateur ou scraping autorise.
        return None
