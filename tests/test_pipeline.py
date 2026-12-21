# -*- coding: utf-8 -*-
"""清洗 / 校验逻辑的单元测试。

运行方式（项目根目录）:
    python -m pytest tests -q
"""
import numpy as np
import pandas as pd

from src import clean, validate

# 测试用的规则，和配置文件里的两条保持一致
RULES = {
    "allowed_payment_types": ["card", "cash"],
    "min_passenger_count": 1,
    "max_fare_amount": 200,
}


def _raw_df() -> pd.DataFrame:
    """造一张 6 行的小表，每行埋一种问题。

    行 1 合格；行 2 负金额；行 3 支付方式越界；
    行 4 主键重复；行 5 空主键；行 6 区域名为空。
    """
    return pd.DataFrame([
        # 合格
        {"trip_id": "T1", "pickup_datetime": "2026-12-01 08:00:00",
         "zone_name": "Midtown", "passenger_count": "2",
         "fare_amount": "18.50", "payment_type": "card"},
        # 负金额
        {"trip_id": "T2", "pickup_datetime": "2026-12-01 09:00:00",
         "zone_name": "Brooklyn", "passenger_count": "1",
         "fare_amount": "-3.00", "payment_type": "card"},
        # 支付方式不在允许清单
        {"trip_id": "T3", "pickup_datetime": "2026-12-01 10:00:00",
         "zone_name": "Queens", "passenger_count": "1",
         "fare_amount": "10.00", "payment_type": "coupon"},
        # 主键和行 1 重复
        {"trip_id": "T1", "pickup_datetime": "2026-12-01 11:00:00",
         "zone_name": "Manhattan", "passenger_count": "2",
         "fare_amount": "20.00", "payment_type": "cash"},
        # 空主键
        {"trip_id": "", "pickup_datetime": "2026-12-01 12:00:00",
         "zone_name": "Bronx", "passenger_count": "2",
         "fare_amount": "16.00", "payment_type": "card"},
        # 区域名是纯空格
        {"trip_id": "T4", "pickup_datetime": "2026-12-01 13:00:00",
         "zone_name": "  ", "passenger_count": "2",
         "fare_amount": "16.00", "payment_type": "card"},
    ])


def test_normalize_text_fullwidth_and_strip():
    """全角转半角、去空格、空值归 NaN。"""
    assert clean.normalize_text("  ３  ") == "3"
    assert clean.normalize_text("  Brooklyn ") == "Brooklyn"

    # NaN 不能用 == 比较，必须用 np.isnan 判断
    assert np.isnan(clean.normalize_text(""))
    assert np.isnan(clean.normalize_text(None))


def test_clean_types():
    """清洗后各列类型正确。"""
    cleaned = clean.clean_dataframe(_raw_df())

    assert str(cleaned["passenger_count"].dtype) == "Int64"      # 可空整数
    assert np.issubdtype(cleaned["fare_amount"].dtype, np.floating)  # 浮点
    assert pd.api.types.is_datetime64_any_dtype(cleaned["pickup_datetime"])  # 日期


def test_validate_split():
    """校验后只有第一条合格，其余 5 条隔离且原因齐全。"""
    cleaned = clean.clean_dataframe(_raw_df())
    valid, quar = validate.validate(cleaned, RULES)

    # 只有 T1 通过
    assert list(valid["trip_id"]) == ["T1"]
    assert len(quar) == 5

    # 把 5 条的原因拼成一个长字符串，逐个确认都出现了
    reasons = " ".join(quar["validation_reasons"])
    assert "negative_fare_amount" in reasons
    assert "invalid_payment_type" in reasons
    assert "duplicate_trip_id" in reasons
    assert "missing_trip_id" in reasons
    assert "missing_zone_name" in reasons


def test_oversize_fare_uses_config():
    """金额上限来自配置：改配置就能改判定，不用动代码。"""
    df = pd.DataFrame([
        {"trip_id": "T9", "pickup_datetime": "2026-12-01 08:00:00",
         "zone_name": "Midtown", "passenger_count": "2",
         "fare_amount": "250.00", "payment_type": "card"},
    ])
    cleaned = clean.clean_dataframe(df)

    # 默认上限 200：250 超限，被隔离
    _, quar = validate.validate(cleaned, RULES)
    assert list(quar["validation_reasons"]) == ["oversize_fare"]

    # 上限收紧到 100：同一条依然超限
    rules_tight = {**RULES, "max_fare_amount": 100}
    _, quar2 = validate.validate(cleaned, rules_tight)
    assert list(quar2["validation_reasons"]) == ["oversize_fare"]

    # 上限放宽到 300：同一条变成合格，证明判定跟着配置走
    rules_loose = {**RULES, "max_fare_amount": 300}
    valid3, quar3 = validate.validate(cleaned, rules_loose)
    assert len(valid3) == 1 and len(quar3) == 0
