"""竞品来源、报价核验与候选定价位置。"""
from __future__ import annotations
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from core.database import query_competitors, read_sources
from core.verification import enrich_competitors, effective_sample, availability_summary, ALL_STATUSES, validation_findings
from core.market import price_statistics
from core.insights import market_insight
from ui import setup, params, money, metric_card, explanation, render_chart, info_boundary, BLUE, GREEN

setup("01 · 波兰市场与竞品研究", "公开报价观察 · 配置差异 · 独立复核登记",
      question="六款竞品如何定位？哪些报价可用于描述当前价格区间？")
full = enrich_competitors(query_competitors())
if full.empty:
    st.warning("尚无竞品数据，请检查 data/competitors.csv。")
    st.stop()

with st.container(border=True):
    st.markdown("**筛选公开报价**")
    a, b, c = st.columns(3)
    brands = a.multiselect("品牌", sorted(full["brand"].unique()), default=sorted(full["brand"].unique()))
    tiers = b.multiselect("配置等级", sorted(full["tier"].unique()), default=sorted(full["tier"].unique()))
    statuses = c.multiselect("核验状态", list(ALL_STATUSES), default=list(ALL_STATUSES))
    models = st.multiselect("产品型号", sorted(full["model"].unique()), default=sorted(full["model"].unique()))
    df = full[full["brand"].isin(brands) & full["tier"].isin(tiers) &
              full["verification_status"].isin(statuses) & full["model"].isin(models)].copy()

if df.empty:
    st.info("当前筛选无匹配商品，请放宽条件。")
    st.stop()

valid = effective_sample(df)
stat = price_statistics(valid["reference_price"])
counts = availability_summary(df)
for col, metric in zip(st.columns(4), [
    ("全部报价记录", f"{counts['total']} 款", "公开数据"),
    ("有效参照", f"{counts['valid']} 款", "已独立复核"),
    ("有效样本中位价", money(stat["median"]), "统计 · 仅有效样本"),
    ("缺货与待复核", f"{counts['historic'] + counts['pending']} 款", "不计入有效中位数")
]):
    with col:
        metric_card(*metric)

st.markdown("### 价格位置与配置分层")
plot = df.sort_values("reference_price").copy()
plot["name"] = plot["brand"] + " · " + plot["model"]
fig = go.Figure()
for status, part in plot.groupby("verification_status"):
    color = {"有效参照": GREEN, "历史/缺货": "#94A3B8", "待复核": "#D6A34E"}.get(status, BLUE)
    fig.add_trace(go.Bar(y=part["name"], x=part["reference_price"], orientation="h",
                         name=status, marker_color=color,
                         customdata=part[["tier", "source_id", "observed_on"]].to_numpy(),
                         hovertemplate="%{y}<br>%{x:,.0f} PLN<br>档次：%{customdata[0]}<br>来源ID：%{customdata[1]}<br>原始检索：%{customdata[2]}<extra></extra>"))
fig.add_vline(x=params()["retail_gross"], line_color="#C2413B", line_dash="dash",
              annotation_text="新品假设价", annotation_position="top")
fig.update_layout(title="商品报价截面 · 灰色和琥珀色不计入有效统计", xaxis_title="公开页面报价（PLN）", yaxis_title="",
                  margin=dict(l=200, r=30, t=60, b=24))
render_chart(fig, height=390)

st.markdown("### 型号、功能与报价来源")
display = df[["brand", "model", "core_features", "tier", "full_station", "reference_price", "listed_price", "promo_price",
              "availability", "verification_status", "stock_evidence", "comparability", "observed_on", "verified_on",
              "promotion_period", "source_url", "verification_note"]].rename(columns={
    "brand": "品牌", "model": "型号", "core_features": "核心配置", "tier": "定位档次", "full_station": "全功能基站",
    "reference_price": "参考价 PLN", "listed_price": "挂牌价 PLN", "promo_price": "促销价 PLN", "availability": "原商品状态",
    "verification_status": "核验状态", "stock_evidence": "库存证据", "comparability": "可比性提示",
    "observed_on": "原始检索日", "verified_on": "独立复核日", "promotion_period": "促销期限",
    "source_url": "可点击来源", "verification_note": "核验备注"})
st.dataframe(display, hide_index=True, use_container_width=True, column_config={
    "可点击来源": st.column_config.LinkColumn("商品来源", display_text="打开来源"),
    "参考价 PLN": st.column_config.NumberColumn("参考价 PLN", format="%.0f"),
    "挂牌价 PLN": st.column_config.NumberColumn("挂牌价 PLN", format="%.0f"),
    "促销价 PLN": st.column_config.NumberColumn("促销价 PLN", format="%.0f"),
})
st.caption("参考价列与原始记录保持一致；核验状态存放在独立 verification_register.csv，原始 CSV 及 SQLite 均未被直接覆盖。")

st.markdown("### 市场研究判断")
explanation(market_insight(df, params()["retail_gross"]))
with st.expander("完整来源登记簿 · 含税率和产品配置的来源", expanded=False):
    sources = read_sources()
    st.dataframe(sources, hide_index=True, use_container_width=True,
                 column_config={"source_url": st.column_config.LinkColumn("来源网址", display_text="打开")})
with st.expander("自动字段与报价质量检查", expanded=False):
    issues = validation_findings(full)
    for issue in issues:
        st.write("- " + issue)
    if not issues:
        st.success("当前字段与报价规则检查未发现问题。")
    st.caption("有效报价须与登记价格一致、证据齐全、同币种，复核不超过30天且未过已知活动期限；原始价格始终保留。")
with st.expander("核验口径与研究限制", expanded=True):
    st.markdown("""
- **有效参照**：页面当前显示报价、可用购买入口或在售证据；不是最终付款价格的保证。
- **历史/缺货**：仍保留原价和来源，但不纳入当前有效价中位数。
- **待复核**：同一页面存在互相冲突的库存信息，或缺少足够证据。
- 商品档次、配件、售后条件和时间窗不同，不能宣称六款完全同质。即使有效价格也不代表整个波兰市场。
- 数据有复核日期，网站变化后不会自动更新；需要人工再次核验。
    """)
info_boundary()
