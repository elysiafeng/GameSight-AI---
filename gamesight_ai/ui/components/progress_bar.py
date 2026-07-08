"""Pipeline 进度条组件"""
import streamlit as st
from gamesight_ai.core.pipeline_state import PipelineStage, PipelineState


def render_pipeline_progress(state: PipelineState):
    if state is None:
        return

    stages = [
        (PipelineStage.CRAWLING, "数据采集"),
        (PipelineStage.PROCESSING, "文本处理"),
        (PipelineStage.ANALYZING, "AI 分析"),
        (PipelineStage.GENERATING, "报告生成"),
    ]

    total_stages = len(stages)
    current_idx = 0

    # 确定当前阶段
    for i, (stage, _) in enumerate(stages):
        if state.stage == stage:
            current_idx = i
            break
        elif state.stage == PipelineStage.DONE:
            current_idx = total_stages
            break
        elif state.stage == PipelineStage.FAILED:
            current_idx = -1
            break

    cols = st.columns(total_stages)
    for i, (stage, label) in enumerate(stages):
        with cols[i]:
            if state.stage == PipelineStage.FAILED and i == current_idx:
                st.error(f"❌ {label}")
            elif i < current_idx:
                st.success(f"✅ {label}")
            elif i == current_idx and state.stage != PipelineStage.DONE:
                st.info(f"🔄 {label}")
            elif state.stage == PipelineStage.DONE:
                st.success(f"✅ {label}")
            else:
                st.caption(f"⏳ {label}")

    # 进度条
    progress = state.progress if state.stage != PipelineStage.FAILED else 0.0
    st.progress(progress)

    # 状态消息
    if state.error:
        st.error(f"错误: {state.error}")
    elif state.message:
        st.info(state.message)