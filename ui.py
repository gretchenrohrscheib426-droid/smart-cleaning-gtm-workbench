"""GTM Workbench 共享页面框架、会话参数、轻量设计系统。"""
from __future__ import annotations
import streamlit as st
from core.config import DEFAULTS, AS_OF
from core.reporting import build_bundle
from core.validations import BusinessInputError
from core.verification import availability_summary
from core.insights import fmt_money, fmt_pct

BLUE = "#2563EB"
GREEN = "#059669"
RED = "#C2413B"
AMBER = "#B7791F"
INK = "#14243A"
SOFT = "#F5F7FB"


def theme() -> None:
    """轻量CSS，仅做全局排版，不依赖Streamlit私有class名。"""
    st.markdown("""<style>
        .block-container {max-width: 1420px; padding-top: 1.65rem; padding-bottom: 3rem;}
        h1, h2, h3 {letter-spacing: -.025em; color: #14243A;}
        h1 {font-weight: 720;}
        h3 {margin-top: .4rem;}
        a {color: #2563EB;}
        p, li {line-height: 1.6;}
        </style>""", unsafe_allow_html=True)


def init_state() -> None:
    if "gtm_params" not in st.session_state:
        st.session_state["gtm_params"] = dict(DEFAULTS)
    # Migration only: old sessions must not carry a product display mode.
    st.session_state.pop("gtm_mode", None)


def reset_all() -> None:
    st.session_state["gtm_params"] = dict(DEFAULTS)
    for k in DEFAULTS:
        st.session_state.pop(f"_gtmw_{k}", None)


def params() -> dict:
    init_state()
    return dict(st.session_state["gtm_params"])


def _persist(key: str) -> None:
    st.session_state["gtm_params"][key] = st.session_state[f"_gtmw_{key}"]


def field(key: str, label: str, *, percent: bool = False, minimum: float = 0.0,
          maximum: float | None = None, step: float | None = None,
          help: str | None = None, int_value: bool = False, container=None):
    """页面临时widget值写回唯一持久dict；切换页面不会丢失参数。"""
    init_state()
    widget_key = f"_gtmw_{key}"
    if widget_key not in st.session_state:
        st.session_state[widget_key] = st.session_state["gtm_params"].get(key, DEFAULTS[key])
    parent = container if container is not None else st
    value_min = int(minimum) if int_value else float(minimum)
    value_step = int(step or 1) if int_value else float(step if step is not None else (0.01 if percent else 10.0))
    args = dict(key=widget_key, min_value=value_min, step=value_step,
                format="%d" if int_value else "%.2f", on_change=_persist,
                args=(key,), help=help)
    if maximum is not None:
        args["max_value"] = int(maximum) if int_value else float(maximum)
    return parent.number_input(label, **args)


def sidebar(pages=None) -> None:
    init_state()
    with st.sidebar:
        st.markdown("### GTM · Poland")
        st.caption("智能清洁新品 / 定价与商业计划")
        if pages:
            st.markdown("### 业务导航")
            for page in pages:
                st.page_link(page, label=page.title)
        st.divider()
        st.markdown("### 参数管理")
        if st.button("恢复默认情景", use_container_width=True):
            reset_all()
            st.rerun()
        st.caption("恢复范围：所有教学参数；不覆盖竞品原始文件或历史导出。")
        st.divider()
        counts = availability_summary_from_bundle()
        st.caption(f"**数据状态** · {AS_OF}\n\n有效报价 {counts['valid']}/ {counts['total']} 款；历史/缺货 {counts['historic']}，待复核 {counts['pending']}。")
        st.caption("成本、供货价、预算、销量均为**教学情景假设**。")


def availability_summary_from_bundle() -> dict:
    from core.database import query_competitors
    from core.verification import enrich_competitors
    return availability_summary(enrich_competitors(query_competitors()))


def setup(title: str, subtitle: str = "", *, question: str = "") -> None:
    st.title(title)
    if subtitle:
        st.caption(subtitle)
    if question:
        st.markdown(f"**业务问题：** {question}")


def money(value: float | None, digits: int = 0) -> str:
    return "暂无有效数据" if value is None else f"{value:,.{digits}f} PLN"


def pct(value: float | None) -> str:
    return "不适用" if value is None else f"{value:.2%}"


def metric_card(label: str, value: str, meta: str, *, delta: str | None = None) -> None:
    with st.container(border=True):
        st.caption(meta)
        st.metric(label, value, delta=delta, delta_color="off")


def explanation(analysis: dict) -> None:
    labels = [("主要发现", "finding"), ("决策含义", "decision"), ("待核实事项", "verify")]
    for col, (label, key) in zip(st.columns(3, gap="small"), labels):
        with col:
            with st.container(border=True):
                st.markdown(f"**{label}**")
                st.write(analysis.get(key, "暂无结论"))


def render_chart(fig, *, height: int = 360) -> None:
    left_margin = max(24, fig.layout.margin.l or 0)
    fig.update_layout(template="plotly_white", height=height,
                      font=dict(family="Arial, Microsoft YaHei", color=INK, size=12),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=left_margin, r=25, t=52, b=32),
                      legend=dict(orientation="h", y=1.12, x=0))
    if any(trace.type == "pie" for trace in fig.data):
        fig.update_layout(height=max(height, 390), margin=dict(l=24, r=25, t=60, b=95),
                          legend=dict(orientation="h", y=-0.08, x=0))
    st.plotly_chart(fig, use_container_width=True, config={"displaylogo": False})


def info_boundary() -> None:
    st.caption("**数据边界：**公开报价为特定页面快照；成本、合同供货价、销量、促销费用及上市预算均为教学情景假设。结果不代表企业经营利润或销量预测。")


def explain_formulas() -> None:
    with st.expander("核算公式与术语", expanded=False):
        st.markdown("""
- 不含税收入 = 含税售价 ÷ (1 + VAT税率)。
- 毛利 = 不含税收入 − 产品成本；毛利率 = 毛利 ÷ 不含税收入。
- 直营单台贡献 = 品牌不含税收入 − 产品成本 − (不含税收入×平台费率) − 单台物流 − 单台变动推广费。
- 经销单台贡献 = 品牌供货不含税价 − 产品成本 − 品牌承担的物流 − 品牌单位渠道支持。
- 经销商初步价差 = 终端不含税收入 − 经销商采购价；它**不是经销商净利润**。
- 成本上限 = 不含税收入×(1−平台费率−目标贡献率)−物流−单台变动推广费用。
- 固定预算覆盖销量 = ceil(固定预算÷正的单台贡献)；贡献≤0且预算>0时无法覆盖。
- 预算后余额 = 情景销量×单台贡献−上市固定预算；**不是企业净利润**。
        """)


def validated_bundle() -> dict:
    try:
        return build_bundle(params())
    except (BusinessInputError, ValueError, ZeroDivisionError) as exc:
        st.error(f"当前输入组合不符合业务约束：{exc}")
        st.info("请在对应业务页面调整成本、VAT、费率或经销供货价，或恢复默认情景。")
        st.stop()
