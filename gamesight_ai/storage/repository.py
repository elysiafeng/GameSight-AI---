"""
数据访问层
"""
import json
from datetime import datetime
from typing import Optional, List
from sqlalchemy import func, and_

from .database import get_session
from .models import GameProject, RawComment, ProcessedComment, CrawlTask, ReportRecord


class Repository:
    # ── GameProject ──

    @staticmethod
    def create_project(project_id: str, name: str, aliases: list = None, company: str = "") -> GameProject:
        with get_session() as session:
            project = GameProject(
                id=project_id,
                name=name,
                aliases=json.dumps(aliases or [], ensure_ascii=False),
                company=company,
            )
            session.add(project)
            session.flush()
            return project

    @staticmethod
    def get_project(project_id: str) -> Optional[GameProject]:
        with get_session() as session:
            return session.query(GameProject).filter_by(id=project_id).first()

    @staticmethod
    def get_project_by_name(name: str) -> Optional[GameProject]:
        with get_session() as session:
            return session.query(GameProject).filter_by(name=name).first()

    @staticmethod
    def list_projects() -> List[GameProject]:
        with get_session() as session:
            return session.query(GameProject).order_by(GameProject.created_at.desc()).all()

    @staticmethod
    def delete_project(project_id: str) -> bool:
        with get_session() as session:
            project = session.query(GameProject).filter_by(id=project_id).first()
            if project:
                session.delete(project)
                return True
            return False

    # ── RawComment ──

    @staticmethod
    def save_raw_comments(comments: List[dict]) -> int:
        with get_session() as session:
            records = [RawComment(**c) for c in comments]
            session.add_all(records)
            session.flush()
            return len(records)

    @staticmethod
    def get_raw_by_project(project_id: str, source: str = None, limit: int = None) -> List[RawComment]:
        with get_session() as session:
            q = session.query(RawComment).filter_by(project_id=project_id)
            if source:
                q = q.filter_by(source=source)
            q = q.order_by(RawComment.crawl_time.desc())
            if limit:
                q = q.limit(limit)
            return q.all()

    @staticmethod
    def count_raw_by_project(project_id: str) -> int:
        with get_session() as session:
            return session.query(func.count(RawComment.id)).filter_by(project_id=project_id).scalar()

    @staticmethod
    def delete_raw_by_project(project_id: str) -> int:
        with get_session() as session:
            count = session.query(RawComment).filter_by(project_id=project_id).delete(synchronize_session=False)
            return count

    # ── ProcessedComment ──

    @staticmethod
    def save_processed(records: List[dict]) -> int:
        with get_session() as session:
            objs = [ProcessedComment(**r) for r in records]
            session.add_all(objs)
            session.flush()
            return len(objs)

    @staticmethod
    def delete_processed_by_project(project_id: str) -> int:
        with get_session() as session:
            subq = session.query(RawComment.id).filter(RawComment.project_id == project_id).subquery()
            count = session.query(ProcessedComment).filter(
                ProcessedComment.raw_comment_id.in_(subq)
            ).delete(synchronize_session=False)
            return count

    @staticmethod
    def get_processed_by_project(project_id: str) -> List[ProcessedComment]:
        with get_session() as session:
            return (
                session.query(ProcessedComment)
                .join(RawComment)
                .filter(RawComment.project_id == project_id)
                .all()
            )

    @staticmethod
    def get_sentiment_stats(project_id: str) -> dict:
        with get_session() as session:
            results = (
                session.query(
                    ProcessedComment.sentiment_label,
                    func.count(ProcessedComment.id),
                )
                .join(RawComment)
                .filter(RawComment.project_id == project_id)
                .group_by(ProcessedComment.sentiment_label)
                .all()
            )
        stats = {"positive": 0, "negative": 0, "neutral": 0}
        for label, count in results:
            stats[label] = count
        total = sum(stats.values())
        if total > 0:
            stats["positive_pct"] = round(stats["positive"] / total * 100, 1)
            stats["negative_pct"] = round(stats["negative"] / total * 100, 1)
            stats["neutral_pct"] = round(stats["neutral"] / total * 100, 1)
        stats["total"] = total
        return stats

    @staticmethod
    def get_daily_trends(project_id: str) -> dict:
        with get_session() as session:
            results = (
                session.query(
                    func.date(RawComment.publish_time).label("date"),
                    func.count(RawComment.id).label("count"),
                    func.avg(ProcessedComment.sentiment_score).label("avg_sentiment"),
                )
                .join(ProcessedComment, RawComment.id == ProcessedComment.raw_comment_id)
                .filter(RawComment.project_id == project_id)
                .filter(RawComment.publish_time.isnot(None))
                .group_by(func.date(RawComment.publish_time))
                .order_by(func.date(RawComment.publish_time))
                .all()
            )
        return {
            "dates": [str(r.date) for r in results],
            "counts": [r.count for r in results],
            "avg_sentiments": [round(r.avg_sentiment, 3) if r.avg_sentiment else 0 for r in results],
        }

    @staticmethod
    def get_topic_distribution(project_id: str) -> dict:
        with get_session() as session:
            results = (
                session.query(
                    ProcessedComment.topic_id,
                    func.count(ProcessedComment.id),
                )
                .join(RawComment)
                .filter(RawComment.project_id == project_id)
                .filter(ProcessedComment.topic_id.isnot(None))
                .group_by(ProcessedComment.topic_id)
                .all()
            )
        return {str(r.topic_id): r[1] for r in results}

    # ── CrawlTask ──

    @staticmethod
    def create_task(project_id: str, config: dict = None) -> CrawlTask:
        with get_session() as session:
            task = CrawlTask(
                project_id=project_id,
                config=json.dumps(config or {}, ensure_ascii=False),
                started_at=datetime.utcnow(),
                status="running",
            )
            session.add(task)
            session.flush()
            return task

    @staticmethod
    def update_task(task_id: int, status: str):
        with get_session() as session:
            task = session.query(CrawlTask).filter_by(id=task_id).first()
            if task:
                task.status = status
                if status in ("completed", "failed"):
                    task.completed_at = datetime.utcnow()

    # ── ReportRecord ──

    @staticmethod
    def save_report(project_id: str, version: str, file_path: str, file_type: str = "md", summary: str = "") -> ReportRecord:
        with get_session() as session:
            report = ReportRecord(
                project_id=project_id,
                version=version,
                file_path=file_path,
                file_type=file_type,
                summary=summary,
            )
            session.add(report)
            session.flush()
            return report

    @staticmethod
    def list_reports(project_id: str) -> List[ReportRecord]:
        with get_session() as session:
            return (
                session.query(ReportRecord)
                .filter_by(project_id=project_id)
                .order_by(ReportRecord.created_at.desc())
                .all()
            )

    @staticmethod
    def get_latest_report(project_id: str) -> Optional[ReportRecord]:
        with get_session() as session:
            return (
                session.query(ReportRecord)
                .filter_by(project_id=project_id)
                .order_by(ReportRecord.created_at.desc())
                .first()
            )