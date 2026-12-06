"""报价独立复核层：保留旧竞品CSV和SQLite，不擅自改写价格。"""
from __future__ import annotations
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import date
from .config import DATA_DIR

REGISTER = DATA_DIR / "verification_register.csv"
VALID = "有效参照"
HISTORIC = "历史/缺货"
PENDING = "待复核"
ALL_STATUSES = (VALID, HISTORIC, PENDING)


def read_verifications(path: Path = REGISTER) -> pd.DataFrame:
    frame = pd.read_csv(path, encoding="utf-8-sig", dtype={"id": "string", "source_id": "string"})
    required = {"id", "source_id", "verification_status", "verified_on", "checked_reference_price", "verification_note", "source_url", "price_evidence", "stock_evidence", "comparability"}
    if not required.issubset(frame.columns):
        raise ValueError(f"核验登记字段缺失: {sorted(required-set(frame.columns))}")
    if frame["id"].duplicated().any() or not frame["verification_status"].isin(ALL_STATUSES).all():
        raise ValueError("核验记录有重复ID或未知状态")
    return frame.fillna("")


def enrich_competitors(raw: pd.DataFrame, checks: pd.DataFrame | None = None) -> pd.DataFrame:
    """左连接，保证原商品、价格、顺序均不丢失；没有核验记录一律视为待复核。"""
    base = raw.drop(columns=[c for c in ("verification_status", "verified_on", "verification_note", "checked_reference_price", "stock_evidence", "price_evidence", "comparability", "verification_source_url") if c in raw], errors="ignore")
    checks = read_verifications() if checks is None else checks
    keep = ["id", "verification_status", "verified_on", "checked_reference_price", "price_evidence", "stock_evidence", "comparability", "verification_note", "source_url"]
    small = checks[keep].rename(columns={"source_url": "verification_source_url"})
    out = base.merge(small, how="left", on="id", validate="many_to_one", sort=False)
    out["verification_status"] = out["verification_status"].fillna(PENDING)
    out["verified_on"] = out["verified_on"].fillna("")
    out["verification_note"] = out["verification_note"].fillna("尚未建立独立复核记录")
    # A status alone is insufficient: a quote must agree with its dated evidence.
    price = pd.to_numeric(out["reference_price"], errors="coerce")
    checked = pd.to_numeric(out["checked_reference_price"], errors="coerce")
    when = pd.to_datetime(out["verified_on"], errors="coerce")
    observed = pd.to_datetime(out["observed_on"], errors="coerce")
    today = pd.Timestamp(date.today())
    dated = when.notna() & observed.notna() & when.le(today) & observed.le(when) & (today - when).dt.days.le(30)
    evidence = (np.isfinite(price) & price.gt(0) & price.sub(checked).abs().le(.01)
                & out["source_url"].fillna("").str.startswith("https://")
                & out["verification_source_url"].fillna("").str.startswith("https://")
                & out["price_evidence"].fillna("").str.strip().ne("")
                & out["stock_evidence"].fillna("").str.strip().ne(""))
    # Explicit promotion expiry overrides the 30-day review interval.
    expiry = out["promotion_period"].fillna("").str.extract(r"至\s*(\d{4}-\d{2}-\d{2})", expand=False)
    expired = pd.to_datetime(expiry, errors="coerce").lt(today)
    invalid = out["verification_status"].eq(VALID) & (~dated | ~evidence | expired | out["currency"].ne("PLN"))
    out.loc[invalid, "verification_status"] = PENDING
    out.loc[invalid, "verification_note"] = out.loc[invalid, "verification_note"].fillna("") + "；自动检查：证据/日期/价格/币种不一致或已过复核期限，须重新核验"
    return out


def effective_sample(frame: pd.DataFrame) -> pd.DataFrame:
    """只用于报价描述统计：有效参照 + 有价格 + 同PLN币种；不推断可成交性。"""
    if "verification_status" not in frame:
        frame = enrich_competitors(frame)
    prices = pd.to_numeric(frame["reference_price"], errors="coerce")
    mask = (frame["verification_status"] == VALID) & (frame["currency"] == "PLN") & prices.gt(0) & np.isfinite(prices)
    return frame.loc[mask].copy()


def availability_summary(frame: pd.DataFrame) -> dict:
    if "verification_status" not in frame:
        frame = enrich_competitors(frame)
    counts = frame["verification_status"].value_counts()
    return {"total": len(frame), "valid": int(counts.get(VALID, 0)), "historic": int(counts.get(HISTORIC, 0)), "pending": int(counts.get(PENDING, 0))}


def validation_findings(frame: pd.DataFrame) -> list[str]:
    """无需模型API的规则质检，输出确定性问题清单。"""
    issues = []
    if frame["id"].duplicated().any():
        issues.append("商品ID重复")
    if frame["source_url"].isna().any() or not frame["source_url"].fillna("").str.startswith("https://").all():
        issues.append("部分商品缺少有效HTTPS来源")
    if frame["reference_price"].isna().any():
        issues.append("部分商品价格缺失")
    if (frame["verification_status"] != VALID).any():
        issues.append(f"有 {int((frame['verification_status'] != VALID).sum())} 款暂不计入有效报价样本")
    if (frame["currency"] != "PLN").any():
        issues.append("存在非PLN商品报价，不能直接合并统计")
    return issues
