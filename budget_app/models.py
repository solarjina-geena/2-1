"""데이터 구조(모델) 정의.

여기에는 '데이터가 어떤 모양인지'만 적는다.
파일을 읽거나 화면에 출력하는 코드는 넣지 않는다.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

# 허용되는 거래 타입
TX_TYPES: tuple[str, ...] = ("income", "expense")


@dataclass
class Transaction:
    """거래 1건."""

    id: str                     # 유일한 번호. 예: TX-000001
    type: str                   # income(수입) 또는 expense(지출)
    date: str                   # YYYY-MM-DD
    amount: int                 # 양수
    category: str               # 등록된 카테고리 이름
    memo: str = ""              # 선택
    tags: list[str] = field(default_factory=list)  # 선택

    @property
    def month(self) -> str:
        """거래가 속한 월(YYYY-MM)."""
        return self.date[:7]

    def sort_key(self) -> tuple[str, str]:
        """최신순 정렬 기준: 날짜가 같으면 나중에 만든 id가 더 최신."""
        return (self.date, self.id)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Transaction":
        return cls(
            id=str(data["id"]),
            type=str(data["type"]),
            date=str(data["date"]),
            amount=int(data["amount"]),
            category=str(data["category"]),
            memo=str(data.get("memo") or ""),
            tags=[str(tag) for tag in (data.get("tags") or [])],
        )


@dataclass
class Budget:
    """월 예산."""

    month: str   # YYYY-MM
    amount: int  # 양수

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Budget":
        return cls(month=str(data["month"]), amount=int(data["amount"]))


@dataclass
class RecurringRule:
    """(보너스) 매월 반복되는 내역 규칙. 예: 매월 25일 월급."""

    id: str      # 예: RC-0001
    day: int     # 매월 며칠 (1~31, 없는 날짜면 그 달의 말일)
    type: str
    category: str
    amount: int
    memo: str = ""
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RecurringRule":
        return cls(
            id=str(data["id"]),
            day=int(data["day"]),
            type=str(data["type"]),
            category=str(data["category"]),
            amount=int(data["amount"]),
            memo=str(data.get("memo") or ""),
            tags=[str(tag) for tag in (data.get("tags") or [])],
        )


@dataclass
class MonthlySummary:
    """summary 명령의 계산 결과."""

    month: str
    count: int                              # 해당 월 거래 건수
    income: int
    expense: int
    top_categories: list[tuple[str, int]]   # (카테고리, 지출 합계) 큰 순서
    budget: int | None = None               # 예산이 없으면 None

    @property
    def balance(self) -> int:
        return self.income - self.expense

    @property
    def usage_rate(self) -> float | None:
        """예산 대비 사용률(%). 예산이 없으면 None."""
        if self.budget is None:
            return None
        return self.expense / self.budget * 100

    @property
    def over_budget(self) -> bool:
        return self.budget is not None and self.expense > self.budget


@dataclass
class CategoryRemoval:
    """category remove 명령의 처리 결과."""

    name: str                       # 삭제한 카테고리
    replaced_by: str | None = None  # 대체 카테고리 (없으면 None)
    moved_transactions: int = 0     # 대체 카테고리로 옮긴 거래 건수
    moved_rules: int = 0            # 대체 카테고리로 옮긴 반복 내역 규칙 건수


@dataclass
class ImportResult:
    """import 명령의 처리 결과."""

    imported: int = 0
    skipped: int = 0
    problems: list[str] = field(default_factory=list)  # 건너뛴 행의 이유
