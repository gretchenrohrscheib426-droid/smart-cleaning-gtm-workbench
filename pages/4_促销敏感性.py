"""促销、产品成本与补量门槛，始终从原情景模块计算。"""
from __future__ import annotations
from dataclasses import replace
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from core.calculations import direct_result
from core.reporting import make_direct
from core.insights import promotion_insight
from ui import (setup, params, field, money, pct, metric_card, explanation,
                render_chart, validated_bundle, info_boundary, explain_formulas, GREEN, BLUE, RED)

setup("04 · 促销与敏感性分析", "折扣侵蚀单台贡献 · 成本压力 · 保持总贡献的补量门槛",
      question="降价是否值得？需要多少新增订单才能补回被压缩的单台贡献？")
with st.expander("促销、费用变化与假设销量", expanded=True):
    c1, c2, c3 = st.columns(3)
    with c1:
        field("scenario_discount", "自定义折扣率（0.10=10%）", percent=True, maximum=1, step=.05)
        field("scenario_units", "基准测算销量（台）", int_value=True, maximum=1000000, step=10)
    with c2:
        field("scenario_cost_rise", "自定义产品成本上涨率", percent=True, maximum=1, step=.05)
        field("scenario_platform_delta", "平台费率变化（绝对百分点）", minimum=-1, maximum=1, percent=True, step=.01)
    with c3:
        field("scenario_promo_delta", "单台推广费用变化 PLN", minimum=-10000, maximum=10000, step=10)
    st.caption("固定降价10%和固定成本涨10%的基准情景始终存在；上述输入用于第四组自定义综合情景。")

b = validated_bundle()
p = b["settings"]
case = b["scenarios"]
base, reduced = case[0], case[1]
for col, row in zip(st.columns(4), [
    ("基准单台贡献", money(base["单台贡献"]), "情景计算"),
    ("降价10%单台贡献", money(reduced["单台贡献"]), "情景计算"),
    ("降价后贡献率", pct(reduced["贡献率"]), "不含税收入作分母"),
    ("维持基准总贡献需销量", "无法维持" if reduced["维持基准总贡献最低销量"] is None else f"{reduced['维持基准总贡献最低销量']:,} 台", "计算门槛 · 非预测")
]):
    with col:
        metric_card(*row)

st.markdown("### 单台与总贡献：四种情景")
df = pd.DataFrame(case)
a, c = st.columns(2, gap="large")
with a:
    fig = go.Figure(go.Bar(x=df["情景"], y=df["单台贡献"], text=df["单台贡献"], texttemplate="%{text:,.0f}",
                            marker_color=[GREEN, "#C68E42", "#94A3B8", BLUE]))
    fig.add_hline(y=0, line_dash="dot", line_color=RED)
    fig.update_layout(title="各情景的品牌单台贡献", yaxis_title="PLN/台", showlegend=False)
    render_chart(fig, height=360)
with c:
    fig2 = go.Figure(go.Bar(x=df["情景"], y=df["总贡献"], text=df["总贡献"], texttemplate="%{text:,.0f}",
                             marker_color=[GREEN, "#C68E42", "#94A3B8", BLUE]))
    fig2.add_hline(y=b["budget_total"], line_dash="dash", line_color=RED, annotation_text="固定上市预算")
    fig2.update_layout(title=f"固定销量 {p['scenario_units']:,} 台下的测算总贡献", yaxis_title="PLN", showlegend=False)
    render_chart(fig2, height=360)

st.markdown("### 折扣曲线：什么时候单台贡献转负？")
inp = make_direct(p)
discounts = np.linspace(0, 1, 41)
results = [direct_result(replace(inp, gross_price=inp.gross_price*(1-float(rate))),
                         allow_zero_gross=bool(rate >= 1-1e-9))["contribution"] for rate in discounts]
fig3 = go.Figure(go.Scatter(x=discounts*100, y=results, line=dict(color=BLUE, width=3), mode="lines", name="直营单台贡献"))
fig3.add_hline(y=0, line_dash="dot", line_color=RED)
fig3.add_vline(x=10, line_dash="dash", line_color="#C68E42", annotation_text="固定降价10%")
fig3.update_layout(title="其它成本与费率不变时：折扣率 vs 单台贡献", xaxis_title="折扣率（%）", yaxis_title="PLN/台", showlegend=False)
render_chart(fig3, height=315)
st.dataframe(df, hide_index=True, use_container_width=True)

if any(x["单台贡献"] <= 0 for x in case):
    st.warning("有情景的单台贡献≤0，当前固定预算将显示『无法覆盖』，不能用除零或负贡献做销量补偿推算。")
st.markdown("### 商业解释")
explanation(promotion_insight(base, reduced, int(p["scenario_units"])))
info_boundary()
explain_formulas()
