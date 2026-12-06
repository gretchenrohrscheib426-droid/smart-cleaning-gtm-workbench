"""无Streamlit包环境：构造完整的UI替身，逐页运行完整工作台并验证旧会话迁移以捕获业务逻辑错误。
注意：不会模拟浏览器渲染，测试报告必须区分。
"""
from __future__ import annotations
import runpy
import sys
import types
from pathlib import Path
from unittest.mock import MagicMock
import pytest

ROOT = Path(__file__).parents[1]


def make_mock_streamlit(legacy_mode=None):
    mock = types.ModuleType("streamlit")
    mock.session_state = {} if legacy_mode is None else {"gtm_mode": legacy_mode}
    mock.sidebar = MagicMock(name="sidebar")
    mock.column_config = MagicMock(name="column_config")
    mock._download_names = []
    def multiselect(label, options, default=None, **kwargs):
        return list(default if default is not None else options)
    def number_input(label, **kwargs):
        key = kwargs["key"]
        return mock.session_state[key]
    def columns(spec, **kwargs):
        n = spec if isinstance(spec, int) else len(spec)
        result = []
        for i in range(n):
            col = MagicMock(name=f"col_{i}")
            col.multiselect.side_effect = multiselect
            col.number_input.side_effect = number_input
            col.slider.side_effect = lambda *args, **kw: kw.get("value", 0)
            result.append(col)
        return result
    def stop(*args, **kwargs):
        raise AssertionError("页面逻辑触发了st.stop：模型无效或用户输入未处理")
    class Page:
        def __init__(self, source, **kw):
            self.source = source
            self.title = kw.get("title", "")
        def run(self):
            if callable(self.source):
                return self.source()
            return runpy.run_path(str(ROOT / self.source), run_name="__main__")
    mock.Page = Page
    mock.navigation = lambda groups, **kw: types.SimpleNamespace(run=lambda: next(iter(groups.values()))[0].run())
    mock.columns = columns
    mock.multiselect = multiselect
    mock.number_input = number_input
    mock.radio = MagicMock(name="radio")
    mock.slider = lambda *a, **kw: kw.get("value", 0)
    mock.button = lambda *a, **kw: False
    mock.container = lambda *a, **kw: MagicMock(name="container")
    mock.expander = lambda *a, **kw: MagicMock(name="expander")
    mock.download_button = lambda *a, **kw: mock._download_names.append(kw.get("file_name"))
    mock.stop = stop
    for name in ("set_page_config", "title", "caption", "markdown", "metric", "dataframe", "plotly_chart",
                 "success", "info", "warning", "error", "write", "divider", "pyplot", "header", "page_link", "rerun"):
        setattr(mock, name, MagicMock(name=name))
    return mock


@pytest.mark.parametrize("legacy_mode", [None, "HR 展示", "完整分析", "unknown"])
def test_all_pages_render_full_workbench_with_legacy_sessions(monkeypatch, legacy_mode):
    st = make_mock_streamlit(legacy_mode)
    monkeypatch.setitem(sys.modules, "streamlit", st)
    monkeypatch.delitem(sys.modules, "ui", raising=False)
    paths = [ROOT / "app.py"] + sorted((ROOT / "pages").glob("*.py"))
    assert len(paths) == 7
    for path in paths:
        runpy.run_path(str(path), run_name="__main__")
    assert "gtm_mode" not in st.session_state
    st.radio.assert_not_called()
    assert st.plotly_chart.call_count == 13
    assert all(f"_gtmw_{key}" in st.session_state for key in __import__("core.config", fromlist=["DEFAULTS"]).DEFAULTS)
    for method in (st.markdown, st.caption, st.info, st.write):
        text = str(method.call_args_list)
        assert all(word not in text for word in ("工作台模式", "HR 展示", "完整分析"))
    assert len(st._download_names) == 2
    assert st.page_link.call_count >= 5


def test_state_defaults_reset_and_reopen_across_pages(monkeypatch):
    mock = make_mock_streamlit()
    monkeypatch.setitem(sys.modules, "streamlit", mock)
    monkeypatch.delitem(sys.modules, "ui", raising=False)
    import ui
    ui.init_state()
    assert ui.params()["retail_gross"] == 2460
    mock.session_state["gtm_params"]["retail_gross"] = 3100
    mock.session_state.pop("_gtmw_retail_gross", None)
    assert ui.field("retail_gross", "测试价格", minimum=1) == 3100
    ui.reset_all()
    assert ui.params()["retail_gross"] == 2460
    assert "_gtmw_retail_gross" not in mock.session_state
