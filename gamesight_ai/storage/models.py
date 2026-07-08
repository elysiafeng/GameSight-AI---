"""
ORM 数据模型
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship

from .database import Base


class GameProject(Base):
    __tablename__ = "game_projects"

    id = Column(String(32), primary_key=True)
    name = Column(String(128), unique=True, nullable=False, index=True)
    aliases = Column(Text, default="[]")  # JSON list string
    company = Column(String(128), default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    raw_comments = relationship("RawComment", back_populates="project", cascade="all, delete-orphan")
    tasks = relationship("CrawlTask", back_populates="project", cascade="all, delete-orphan")
    reports = relationship("ReportRecord", back_populates="project", cascade="all, delete-orphan")


class RawComment(Base):
    __tablename__ = "raw_comments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(String(32), ForeignKey("game_projects.id"), nullable=False, index=True)
    source = Column(String(32), nullable=False)  # taptap, bilibili, nga
    user_id = Column(String(128), default="")
    comment_text = Column(Text, nullable=False)
    rating = Column(Float, nullable=True)
    publish_time = Column(DateTime, nullable=True)
    likes = Column(Integer, default=0)
    crawl_time = Column(DateTime, default=datetime.utcnow)

    project = relationship("GameProject", back_populates="raw_comments")
    processed = relationship("ProcessedComment", back_populates="raw_comment", uselist=False, cascade="all, delete-orphan")


class ProcessedComment(Base):
    __tablename__ = "processed_comments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    raw_comment_id = Column(Integer, ForeignKey("raw_comments.id"), unique=True, nullable=False)
    cleaned_text = Column(Text, default="")
    sentiment_score = Column(Float, default=0.5)
    sentiment_label = Column(String(16), default="neutral")  # positive, negative, neutral
    keywords = Column(Text, default="[]")  # JSON list
    topic_id = Column(Integer, nullable=True)

    raw_comment = relationship("RawComment", back_populates="processed")


class CrawlTask(Base):
    __tablename__ = "crawl_tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(String(32), ForeignKey("game_projects.id"), nullable=False, index=True)
    status = Column(String(32), default="pending")  # pending, running, completed, failed
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    config = Column(Text, default="{}")  # JSON config

    project = relationship("GameProject", back_populates="tasks")


class ReportRecord(Base):
    __tablename__ = "report_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(String(32), ForeignKey("game_projects.id"), nullable=False, index=True)
    version = Column(String(32), nullable=False)
    file_path = Column(String(512), nullable=False)
    file_type = Column(String(16), default="pdf")  # pdf, md, html
    created_at = Column(DateTime, default=datetime.utcnow)
    summary = Column(Text, default="")

    project = relationship("GameProject", back_populates="reports")