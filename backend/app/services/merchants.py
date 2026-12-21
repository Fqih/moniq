import re
import unicodedata

_WS = re.compile(r"\s+")


def normalize_merchant(label: str) -> str:
    """Aturan AT-5: NFKC, huruf kecil, spasi berlebih jadi satu, trim. Satu fungsi untuk semua."""
    return _WS.sub(" ", unicodedata.normalize("NFKC", label)).strip().casefold()
