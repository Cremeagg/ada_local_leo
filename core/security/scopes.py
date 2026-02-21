from __future__ import annotations
from enum import Enum

class Scope(str, Enum):
    NETWORK = "network"
    SMART_HOME = "smart_home"
    CALENDAR = "calendar"
    MEMORY = "memory"
    FILESYSTEM = "filesystem"
    RAG = "rag"
