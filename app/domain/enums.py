from enum import StrEnum


class MemoryCategory(StrEnum):
    FACT = "fact"
    PREFERENCE = "preference"
    GOAL = "goal"
    PROJECT = "project"
    OTHER = "other"


class MemorySource(StrEnum):
    MANUAL = "manual"
    ADMIN = "admin"
    CHAT = "chat"
    API = "api"
