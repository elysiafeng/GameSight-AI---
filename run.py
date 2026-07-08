"""GameSight AI 启动入口"""
import sys
import os
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

if __name__ == "__main__":
    project_root = os.path.dirname(os.path.abspath(__file__))
    os.chdir(project_root)
    
    current_pythonpath = os.environ.get("PYTHONPATH", "")
    if current_pythonpath:
        os.environ["PYTHONPATH"] = f"{project_root}{os.pathsep}{current_pythonpath}"
    else:
        os.environ["PYTHONPATH"] = project_root
    
    sys.path.insert(0, project_root)

    import streamlit.web.cli as stcli

    app_path = os.path.join(project_root, "gamesight_ai", "ui", "app.py")
    sys.argv = ["streamlit", "run", app_path, "--server.port=8501"]
    stcli.main()