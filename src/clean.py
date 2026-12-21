import unicodedata
import numpy as np
import pandas as pd


def normalize_text(value):
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return np.nan

    text = unicodedata.normalize("NFKC", str(value)).strip()
    if text == "":
        return np.nan
    return text

def _to_int(series: pd.Series) -> pd.Series:
    """字符串列转可空整数（Int64），无法解析的置为 NaN。"""
    num = pd.to_numeric(series, errors="coerce").astype("Int64")
    return num

def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:

    out = df.copy()

    out["trip_id"] = out["trip_id"].map(normalize_text)
    out["zone_name"] = out["zone_name"].map(normalize_text)
    out["payment_type"] = out["payment_type"].map(normalize_text)


    out["passenger_count"] = _to_int(out["passenger_count"].map(normalize_text))
    out["fare_amount"] = pd.to_numeric(out["fare_amount"].map(normalize_text), errors="coerce")

    out["pickup_datetime"] = pd.to_datetime(out["pickup_datetime"].map(normalize_text), errors="coerce")

    return out