"""
项目 CRUD 管理
"""
import json
from typing import Optional, List
from gamesight_ai.storage.repository import Repository
from gamesight_ai.storage.models import GameProject
from gamesight_ai.project.generator import generate_project_id


class ProjectManager:
    def __init__(self):
        self.repo = Repository()

    def create(self, name: str, aliases: list = None, company: str = "") -> GameProject:
        existing = self.repo.get_project_by_name(name)
        if existing:
            raise ValueError(f"项目 '{name}' 已存在")
        project_id = generate_project_id()
        return self.repo.create_project(project_id, name, aliases, company)

    def get(self, project_id: str) -> Optional[GameProject]:
        return self.repo.get_project(project_id)

    def get_by_name(self, name: str) -> Optional[GameProject]:
        return self.repo.get_project_by_name(name)

    def list_all(self) -> List[GameProject]:
        return self.repo.list_projects()

    def delete(self, project_id: str) -> bool:
        return self.repo.delete_project(project_id)

    def get_aliases(self, project_id: str) -> list:
        project = self.get(project_id)
        if project and project.aliases:
            return json.loads(project.aliases)
        return []