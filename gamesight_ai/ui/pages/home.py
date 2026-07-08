"""主分析页面"""
import threading
import time
import streamlit as st
from datetime import datetime, timedelta

from gamesight_ai.project.manager import ProjectManager
from gamesight_ai.core.pipeline import Pipeline
from gamesight_ai.core.pipeline_state import PipelineStage, PipelineState
from gamesight_ai.ui.components.progress_bar import render_pipeline_progress
from gamesight_ai.ui.components.report_viewer import render_report_preview

_shared_state_lock = threading.Lock()
_shared_pipeline_state = None


def _update_shared_state(state):
    global _shared_pipeline_state
    with _shared_state_lock:
        _shared_pipeline_state = state


def _get_shared_state():
    with _shared_state_lock:
        return _shared_pipeline_state


def render_home():
    if "current_project_id" not in st.session_state:
        st.session_state.current_project_id = None
    if "pipeline_running" not in st.session_state:
        st.session_state.pipeline_running = False
    if "pipeline_state" not in st.session_state:
        st.session_state.pipeline_state = None
    if "report_path" not in st.session_state:
        st.session_state.report_path = None

    st.title("🎮 游戏舆情分析")
    st.caption("输入游戏名称，自动采集多源评论并生成深度分析报告")

    project_mgr = ProjectManager()

    col1, col2 = st.columns([2, 1])

    with col1:
        projects = project_mgr.list_all()
        project_names = ["新建项目..."] + [p.name for p in projects]

        selected = st.selectbox("选择项目", project_names)

        if selected == "新建项目...":
            with st.expander("📝 创建新项目", expanded=True):
                game_name = st.text_input("游戏名称", placeholder="例如：崩坏：星穹铁道")
                col_a, col_b = st.columns(2)
                with col_a:
                    company = st.text_input("所属公司", placeholder="例如：米哈游")
                with col_b:
                    aliases_str = st.text_input("别名（逗号分隔）", placeholder="例如：星铁, HSR")

                if st.button("创建项目", type="primary", use_container_width=True):
                    if game_name:
                        try:
                            aliases = [a.strip() for a in aliases_str.split(",") if a.strip()] if aliases_str else []
                            project = project_mgr.create(game_name, aliases, company)
                            st.session_state.current_project_id = project.id
                            st.success(f"项目 '{game_name}' 创建成功！")
                            st.rerun()
                        except ValueError as e:
                            st.error(str(e))
                    else:
                        st.warning("请输入游戏名称")
        else:
            project = project_mgr.get_by_name(selected)
            if project:
                st.session_state.current_project_id = project.id
                st.success(f"当前项目: {project.name} (ID: {project.id})")

    with col2:
        if st.session_state.get("current_project_id"):
            project = project_mgr.get(st.session_state.current_project_id)
            if project:
                st.metric("项目 ID", project.id)
                st.metric("创建时间", project.created_at.strftime("%Y-%m-%d") if project.created_at else "-")

    if st.session_state.get("current_project_id"):
        st.divider()
        st.subheader("⚙️ 分析配置")

        project = project_mgr.get(st.session_state.current_project_id)
        game_name = project.name if project else ""

        col_a, col_b, col_c = st.columns(3)
        with col_a:
            count = st.slider("采集数量", 100, 2000, 500, 100, help="每个渠道的最大评论数")
        with col_b:
            time_option = st.selectbox("时间范围", ["最近7天", "最近30天", "最近90天", "不限"])
        with col_c:
            sort_order = st.selectbox("排序方式", ["最新", "最热"])

        st.caption("数据渠道")
        ch_col1, ch_col2, ch_col3 = st.columns(3)
        with ch_col1:
            enable_taptap = st.checkbox("TapTap", value=True)
        with ch_col2:
            enable_bilibili = st.checkbox("Bilibili", value=True)
        with ch_col3:
            enable_nga = st.checkbox("NGA", value=True)

        if time_option == "最近7天":
            time_range = (datetime.utcnow() - timedelta(days=7), datetime.utcnow())
        elif time_option == "最近30天":
            time_range = (datetime.utcnow() - timedelta(days=30), datetime.utcnow())
        elif time_option == "最近90天":
            time_range = (datetime.utcnow() - timedelta(days=90), datetime.utcnow())
        else:
            time_range = None

        sort_map = {"最新": "newest", "最热": "hottest"}
        enabled_channels = []
        if enable_taptap:
            enabled_channels.append("taptap")
        if enable_bilibili:
            enabled_channels.append("bilibili")
        if enable_nga:
            enabled_channels.append("nga")

        if st.button("🚀 开始分析", type="primary", use_container_width=True, disabled=st.session_state.get("pipeline_running", False)):
            if not enabled_channels:
                st.warning("请至少选择一个数据渠道")
            else:
                initial_state = PipelineState(stage=PipelineStage.IDLE, progress=0.0, message="准备中...")
                _update_shared_state(initial_state)
                st.session_state.pipeline_running = True
                st.session_state.report_path = None
                st.session_state.show_preview = False

                # 线程启动前捕获局部变量，避免在线程中访问 st.session_state（非线程安全）
                current_pid = st.session_state.current_project_id

                def run_pipeline():
                    pipeline = Pipeline()

                    def callback(state: PipelineState):
                        _update_shared_state(state)

                    try:
                        report_path = pipeline.run(
                            project_id=current_pid,
                            game_name=game_name,
                            enabled_channels=enabled_channels,
                            count=count,
                            time_range=time_range,
                            sort_order=sort_map.get(sort_order, "newest"),
                            callback=callback,
                        )
                        _update_shared_state(PipelineState(stage=PipelineStage.DONE, progress=1.0, message="报告生成完成！"))
                        # 通过共享状态传递结果，主线程轮询时写入 st.session_state
                        st.session_state.report_path = report_path
                    except Exception as e:
                        error_state = PipelineState(
                            stage=PipelineStage.FAILED,
                            progress=0.0,
                            message=f"分析失败: {str(e)}",
                            error=str(e),
                        )
                        _update_shared_state(error_state)
                    finally:
                        st.session_state.pipeline_running = False

                thread = threading.Thread(target=run_pipeline, daemon=True)
                thread.start()
                st.rerun()

        if st.session_state.get("pipeline_running") or st.session_state.get("pipeline_state"):
            shared_state = _get_shared_state()
            if shared_state:
                st.session_state.pipeline_state = shared_state

            st.divider()
            st.subheader("📊 分析进度")
            render_pipeline_progress(st.session_state.get("pipeline_state"))

            if st.session_state.get("pipeline_running"):
                status_text = st.empty()
                status_text.info("正在分析中，请稍候...")
                st.session_state._refresh_counter = st.session_state.get("_refresh_counter", 0) + 1
                time.sleep(2)
                st.rerun()

        if st.session_state.get("report_path") and not st.session_state.get("pipeline_running"):
            st.divider()
            st.subheader("📄 分析报告")

            col_dl, col_preview = st.columns(2)
            with col_dl:
                with open(st.session_state.report_path, "r", encoding="utf-8") as f:
                    st.download_button(
                        label="📥 下载报告 (Markdown)",
                        data=f.read(),
                        file_name=f"{game_name}_舆情分析报告.md",
                        mime="text/markdown",
                        use_container_width=True,
                    )
            with col_preview:
                if st.button("👁️ 预览报告", use_container_width=True):
                    st.session_state.show_preview = True

            if st.session_state.get("show_preview"):
                render_report_preview(st.session_state.report_path)
    else:
        st.info("👈 请先创建或选择一个游戏项目")