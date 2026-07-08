"""报告预览组件"""
import re
import base64
import streamlit as st
from pathlib import Path


def _resolve_image(md_content: str, report_dir: Path) -> str:
    """将 Markdown 中的本地图片引用转换为 base64 内嵌图片"""
    def replace_img(match):
        alt_text = match.group(1)
        img_path = match.group(2)
        full_path = (report_dir / img_path).resolve()
        if full_path.exists():
            ext = full_path.suffix.lower()
            mime_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif"}
            mime = mime_map.get(ext, "image/png")
            try:
                with open(full_path, "rb") as f:
                    b64 = base64.b64encode(f.read()).decode("utf-8")
                return f"![{alt_text}](data:{mime};base64,{b64})"
            except Exception:
                pass
        return match.group(0)  # 找不到图片就保持原样

    return re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", replace_img, md_content)


def render_report_preview(report_path: str):
    if not report_path or not Path(report_path).exists():
        st.warning("报告文件不存在")
        return

    report_path = Path(report_path)
    report_dir = report_path.parent

    with open(report_path, "r", encoding="utf-8") as f:
        content = f.read()

    content = _resolve_image(content, report_dir)

    with st.expander("📄 报告预览", expanded=True):
        st.markdown(content, unsafe_allow_html=True)