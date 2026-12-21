import pandas as pd

def read_raw_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, dtype = str, keep_default_na = False)
    return df

if __name__ == "__main__":
    df = read_raw_csv("data/raw/trips_raw.csv")
    print(df.shape)