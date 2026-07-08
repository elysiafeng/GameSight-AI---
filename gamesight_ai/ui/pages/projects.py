"""项目管理页面"""
import streamlit as st
import pandas as pd

from gamesight_ai.project.manager import ProjectManager
from gamesight_ai.storage.repository import Repository


def render_projects():
    if "current_project_id" not in st.session_state:
        st.session_state.current_project_id = None
    if "report_path" not in st.session_state:
        st.session_state.report_path = None

    st.title("📋 项目管理")

    project_mgr = ProjectManager()
    repo = Repository()

    # 创建新项目
    with st.expander("➕ 创建新项目", expanded=False):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("游戏名称", key="proj_name")
        with col2:
            company = st.text_input("所属公司", key="proj_company")

        aliases_str = st.text_input("别名（逗号分隔）", key="proj_aliases", placeholder="例如：星铁, HSR")

        if st.button("创建", type="primary"):
            if name:
                try:
                    aliases = [a.strip() for a in aliases_str.split(",") if a.strip()] if aliases_str else []
                    project = project_mgr.create(name, aliases, company)
                    st.success(f"项目 '{name}' 创建成功！")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
            else:
                st.warning("请输入游戏名称")

    st.divider()

    # 项目列表
    projects = project_mgr.list_all()

    if not projects:
        st.info("暂无项目，请创建第一个游戏项目")
        return

    data = []
    for p in projects:
        comment_count = repo.count_raw_by_project(p.id)
        report_count = len(repo.list_reports(p.id))
        data.append({
            "项目 ID": p.id,
            "游戏名称": p.name,
            "公司": p.company,
            "评论数": comment_count,
            "报告数": report_count,
            "创建时间": p.created_at.strftime("%Y-%m-%d %H:%M") if p.created_at else "-",
        })

    df = pd.DataFrame(data)
    st.dataframe(df, use_container_width=True, hide_index=True)

    # 删除项目
    st.divider()
    st.subheader("🗑️ 删除项目")
    project_to_delete = st.selectbox(
        "选择要删除的项目",
        [p.name for p in projects],
        key="delete_project",
    )

    if st.button("删除项目", type="secondary"):
        project = project_mgr.get_by_name(project_to_delete)
        if project:
            if st.session_state.current_project_id == project.id:
                st.session_state.current_project_id = None
                st.session_state.report_path = None
            project_mgr.delete(project.id)
            st.success(f"项目 '{project_to_delete}' 已删除")
            st.rerun()