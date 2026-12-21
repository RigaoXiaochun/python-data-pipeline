# -*- coding: utf-8 -*-
"""加载层：合格数据落库、不合格数据隔离、产出质检报告。"""
import collections   # 内置计数器，用来统计每种原因出现几次
import duckdb        # 本地分析型数据库，负责把表写进 .duckdb 文件
import pandas as pd  # 表格处理


def save_csv(df: pd.DataFrame, path: str) -> None:
    """把 DataFrame 保存成 CSV 文件。"""
    # to_csv      写出 CSV
    # index=False 不把 pandas 自动生成的行号（0,1,2…）写进文件
    # encoding    UTF-8 编码，避免中文乱码
    df.to_csv(path, index=False, encoding="utf-8")


def load_to_duckdb(df: pd.DataFrame, db_path: str, table_name: str) -> int:
    """把合格数据写入 DuckDB 表（每次覆盖重建），返回写入行数。"""
    # 1. 连接数据库文件；文件不存在会自动新建
    con = duckdb.connect(db_path)

    # 2. 把 DataFrame 注册成临时视图 df_view，这样后面的 SQL 才能引用它
    con.register("df_view", df)

    # 3. 建表
    #    CREATE OR REPLACE = 有同名表就先删掉重建，保证重复跑不报"表已存在"、数据也不会叠加
    #    表结构和数据都直接取自 df_view
    con.execute(f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM df_view")

    # 4. 统计表里有几行
    #    fetchone() 取出第一行 → (7,) 这种元组；再 [0] 取出里面的 7
    row_count = con.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]

    # 5. 关闭连接，释放数据库文件
    con.close()

    return row_count


def reason_counts(quar_df: pd.DataFrame) -> dict:
    """统计隔离原因分布，返回形如 {"missing_fare_amount": 1, ...} 的字典。"""
    # Counter 是专门用于计数的字典：counter["x"] += 1 会自动累加
    counter = collections.Counter()

    # 防御性判断：隔离表为空、或者根本没有原因列时，无法统计，直接返回空字典
    # 不加这个判断，下面遍历空表会报错
    if quar_df.empty or "validation_reasons" not in quar_df.columns:
        return dict(counter)

    # 逐条遍历原因列；dropna() 把为空的行去掉
    for reasons in quar_df["validation_reasons"].dropna():
        # 一条记录可能带多个原因，形如 "a;b"，split(";") 拆成 ["a", "b"]
        for r in str(reasons).split(";"):
            if r:                 # 跳过拆分后可能出现的空字符串
                counter[r] += 1   # 该原因出现次数 +1

    # Counter 转成普通字典返回
    return dict(counter)


def build_report(raw_n: int, valid_df: pd.DataFrame, quar_df: pd.DataFrame,
                 reasons: dict, table_name: str) -> str:
    """生成 Markdown 格式的质检报告，返回整段文本。"""
    valid_n = len(valid_df)   # 合格行数
    quar_n = len(quar_df)     # 隔离行数

    # 合格率 = 合格数 / 输入总数 × 100，保留 1 位小数
    # 后面的 if raw_n else "0.0%" 是防除零：总数为 0 时不计算，直接给 0.0%
    rate = f"{(valid_n / raw_n * 100):.1f}%" if raw_n else "0.0%"

    # 报告开头：先一行行塞进列表，最后用换行拼成一整段
    lines = [
        "# データ品質レポート",
        "",
        f"- 入力件数: {raw_n}",
        f"- 合格件数: {valid_n}",
        f"- 隔離件数: {quar_n}",
        f"- 合格率: {rate}",
        f"- 出力テーブル: `{table_name}`",
        "",
        "## 隔離理由の内訳",
        "",
    ]

    if reasons:
        # 有隔离记录：生成一张 Markdown 表格
        lines.append("| 理由 | 件数 |")
        lines.append("| --- | --- |")
        # sorted(..., key=lambda x: -x[1])：按件数从多到少排
        #   x 是 (原因, 件数) 元组，x[1] 是件数，负号实现降序
        for reason, cnt in sorted(reasons.items(), key=lambda x: -x[1]):
            lines.append(f"| {reason} | {cnt} |")
    else:
        # 没有任何隔离记录时写一句说明
        lines.append("隔離されたレコードはありません。")

    lines.append("")
    # 用换行符把列表里每一行连成一整段文本
    return "\n".join(lines)


def write_report(text: str, path: str) -> None:
    """把报告文本写入文件。"""
    # "w" 表示覆盖写；with 保证文件用完自动关闭
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
