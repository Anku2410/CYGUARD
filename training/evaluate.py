import json
from training.train_text import train_text
from training.train_url import train_url
if __name__=="__main__":
    print("Re-train/evaluate individual models with held-out test splits.")
    print(json.dumps({"text":train_text(),"url":train_url()},indent=2))
