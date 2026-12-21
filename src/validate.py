import pandas as pd


def _row_reasons(row: pd.Series, rules: dict, seen_ids: set) -> list:
    """返回单行的失败原因列表；空列表表示通过。"""
    reasons = []

    # 规则 1：主键非空 + 不重复
    trip_id = row["trip_id"]
    if pd.isna(trip_id) or str(trip_id).strip() == "":
        reasons.append("missing_trip_id")
    else:
        if trip_id in seen_ids:
            reasons.append("duplicate_trip_id")
        seen_ids.add(trip_id)

    # 规则 2：金额非空、非负、不超过上限
    fare = row["fare_amount"]
    if pd.isna(fare):
        reasons.append("missing_fare_amount")
    elif float(fare) < 0:
        reasons.append("negative_fare_amount")
    elif float(fare) > rules["max_fare_amount"]:
        reasons.append("oversize_fare")

    # 你写：如果 pd.isna(fare) → append "missing_fare_amount"
    # 否则如果 float(fare) < 0 → append "negative_fare_amount"

    # 规则 3：乘客数非空且 >= 下限
    cnt = row["passenger_count"]
    if pd.isna(cnt):
        reasons.append("missing_passenger_count")
    elif int(cnt) < rules["min_passenger_count"]:
        reasons.append("invalid_passenger_count")
    # 你写：空 → "missing_passenger_count"；小于 rules["min_passenger_count"] → "invalid_passenger_count"

    # 规则 4：区域名非空
    zone = row["zone_name"]
    if pd.isna(zone) or str(zone).strip() == "":
        reasons.append("missing_zone_name")
    # 你写：空或去空格是空串 → "missing_zone_name"

    # 规则 5：支付方式在允许清单内
    pay = row["payment_type"]
    if pd.isna(pay) or str(pay) not in rules["allowed_payment_types"]:
        reasons.append("invalid_payment_type")

    # 你写：空，或 str(pay) 不在 rules["allowed_payment_types"] 里 → "invalid_payment_type"

    # 规则 6：上车时间合法
    if pd.isna(row["pickup_datetime"]):
        reasons.append("invalid_pickup_datetime")

    return reasons

def validate(df: pd.DataFrame, rules: dict):
    """校验全表，返回 (valid_df, quarantine_df)。"""
    seen_ids: set = set()
    valid_rows, quar_rows = [], []

    for _, row in df.iterrows():
        reasons = _row_reasons(row, rules, seen_ids)
        record = row.to_dict()
        if reasons:
            record["validation_reasons"] = ";".join(reasons)
            quar_rows.append(record)
            # 你写：原因用 ";" 拼成一个字符串，存进 record["validation_reasons"]
            # 然后 append 到 quar_rows
            
        else:
            # 你写：原因列填空字符串，append 到 valid_rows
            record["validation_reasons"] = ""
            valid_rows.append(record)

    valid_df = pd.DataFrame(valid_rows)   # 用 pd.DataFrame 把 valid_rows 变回表
    quar_df = pd.DataFrame(quar_rows)      # 用 pd.DataFrame 把 quar_rows 变回表
    return valid_df, quar_df
