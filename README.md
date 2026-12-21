# Python 数据接入・清洗・质检管道

用 Python + pandas 搭建的一条数据处理管道：把脏的营业 CSV 接入，做格式整理和类型转换，按业务规则校验，合格数据落库到 DuckDB，不合格数据带原因隔离，最后生成 Markdown 质检报告。

## 技术栈

- Python 3.13
- pandas（读数据、清洗、类型转换）
- DuckDB（本地分析库，合格数据落库）
- pytest（单元测试）

## 目录结构

```
python_de_pipeline_build/
├── config/pipeline_config.json     # 路径与校验规则配置
├── data/
│   ├── raw/                        # 原始脏数据（输入）
│   ├── cleaned/                    # 合格数据（输出）
│   ├── quarantine/                 # 隔离数据，带失败原因（输出）
│   └── warehouse.duckdb            # DuckDB 数据库文件（输出）
├── reports/
│   ├── quality_report.md           # 质检报告（输出）
│   └── pipeline.log                # 运行日志（输出）
├── src/
│   ├── ingest.py                   # 接入层
│   ├── clean.py                    # 清洗层
│   ├── validate.py                 # 校验层
│   ├── load.py                     # 加载层
│   └── pipeline.py                 # 总管编排
└── tests/test_pipeline.py          # 单元测试
```

## 安装

```powershell
pip install -r requirements.txt
```

## 运行

在项目根目录执行：

```powershell
python -m src.pipeline
```

指定其他配置文件：

```powershell
python -m src.pipeline --config config/pipeline_config.json
```

## 运行测试

```powershell
python -m pytest tests -q
```

## 管道四层职责

| 层 | 文件 | 做什么 |
|----|------|--------|
| 接入 | `ingest.py` | 读原始 CSV，所有字段按字符串读入，不让 pandas 猜类型 |
| 清洗 | `clean.py` | 全角转半角、去首尾空格、类型转换（整数/小数/日期），只整理格式，不判好坏 |
| 校验 | `validate.py` | 按规则逐条检查，分合格与隔离两堆，不合格记录保留失败原因 |
| 加载 | `load.py` | 合格数据落 CSV 与 DuckDB，隔离数据落 CSV，统计原因并生成报告 |

## 校验规则

| 原因码 | 触发条件 |
|--------|---------|
| `missing_trip_id` | 主键为空 |
| `duplicate_trip_id` | 主键重复（第二条起） |
| `missing_fare_amount` | 金额为空 |
| `negative_fare_amount` | 金额为负 |
| `oversize_fare` | 金额超过配置上限（默认 200） |
| `missing_passenger_count` | 乘客数为空 |
| `invalid_passenger_count` | 乘客数低于配置下限 |
| `missing_zone_name` | 区域名为空或纯空格 |
| `invalid_payment_type` | 支付方式不在允许清单 |
| `invalid_pickup_datetime` | 上车时间无法解析 |

以上判定条件中的支付方式清单、乘客数下限、金额上限，全部来自 `config/pipeline_config.json`，改动参数不需要改代码：

| 配置项 | 作用 |
|--------|------|
| `allowed_payment_types` | 允许的支付方式清单 |
| `min_passenger_count` | 乘客数下限 |
| `max_fare_amount` | 单笔金额上限 |

## 设计要点

- **分层职责单一**：每层只干一件事，出问题好定位。
- **不合格数据不删除**：隔离到单独文件并附原因，便于追溯和修正上游。
- **重复执行安全**：入库用 `CREATE OR REPLACE TABLE` 覆盖重建，校验层按主键去重，重复跑结果一致。
- **配置与代码分离**：路径、支付方式清单、乘客下限都在 JSON 配置里，改参数不用改代码。
