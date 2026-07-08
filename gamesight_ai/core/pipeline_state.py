"""
Pipeline 状态跟踪
"""
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional


class PipelineStage(Enum):
    IDLE = "idle"
    CRAWLING = "crawling"
    PROCESSING = "processing"
    ANALYZING = "analyzing"
    GENERATING = "generating"
    DONE = "done"
    FAILED = "failed"


@dataclass
class PipelineState:
    stage: PipelineStage = PipelineStage.IDLE
    progress: float = 0.0
    message: str = ""
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        return {
            "stage": self.stage.value,
            "progress": self.progress,
            "message": self.message,
            "error": self.error,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }