"""사용자에게 보여 줄 오류.

스택트레이스 대신 '원인(message) + 해결 힌트(hint)'를 출력하기 위해
프로그램 안에서 예상 가능한 오류는 모두 AppError로 만든다.
"""

from __future__ import annotations


class AppError(Exception):
    """원인과 해결 힌트를 함께 담는 예외."""

    def __init__(self, message: str, hint: str = "", exit_code: int = 1) -> None:
        super().__init__(message)
        self.message: str = message
        self.hint: str = hint
        self.exit_code: int = exit_code
