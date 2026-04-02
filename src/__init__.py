"""
Simple Coding Multi-Agent System

A local-first, AI-powered coding agent system with durable workflows, human-in-the-loop,
and long-running job support.
"""

__version__ = "0.1.0"
__author__ = "AI Team"

from src.core import (
    TriggerType,
    JobState,
    WorkspaceProfile,
    QualityCheckProfile,
    SyncPolicy,
)

__all__ = [
    "TriggerType",
    "JobState",
    "WorkspaceProfile",
    "QualityCheckProfile",
    "SyncPolicy",
]
