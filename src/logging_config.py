import logging, sys
from logging.handlers import RotatingFileHandler
from config.settings import LOGS_DIR, LOG_LEVEL
_configured=False
def get_logger(name):
    global _configured
    if not _configured:
        r=logging.getLogger("CYGUARD"); r.setLevel(LOG_LEVEL)
        f=logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        h=logging.StreamHandler(sys.stdout); h.setFormatter(f); r.addHandler(h)
        fh=RotatingFileHandler(LOGS_DIR/"CYGUARD.log",maxBytes=2_000_000,backupCount=3,encoding="utf-8"); fh.setFormatter(f); r.addHandler(fh)
        _configured=True
    return logging.getLogger("CYGUARD."+name)
