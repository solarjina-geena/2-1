"""출력 포맷터 — 외부 라이브러리 없이 표를 정렬한다.

한글은 화면에서 2칸을 차지하므로 len() 대신 '화면 폭'을 계산해서 공백을 채운다.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable, Sequence

from .models import Transaction


def display_width(text: str) -> int:
    """화면에서 차지하는 칸 수 (한글/한자 등은 2칸)."""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def pad(text: str, width: int, align: str = "left") -> str:
    space = " " * max(0, width - display_width(text))
    return space + text if align == "right" else text + space


def format_money(amount: int) -> str:
    return f"{amount:,}"


def format_table(headers: Sequence[str], rows: Sequence[Sequence[str]], aligns: Sequence[str]) -> str:
    widths = [display_width(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], display_width(cell))

    def render(cells: Sequence[str]) -> str:
        return " | ".join(pad(cell, widths[i], aligns[i]) for i, cell in enumerate(cells)).rstrip()

    lines = [render(headers), "-+-".join("-" * width for width in widths)]
    lines.extend(render(row) for row in rows)
    return "\n".join(lines)


def format_transactions(transactions: Iterable[Transaction]) -> str:
    headers = ("ID", "날짜", "타입", "카테고리", "금액", "메모", "태그")
    aligns = ("left", "left", "left", "left", "right", "left", "left")
    rows = [
        (tx.id, tx.date, tx.type, tx.category, format_money(tx.amount), tx.memo, ",".join(tx.tags))
        for tx in transactions
    ]
    return format_table(headers, rows, aligns)
