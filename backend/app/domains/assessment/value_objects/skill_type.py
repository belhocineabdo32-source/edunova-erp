from __future__ import annotations

from enum import Enum


class SkillType(str, Enum):
    SPEAKING = "SPEAKING"
    LISTENING = "LISTENING"
    READING = "READING"
    WRITING = "WRITING"
    VOCABULARY = "VOCABULARY"
    GRAMMAR = "GRAMMAR"
    PARTICIPATION = "PARTICIPATION"
    BEHAVIOR = "BEHAVIOR"
