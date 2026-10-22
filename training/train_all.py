import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))   # works as `python training/train_all.py` (Docker) and `python -m training.train_all`
from training.train_text import train_text
from training.train_url import train_url
if __name__=="__main__":
    print("TEXT",json.dumps(train_text(),indent=2)); print("URL",json.dumps(train_url(),indent=2))
