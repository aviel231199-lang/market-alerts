import os

# Tests stay offline: no live Kiwi.com calls unless a test turns it on itself.
os.environ.setdefault("KIWI_LIVE", "false")
