# データ品質レポート

- 入力件数: 15
- 合格件数: 7
- 隔離件数: 8
- 合格率: 46.7%
- 出力テーブル: `stg_taxi_trips`

## 隔離理由の内訳

| 理由 | 件数 |
| --- | --- |
| missing_fare_amount | 1 |
| negative_fare_amount | 1 |
| invalid_pickup_datetime | 1 |
| invalid_payment_type | 1 |
| duplicate_trip_id | 1 |
| missing_zone_name | 1 |
| invalid_passenger_count | 1 |
| missing_trip_id | 1 |
