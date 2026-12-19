"""저장소 계층 — 파일 입출력만 담당한다.

핵심 두 가지
1) 읽기는 제너레이터(yield)로 한 줄씩: 파일이 아무리 커도 메모리에는 한 줄만 올라간다.
2) 수정/삭제는 '임시 파일에 전부 쓴 뒤 os.replace로 교체': 중간에 실패해도 원본은 그대로다.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterable, Iterator
from itertools import chain
from pathlib import Path
from typing import Any

from .errors import AppError
from .models import Budget, RecurringRule, Transaction

DEFAULT_CATEGORIES: tuple[str, ...] = ("food", "transport", "rent", "salary", "etc")

_TX_ID_PATTERN = re.compile(r"^TX-(\d+)$")
_RULE_ID_PATTERN = re.compile(r"^RC-(\d+)$")


def format_tx_id(number: int) -> str:
    return f"TX-{number:06d}"


class JsonlFile:
    """JSONL 파일 1개 (한 줄 = JSON 객체 1개)."""

    def __init__(self, path: Path) -> None:
        self.path: Path = path

    def ensure(self) -> bool:
        """폴더와 파일이 없으면 만든다. 새로 만들었으면 True."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            return False
        self.path.touch()
        return True

    def iter_records(self) -> Iterator[tuple[int, dict[str, Any]]]:
        """(줄 번호, 레코드)를 한 줄씩 내보내는 제너레이터."""
        self.ensure()
        with self.path.open("r", encoding="utf-8") as file:
            for line_no, line in enumerate(file, start=1):  # 파일을 한 줄씩만 읽는다
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    raise self.broken(line_no) from None
                if not isinstance(record, dict):
                    raise self.broken(line_no)
                yield line_no, record

    def broken(self, line_no: int) -> AppError:
        return AppError(
            f"저장 파일이 손상되었습니다: {self.path} ({line_no}번째 줄)",
            "해당 줄을 고치거나 지운 뒤 다시 실행하세요. 백업이 있다면 backups 폴더의 파일로 복구할 수 있습니다.",
        )

    def append(self, record: dict[str, Any]) -> None:
        """맨 끝에 한 줄 추가."""
        self.ensure()
        with self.path.open("a", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    def rewrite(self, records: Iterable[dict[str, Any]]) -> None:
        """파일 전체를 원자적으로 교체한다 (임시 파일 → os.replace)."""
        self.ensure()
        tmp_path = self.path.with_name(self.path.name + ".tmp")
        try:
            with tmp_path.open("w", encoding="utf-8", newline="\n") as file:
                for record in records:
                    file.write(json.dumps(record, ensure_ascii=False) + "\n")
                file.flush()
                os.fsync(file.fileno())      # 디스크에 실제로 기록될 때까지 기다림
            os.replace(tmp_path, self.path)  # 한 번에 바꿔치기
        except BaseException:
            tmp_path.unlink(missing_ok=True)  # 실패하면 임시 파일만 지우고 원본은 그대로
            raise


class TransactionRepository:
    """거래 내역 저장소 (transactions.jsonl)."""

    def __init__(self, path: Path) -> None:
        self._file = JsonlFile(path)

    @property
    def path(self) -> Path:
        return self._file.path

    def ensure(self) -> bool:
        return self._file.ensure()

    def iter_all(self) -> Iterator[Transaction]:
        """모든 거래를 한 건씩 내보내는 제너레이터."""
        for line_no, record in self._file.iter_records():
            try:
                yield Transaction.from_dict(record)
            except (KeyError, TypeError, ValueError):
                raise self._file.broken(line_no) from None

    def next_number(self) -> int:
        """다음 id 번호 = 지금까지 가장 큰 번호 + 1 (삭제해도 번호가 겹치지 않는다)."""
        largest = 0
        for tx in self.iter_all():
            match = _TX_ID_PATTERN.match(tx.id)
            if match:
                largest = max(largest, int(match.group(1)))
        return largest + 1

    def get(self, tx_id: str) -> Transaction | None:
        """id로 한 건 찾기. 없으면 None."""
        for tx in self.iter_all():
            if tx.id == tx_id:
                return tx
        return None

    def add(self, tx: Transaction) -> None:
        self._file.append(tx.to_dict())

    def extend(self, new_items: Iterable[Transaction]) -> None:
        """여러 건을 한꺼번에 추가한다. 도중에 실패하면 한 건도 반영되지 않는다."""
        existing = (tx.to_dict() for tx in self.iter_all())
        added = (tx.to_dict() for tx in new_items)
        self._file.rewrite(chain(existing, added))

    def replace(self, updated: Transaction) -> None:
        """같은 id의 거래를 새 내용으로 바꾼다."""
        self._file.rewrite(
            (updated if tx.id == updated.id else tx).to_dict() for tx in self.iter_all()
        )

    def delete(self, tx_id: str) -> None:
        self._file.rewrite(tx.to_dict() for tx in self.iter_all() if tx.id != tx_id)

    def count_by_category(self, category: str) -> int:
        return sum(1 for tx in self.iter_all() if tx.category == category)

    def change_category(self, old: str, new: str) -> int:
        """old 카테고리의 거래를 모두 new 로 바꾼다. 바꾼 건수를 돌려준다."""
        changed = 0

        def records() -> Iterator[dict[str, Any]]:
            nonlocal changed
            for tx in self.iter_all():
                if tx.category == old:
                    tx.category = new
                    changed += 1
                yield tx.to_dict()

        self._file.rewrite(records())  # 한 건씩 읽어 임시 파일에 쓰고 한 번에 교체
        return changed


class CategoryStore:
    """카테고리 저장소 (categories.jsonl)."""

    def __init__(self, path: Path) -> None:
        self._file = JsonlFile(path)

    @property
    def path(self) -> Path:
        return self._file.path

    def ensure(self) -> bool:
        return self._file.ensure()

    def iter_names(self) -> Iterator[str]:
        for line_no, record in self._file.iter_records():
            try:
                yield str(record["name"])
            except KeyError:
                raise self._file.broken(line_no) from None

    def names(self) -> list[str]:
        return list(self.iter_names())

    def ensure_defaults(self) -> bool:
        """(안 A) 카테고리가 하나도 없으면 기본 카테고리를 만든다. 만들었으면 True."""
        if self.names():
            return False
        self._file.rewrite({"name": name} for name in DEFAULT_CATEGORIES)
        return True

    def add(self, name: str) -> None:
        self._file.append({"name": name})

    def remove(self, name: str) -> None:
        self._file.rewrite({"name": item} for item in self.names() if item != name)


class BudgetStore:
    """월 예산 저장소 (budgets.jsonl)."""

    def __init__(self, path: Path) -> None:
        self._file = JsonlFile(path)

    @property
    def path(self) -> Path:
        return self._file.path

    def ensure(self) -> bool:
        return self._file.ensure()

    def iter_all(self) -> Iterator[Budget]:
        for line_no, record in self._file.iter_records():
            try:
                yield Budget.from_dict(record)
            except (KeyError, TypeError, ValueError):
                raise self._file.broken(line_no) from None

    def get(self, month: str) -> Budget | None:
        for budget in self.iter_all():
            if budget.month == month:
                return budget
        return None

    def set(self, budget: Budget) -> None:
        """같은 월이 있으면 덮어쓰고, 없으면 추가한다."""
        others = [item for item in self.iter_all() if item.month != budget.month]
        ordered = sorted([*others, budget], key=lambda item: item.month)
        self._file.rewrite(item.to_dict() for item in ordered)


class RecurringStore:
    """(보너스) 반복 내역 규칙 저장소 (recurring.jsonl)."""

    def __init__(self, path: Path) -> None:
        self._file = JsonlFile(path)

    @property
    def path(self) -> Path:
        return self._file.path

    def ensure(self) -> bool:
        return self._file.ensure()

    def all(self) -> list[RecurringRule]:
        rules: list[RecurringRule] = []
        for line_no, record in self._file.iter_records():
            try:
                rules.append(RecurringRule.from_dict(record))
            except (KeyError, TypeError, ValueError):
                raise self._file.broken(line_no) from None
        return rules

    def next_id(self) -> str:
        largest = 0
        for rule in self.all():
            match = _RULE_ID_PATTERN.match(rule.id)
            if match:
                largest = max(largest, int(match.group(1)))
        return f"RC-{largest + 1:04d}"

    def add(self, rule: RecurringRule) -> None:
        self._file.append(rule.to_dict())

    def remove(self, rule_id: str) -> None:
        self._file.rewrite(rule.to_dict() for rule in self.all() if rule.id != rule_id)

    def change_category(self, old: str, new: str) -> int:
        """old 카테고리를 쓰는 규칙을 모두 new 로 바꾼다. 바꾼 건수를 돌려준다."""
        rules = self.all()
        changed = 0
        for rule in rules:
            if rule.category == old:
                rule.category = new
                changed += 1
        if changed:
            self._file.rewrite(rule.to_dict() for rule in rules)
        return changed
