"""历史报告页面"""
import streamlit as st
from pathlib import Path

from gamesight_ai.project.manager import ProjectManager
from gamesight_ai.reporting.versioning import ReportVersionManager
from gamesight_ai.ui.components.report_viewer import render_report_preview


def render_history():
    st.title("📊 历史报告")

    project_mgr = ProjectManager()
    version_mgr = ReportVersionManager()

    projects = project_mgr.list_all()

    if not projects:
        st.info("暂无项目，请先创建项目并生成报告")
        return

    project_names = [p.name for p in projects]
    selected = st.selectbox("选择项目", project_names)

    if selected:
        project = project_mgr.get_by_name(selected)
        if project:
            reports = version_mgr.list_versions(project.id)

            if not reports:
                st.info(f"项目 '{selected}' 暂无历史报告")
                return

            st.caption(f"共 {len(reports)} 份报告")

            for report in reports:
                with st.expander(
                    f"📄 {report.version} - {report.created_at.strftime('%Y-%m-%d %H:%M') if report.created_at else '-'}"
                ):
                    st.caption(f"类型: {report.file_type} | 摘要: {report.summary or '无'}")

                    col1, col2 = st.columns(2)
                    with col1:
                        if Path(report.file_path).exists():
                            with open(report.file_path, "r", encoding="utf-8") as f:
                                st.download_button(
                                    label="📥 下载",
                                    data=f.read(),
                                    file_name=Path(report.file_path).name,
                                    mime="text/markdown",
                                    key=f"dl_{report.id}",
                                )
                    with col2:
                        if Path(report.file_path).exists() and st.button(
                            "👁️ 预览", key=f"preview_{report.id}"
                        ):
                            render_report_preview(report.file_path)