from __future__ import annotations


class Skill:
    SPEAKING = "SPEAKING"
    LISTENING = "LISTENING"
    READING = "READING"
    WRITING = "WRITING"
    VOCABULARY = "VOCABULARY"
    GRAMMAR = "GRAMMAR"
    PARTICIPATION = "PARTICIPATION"
    BEHAVIOR = "BEHAVIOR"

    @classmethod
    def valid_skills(cls) -> set[str]:
        return {
            cls.SPEAKING,
            cls.LISTENING,
            cls.READING,
            cls.WRITING,
            cls.VOCABULARY,
            cls.GRAMMAR,
            cls.PARTICIPATION,
            cls.BEHAVIOR,
        }

    @classmethod
    def is_valid(cls, value: str) -> bool:
        return value in cls.valid_skills()
