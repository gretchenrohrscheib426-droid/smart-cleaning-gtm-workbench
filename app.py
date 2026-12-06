"""统一入口：主页商业概况 + 六大模块路由 + 持久化会话状态。"""
from __future__ import annotations
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from ui import (theme, init_state, sidebar, setup, validated_bundle,
                money, metric_card, explanation, render_chart, info_boundary,
                BLUE, GREEN, RED)
from core.verification import effective_sample, enrich_competitors, availability_summary
from core.market import price_statistics
from core.insights import dashboard_insights, promotion_insight


def dashboard() -> None:
    bundle = validated_bundle()
    d, dealer = bundle["direct"], bundle["dealer"]
    market = enrich_competitors(pd.DataFrame(bundle["competitors"]))
    setup("波兰智能清洁新品 GTM 商业分析工作台",
          "市场竞争 · 产品定价 · 渠道收益 · 上市经营计划")
    st.caption("Smart Cleaning GTM Pricing & Business Planning Workbench")
    with st.expander("首页轻量筛选 · 品牌 / 型号 / 核验状态", expanded=False):
        a, c, z = st.columns(3)
        brand_selected = a.multiselect("品牌", sorted(market["brand"].unique()), default=sorted(market["brand"].unique()), key="home_brand")
        model_selected = c.multiselect("型号", sorted(market["model"].unique()), default=sorted(market["model"].unique()), key="home_model")
        status_selected = z.multiselect("报价核验状态", ["有效参照", "历史/缺货", "待复核"],
                                      default=["有效参照", "历史/缺货", "待复核"], key="home_status")
    market = market[market["brand"].isin(brand_selected) & market["model"].isin(model_selected) & market["verification_status"].isin(status_selected)]
    if market.empty:
        st.info("首页筛选结果为空；请在上方轻量筛选中放宽条件。")
        st.stop()
    active = effective_sample(market)
    stats = price_statistics(active["reference_price"])
    statuses = availability_summary(market)
    insights = dashboard_insights(bundle, market)

    st.caption(f"研究市场：波兰  ·  品类：扫拖机器人  ·  品牌：Narwal / Ecovacs / Roborock  ·  报价复核日期：{market['verified_on'].max()}  ·  有效 {statuses['valid']}/{statuses['total']} 款")

    st.markdown("### 四项核心指标")
    for col, args in zip(st.columns(4, gap="small"), [
        ("有效竞品数量", f"{stats['n']} / {statuses['total']} 款", "公开数据 · 独立核验"),
        ("有效样本价格中位数", money(stats["median"]), "公开数据 · 有效样本统计"),
        ("新品含税售价", money(d["gross_price"]), "情景假设 · 可调整"),
        ("直营单台贡献", money(d["contribution"]), "模型计算 · 当前参数"),
    ]):
        with col:
            metric_card(*args)

    st.markdown("### 竞争定位与候选定价")
    left = st.container()
    right = st.expander("样本说明与品牌核验分布", expanded=True)
    with left:
        plot = market.sort_values("reference_price").copy()
        plot["display"] = plot["brand"] + " · " + plot["model"]
        palette = {"有效参照": GREEN, "历史/缺货": "#94A3B8", "待复核": "#D6A34E"}
        fig = go.Figure()
        for status, frame in plot.groupby("verification_status", sort=False):
            fig.add_trace(go.Bar(x=frame["reference_price"], y=frame["display"], orientation="h",
                                 name=status, marker_color=palette.get(status, "#8FA0B4"),
                                 customdata=frame[["source_id", "observed_on", "availability"]].to_numpy(),
                                 hovertemplate="%{y}<br>参考报价：%{x:,.0f} PLN<br>来源：%{customdata[0]}<br>检索日：%{customdata[1]}<br>旧商品状态：%{customdata[2]}<extra></extra>"))
        for label, price in (("低价", bundle["settings"]["low_price"]), ("中间", bundle["settings"]["mid_price"]), ("高价", bundle["settings"]["high_price"])):
            fig.add_vline(x=price, line_dash="dot", line_color=BLUE, opacity=0.55)
        fig.add_vline(x=d["gross_price"], line_dash="dash", line_color=RED,
                      annotation_text="当前新品价", annotation_position="top right")
        fig.update_layout(title="样本报价与新品假设售价 · PLN", barmode="group", xaxis_title="页面参考报价（PLN）", yaxis_title="", margin=dict(l=190,r=25,t=60,b=25))
        render_chart(fig, height=385)
    with right:
        st.markdown("**样本解释**")
        st.write(insights["market"]["finding"])
        st.caption(f"虚线：当前新品 {money(d['gross_price'])}；候选低 / 中 / 高档 {money(bundle['settings']['low_price'])}、{money(bundle['settings']['mid_price'])}、{money(bundle['settings']['high_price'])}。不同配置不完全可比。")
        by_brand = market.groupby(["brand", "verification_status"]).size().reset_index(name="数量")
        st.dataframe(by_brand.rename(columns={"brand": "品牌", "verification_status": "复核类别"}),
                     hide_index=True, use_container_width=True)
        st.page_link("pages/1_市场竞品研究.py", label="查看来源、配置与核验详情", icon="🔎")

    st.caption("报价仅描述采样页面；不同配置与促销条件不完全可比，不代表波兰整体市场均价。")
    st.markdown("### 定价、促销与渠道收益")
    before, reduced = bundle["scenarios"][0], bundle["scenarios"][1]
    promo = promotion_insight(before, reduced, int(bundle["settings"]["scenario_units"]))
    l, r = st.columns([1.1, 1], gap="large")
    with l:
        fig = go.Figure(go.Bar(x=["基准直营", "降价10%", "经销供货"],
                               y=[d["contribution"], reduced["单台贡献"], dealer["brand_contribution"]],
                               marker_color=[GREEN, "#D6A34E", BLUE],
                               text=[f"{x:,.0f}" for x in (d["contribution"], reduced["单台贡献"], dealer["brand_contribution"])],
                               textposition="outside"))
        fig.add_hline(y=0, line_color=RED, line_dash="dot")
        fig.update_layout(title="品牌单台贡献对照 · 教学情景", yaxis_title="PLN/台", showlegend=False)
        render_chart(fig, height=320)
    with r:
        st.markdown("**典型促销测算**")
        st.write(promo["finding"])
        st.write(promo["decision"])
        cover = bundle["coverage_units"]
        st.write("固定上市预算覆盖门槛：" + ("无法覆盖" if cover is None else f"{cover:,} 台") + f"（指定预算 {money(bundle['budget_total'])}）。")
        st.caption("经销品牌收入采用供货净价，与直营零售价不同；预算覆盖门槛不等于企业整体盈亏平衡。")

    st.markdown("### 商业判断")
    explanation(insights)
    st.markdown("### 五步业务分析路径")
    for col, path, text in zip(st.columns(5), [
            "pages/1_市场竞品研究.py", "pages/2_新品定价分析.py", "pages/3_渠道价值链.py",
            "pages/5_Business_Plan.py", "pages/6_报告导出.py"],
            ["① 市场研究", "② 新品定价", "③ 渠道分析", "④ Business Plan", "⑤ 报告导出"]):
        with col:
            st.page_link(path, label=text, use_container_width=False)
    with st.expander("研究方法与可复现自动化流程", expanded=False):
        st.markdown("**公开来源 → AI 辅助资料整理（方法支持） → CSV结构化 → 人工价格/库存复核 → Python 规则与财务计算 → Excel/Markdown报告**。本项目已实现离线字段校验、核验登记、确定性规则摘要与一键导出；不宣称已接入在线LLM、自动抓取或企业内部数据。")
        st.caption("技术：Python / SQLite / SQL / Pandas / NumPy / Streamlit / Plotly / OpenPyXL / Pytest。")
    info_boundary()


st.set_page_config(page_title="波兰智能清洁 GTM | 商业分析", page_icon="📈", layout="wide", initial_sidebar_state="expanded")
init_state()
theme()
business_pages = [st.Page(dashboard, title="商业分析总览", icon="📊", default=True),
                         st.Page("pages/1_市场竞品研究.py", title="市场竞品研究", icon="🔎"),
                         st.Page("pages/2_新品定价分析.py", title="新品定价分析", icon="🏷️"),
                         st.Page("pages/3_渠道价值链.py", title="渠道价值链", icon="📦"),
                         st.Page("pages/4_促销敏感性.py", title="促销敏感性", icon="📉"),
                         st.Page("pages/5_Business_Plan.py", title="Business Plan", icon="📋"),
                         st.Page("pages/6_报告导出.py", title="报告与导出", icon="📤"),
                     ]
nav = st.navigation({"业务导航": business_pages}, position="hidden")
sidebar(business_pages)
nav.run()
