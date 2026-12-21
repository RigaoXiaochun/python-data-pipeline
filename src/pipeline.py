# -*- coding: utf-8 -*-
"""总管编排：接入 → 清洗 → 校验 → 加载。

执行方法（在项目根目录）:
    python -m src.pipeline
"""
import argparse      # 解析命令行参数，比如 --config
import json          # 读取配置 JSON
import logging       # 打日志
from pathlib import Path   # 路径处理

from src import ingest, clean, validate, load   # 引入同目录下四层模块

# __file__ 是当前这个文件的路径（...\src\pipeline.py）
# .resolve() 转成绝对路径；.parent 上一级（src）；再 .parent 才是项目根目录
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# 默认配置文件 = 项目根 / config / pipeline_config.json
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "pipeline_config.json"


def setup_logging() -> None:
    """配置日志：同时输出到日志文件和终端。"""
    log_path = PROJECT_ROOT / "reports" / "pipeline.log"
    logging.basicConfig(
        level=logging.INFO,   # 只记录 INFO 及以上级别
        # 日志格式：时间 [级别] 消息
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(log_path, encoding="utf-8"),  # 写进日志文件
            logging.StreamHandler(),                          # 同时打到终端
        ],
    )


def load_config(path: Path) -> dict:
    """读取 JSON 配置，返回字典。"""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def resolve(cfg_path: str) -> Path:
    """把配置里的相对路径拼成绝对路径。

    配置里写的是 "data/raw/trips_raw.csv" 这种相对路径，
    直接拿去读会找不到文件，必须拼到项目根目录下。
    """
    p = Path(cfg_path)
    # is_absolute() 判断是不是绝对路径：是就原样返回，不是就拼到项目根下
    return p if p.is_absolute() else PROJECT_ROOT / p


def run(config_path: Path) -> None:
    """执行整条管道。"""
    setup_logging()
    log = logging.getLogger("pipeline")
    cfg = load_config(config_path)

    # ---------- 1. 接入 ----------
    # 从配置取原始文件路径 → 拼成绝对路径 → 交给接入层读
    raw = ingest.read_raw_csv(resolve(cfg["raw_path"]))
    log.info("接入: %d 行", len(raw))

    # ---------- 2. 清洗 ----------
    # 只做格式整理和类型转换，不判好坏
    cleaned = clean.clean_dataframe(raw)

    # ---------- 3. 校验 ----------
    # 从配置里挑出两条规则，组装成字典传给校验层
    rules = {
        "allowed_payment_types": cfg["allowed_payment_types"],
        "min_passenger_count": cfg["min_passenger_count"],
        "max_fare_amount": cfg["max_fare_amount"],
    }
    valid_df, quar_df = validate.validate(cleaned, rules)
    log.info("校验: 合格 %d 行 / 隔离 %d 行", len(valid_df), len(quar_df))

    # ---------- 4. 加载 ----------
    # 合格表在校验时多了一列 validation_reasons（全是空串），入库前要删掉
    # errors="ignore"：万一没有这列也不报错
    valid_export = valid_df.drop(columns=["validation_reasons"], errors="ignore")

    # 合格数据 → 清洗后 CSV；不合格数据 → 隔离 CSV（保留原因列，便于追溯）
    load.save_csv(valid_export, resolve(cfg["cleaned_path"]))
    load.save_csv(quar_df, resolve(cfg["quarantine_path"]))

    # 合格数据写入 DuckDB，返回写入行数
    loaded = load.load_to_duckdb(
        valid_export, resolve(cfg["duckdb_path"]), cfg["table_name"]
    )
    log.info("加载: DuckDB テーブル %s に %d 行を投入", cfg["table_name"], loaded)

    # ---------- 5. 质检报告 ----------
    reasons = load.reason_counts(quar_df)                     # 每种原因几条
    report = load.build_report(                                # 拼出报告文本
        len(raw), valid_df, quar_df, reasons, cfg["table_name"]
    )
    load.write_report(report, PROJECT_ROOT / "reports" / "quality_report.md")
    log.info("レポート出力完了")


def main() -> None:
    """命令行入口。"""
    parser = argparse.ArgumentParser(description="DE 数据接入・清洗・质检管道")
    # 定义可选参数 --config；不传就用默认配置文件
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG,
                        help="設定 JSON のパス")
    args = parser.parse_args()
    run(args.config)


# 直接运行本文件时才执行 main()；被别的文件 import 时不执行
if __name__ == "__main__":
    main()
