import pandas as pd
from src.exceptions import DatasetMissingError,InvalidInputError
MIN_PER_CLASS=4
def load_labeled(path,col):
    """Load + validate a labelled CSV. De-duplicates (prevents train/test leakage) and drops conflicts/blank rows.
    Returns (dataframe, report)."""
    try: df=pd.read_csv(path)
    except FileNotFoundError as e: raise DatasetMissingError(f"Dataset not found: {path}") from e
    except (pd.errors.EmptyDataError,pd.errors.ParserError,UnicodeDecodeError) as e: raise InvalidInputError(f"Dataset unreadable: {e}") from e
    for c in (col,"label"):
        if c not in df.columns: raise InvalidInputError(f"Dataset must contain a '{c}' column (found: {list(df.columns)}).")
    if df.empty: raise InvalidInputError("Dataset is empty.")
    n0=len(df); rep={"rows_read":n0,"warnings":[]}
    lab=pd.to_numeric(df["label"],errors="coerce")
    if lab.isna().any() or not lab.isin([0,1]).all(): raise InvalidInputError("Labels must be numeric 0 (benign) or 1 (malicious).")
    df=df.assign(label=lab.astype(int)); blank=df[col].isna()|(df[col].astype(str).str.strip()=="")
    rep["blank_rows_removed"]=int(blank.sum()); df=df[~blank].copy(); df[col]=df[col].astype(str).str.strip()
    before=len(df); df=df.drop_duplicates(subset=[col,"label"]); rep["duplicates_removed"]=before-len(df)
    conflict=df[col].duplicated(keep=False); rep["conflicting_rows_removed"]=int(conflict.sum()); df=df[~conflict]
    if rep["duplicates_removed"]: rep["warnings"].append(f"{rep['duplicates_removed']} duplicate rows removed to avoid train/test leakage.")
    if rep["blank_rows_removed"]: rep["warnings"].append(f"{rep['blank_rows_removed']} blank rows removed.")
    if rep["conflicting_rows_removed"]: rep["warnings"].append(f"{rep['conflicting_rows_removed']} rows with conflicting labels removed.")
    vc=df["label"].value_counts()
    if len(vc)<2: raise InvalidInputError("Dataset needs both classes (0 and 1).")
    if vc.min()<MIN_PER_CLASS: raise InvalidInputError(f"Each class needs at least {MIN_PER_CLASS} unique samples (smallest class has {int(vc.min())}).")
    return df.reset_index(drop=True),rep
