"""
报告版本管理
"""
import logging
from datetime import datetime, timedelta
from typing import List, Optional

from gamesight_ai.storage.repository import Repository
from gamesight_ai.storage.models import ReportRecord
from gamesight_ai.config import config

logger = logging.getLogger(__name__)


class ReportVersionManager:
    def __init__(self, repository: Optional[Repository] = None):
        self.repo = repository or Repository()

    def save_version(
        self,
        project_id: str,
        file_path: str,
        file_type: str = "md",
        summary: str = "",
    ) -> ReportRecord:
        version = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
        return self.repo.save_report(project_id, version, file_path, file_type, summary)

    def list_versions(self, project_id: str) -> List[ReportRecord]:
        return self.repo.list_reports(project_id)

    def get_latest(self, project_id: str) -> Optional[ReportRecord]:
        return self.repo.get_latest_report(project_id)

    def cleanup_old(self, project_id: str, retention_days: int = None):
        days = retention_days or config.REPORT_RETENTION_DAYS
        cutoff = datetime.utcnow() - timedelta(days=days)
        reports = self.repo.list_reports(project_id)
        for report in reports:
            if report.created_at < cutoff:
                logger.info(f"清理过期报告: {report.file_path}")