"""Streamlit 入口"""
import sys
import os

# 确保项目根目录在 Python 路径中
_project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

import streamlit as st

try:
    st.set_page_config(
        page_title="GameSight AI - 游戏舆情智能分析",
        page_icon="🎮",
        layout="wide",
        initial_sidebar_state="expanded",
    )
except Exception:
    pass

# 初始化 session state（任何页面渲染前必须就绪）
for key, default in [
    ("current_project_id", None),
    ("pipeline_running", False),
    ("pipeline_state", None),
    ("report_path", None),
]:
    if key not in st.session_state:
        st.session_state[key] = default

# 侧边栏导航
st.sidebar.title("🎮 GameSight AI")
st.sidebar.caption("游戏舆情智能分析平台")

page = st.sidebar.radio(
    "导航",
    ["🏠 开始分析", "📋 项目管理", "📊 历史报告"],
    label_visibility="collapsed",
)

# 路由到页面
if page == "🏠 开始分析":
    from gamesight_ai.ui.pages.home import render_home
    render_home()
elif page == "📋 项目管理":
    from gamesight_ai.ui.pages.projects import render_projects
    render_projects()
elif page == "📊 历史报告":
    from gamesight_ai.ui.pages.history import render_history
    render_history()