"""서비스 계층 — 가계부의 '규칙'을 담당한다.

입력 검증, 검색 조건, 월별 요약 계산, 예산 사용률, CSV 가져오기/내보내기 등.
이 파일에는 print()/input()이 없다. 화면과의 대화는 cli.py가 맡는다.
"""

from __future__ import annotations

import calendar
import csv
import heapq
import zipfile
from collections import Counter
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

from .errors import AppError
from .models import (
    TX_TYPES,
    Budget,
    CategoryRemoval,
    ImportResult,
    MonthlySummary,
    RecurringRule,
    Transaction,
)
from .repository import (
    BudgetStore,
    CategoryStore,
    RecurringStore,
    TransactionRepository,
    format_tx_id,
)

CSV_COLUMNS: tuple[str, ...] = ("date", "type", "category", "amount", "memo", "tags")
CSV_REQUIRED: tuple[str, ...] = ("date", "type", "category", "amount")
AUTO_TAG_PREFIX = "auto:"  # 반복 내역으로 자동 생성된 거래에 붙는 태그 (중복 생성 방지용)


# ---------------------------------------------------------------------------
# 입력 검증 함수 — add, update, import가 모두 같은 함수를 쓴다.
# ---------------------------------------------------------------------------

def validate_date(text: str) -> str:
    try:
        parsed = datetime.strptime(text.strip(), "%Y-%m-%d")
    except ValueError:
        raise AppError("날짜 형식이 올바르지 않습니다 (YYYY-MM-DD).", "예: 2024-01-15") from None
    return parsed.strftime("%Y-%m-%d")


def validate_month(text: str) -> str:
    try:
        parsed = datetime.strptime(text.strip(), "%Y-%m")
    except ValueError:
        raise AppError("월 형식이 올바르지 않습니다 (YYYY-MM).", "예: 2024-01") from None
    return parsed.strftime("%Y-%m")


def validate_type(text: str) -> str:
    value = text.strip().lower()
    if value not in TX_TYPES:
        raise AppError(
            f"허용되지 않는 타입입니다: '{text.strip()}'",
            "income(수입) 또는 expense(지출) 중 하나를 입력하세요.",
        )
    return value


def validate_amount(value: str | int) -> int:
    if isinstance(value, int):
        amount = value
    else:
        cleaned = value.strip().replace(",", "").removesuffix("원")
        try:
            amount = int(cleaned)
        except ValueError:
            raise AppError("금액은 숫자(정수)로 입력해야 합니다.", "예: 15000") from None
    if amount <= 0:
        raise AppError(
            "금액은 0보다 큰 양수여야 합니다.",
            "예: 15000 (지출도 양수로 입력하고, 타입을 expense로 지정합니다)",
        )
    return amount


def validate_positive_int(value: int, name: str) -> int:
    if value <= 0:
        raise AppError(f"{name} 값은 1 이상이어야 합니다.", f"예: {name} 10")
    return value


def validate_day(text: str) -> int:
    try:
        day = int(text.strip())
    except ValueError:
        raise AppError("날짜(일)는 숫자로 입력해야 합니다.", "예: 25") from None
    if not 1 <= day <= 31:
        raise AppError("날짜(일)는 1~31 사이여야 합니다.", "예: 25 (31처럼 없는 날짜는 그 달의 말일로 처리됩니다)")
    return day


def parse_tags(text: str) -> list[str]:
    """'meal, lunch' → ['meal', 'lunch'] (빈 값·중복 제거)."""
    tags: list[str] = []
    for part in text.split(","):
        tag = part.strip().lstrip("#")
        if tag and tag not in tags:
            tags.append(tag)
    return tags


def validate_category_name(text: str) -> str:
    name = text.strip()
    if not name:
        raise AppError("카테고리명이 비어 있습니다.", "예: food")
    if "," in name or len(name) > 30:
        raise AppError("카테고리명에는 쉼표(,)를 쓸 수 없고 30자 이하여야 합니다.", "예: food, 식비, cafe")
    return name


# ---------------------------------------------------------------------------
# 서비스
# ---------------------------------------------------------------------------

class BudgetService:
    """가계부의 모든 기능을 제공하는 서비스."""

    def __init__(
        self,
        data_dir: Path,
        transactions: TransactionRepository,
        categories: CategoryStore,
        budgets: BudgetStore,
        recurring: RecurringStore,
    ) -> None:
        self.data_dir = data_dir
        self.transactions = transactions
        self.categories = categories
        self.budgets = budgets
        self.recurring = recurring

    @classmethod
    def open(cls, data_dir: Path) -> "BudgetService":
        return cls(
            data_dir=data_dir,
            transactions=TransactionRepository(data_dir / "transactions.jsonl"),
            categories=CategoryStore(data_dir / "categories.jsonl"),
            budgets=BudgetStore(data_dir / "budgets.jsonl"),
            recurring=RecurringStore(data_dir / "recurring.jsonl"),
        )

    def initialize(self) -> list[str]:
        """저장 파일이 없으면 만들고, 사용자에게 알려 줄 안내 문구를 돌려준다."""
        notices: list[str] = []
        created = [
            store.path.name
            for store in (self.transactions, self.categories, self.budgets, self.recurring)
            if store.ensure()
        ]
        if created:
            notices.append(f"저장 파일을 새로 만들었습니다: {self.data_dir} ({', '.join(created)})")
        if self.categories.ensure_defaults():
            notices.append(f"기본 카테고리를 만들었습니다: {', '.join(self.categories.names())}")
        return notices

    # ----- 카테고리 --------------------------------------------------------

    def list_categories(self) -> list[str]:
        return self.categories.names()

    def require_category(self, text: str) -> str:
        """등록된 카테고리인지 확인한다."""
        name = text.strip()
        names = self.categories.names()
        if name not in names:
            raise AppError(
                f"등록되지 않은 카테고리입니다: '{name}'",
                f"등록된 카테고리: {', '.join(names)} / 새로 만들려면: category add",
            )
        return name

    def add_category(self, text: str) -> str:
        name = validate_category_name(text)
        if name in self.categories.names():
            raise AppError(f"이미 있는 카테고리입니다: '{name}'", "category list 로 목록을 확인하세요.")
        self.categories.add(name)
        return name

    def category_usage(self, text: str) -> tuple[str, int, int]:
        """(카테고리명, 사용 중인 거래 건수, 사용 중인 반복 내역 규칙 건수)"""
        name = self.require_category(text)
        tx_count = self.transactions.count_by_category(name)
        rule_count = sum(1 for rule in self.recurring.all() if rule.category == name)
        return name, tx_count, rule_count

    def check_replacement(self, name: str, replace_with: str) -> str:
        """대체 카테고리가 등록되어 있고, 삭제할 카테고리와 다른지 확인한다."""
        target = self.require_category(replace_with)
        if target == name:
            raise AppError(
                "삭제할 카테고리와 대체 카테고리가 같습니다.",
                "대체 카테고리에는 다른 카테고리를 지정하세요.",
            )
        return target

    def remove_category(self, text: str, replace_with: str | None = None) -> CategoryRemoval:
        """카테고리를 삭제한다.

        - 사용 중이 아니면 바로 삭제한다.
        - 사용 중이면 삭제를 막는다. 단, 대체 카테고리(replace_with)를 주면
          해당 거래와 반복 내역 규칙을 대체 카테고리로 옮긴 뒤 삭제한다.
        """
        name, tx_count, rule_count = self.category_usage(text)
        result = CategoryRemoval(name=name)
        if replace_with is not None:
            result.replaced_by = self.check_replacement(name, replace_with)
        elif tx_count or rule_count:
            used = []
            if tx_count:
                used.append(f"거래 {tx_count}건")
            if rule_count:
                used.append(f"반복 내역 규칙 {rule_count}건")
            raise AppError(
                f"'{name}' 카테고리는 {', '.join(used)}에서 사용 중이라 삭제할 수 없습니다.",
                f"대체 카테고리를 지정하면 옮긴 뒤 삭제합니다. 예: category remove -name {name} -replace <다른 카테고리>",
            )
        # 순서가 중요하다: 먼저 옮기고, 마지막에 카테고리를 지운다.
        # 중간에 실패해도 '없는 카테고리를 가리키는 거래'는 생기지 않는다.
        if result.replaced_by is not None:
            if tx_count:
                result.moved_transactions = self.transactions.change_category(name, result.replaced_by)
            if rule_count:
                result.moved_rules = self.recurring.change_category(name, result.replaced_by)
        self.categories.remove(name)
        return result

    # ----- 거래 추가/수정/삭제 ---------------------------------------------

    def add_transaction(
        self, *, date: str, tx_type: str, category: str, amount: str | int, memo: str = "", tags: list[str] | None = None
    ) -> Transaction:
        tx = Transaction(
            id=format_tx_id(self.transactions.next_number()),
            type=validate_type(tx_type),
            date=validate_date(date),
            amount=validate_amount(amount),
            category=self.require_category(category),
            memo=memo.strip(),
            tags=list(tags or []),
        )
        self.transactions.add(tx)
        return tx

    def get_transaction(self, tx_id: str) -> Transaction:
        normalized = tx_id.strip().upper()
        tx = self.transactions.get(normalized)
        if tx is None:
            raise AppError(
                f"id={normalized} 거래를 찾을 수 없습니다 (없는 데이터).",
                "list 또는 search 명령으로 id를 확인하세요. 예: TX-000001",
            )
        return tx

    def update_transaction(
        self,
        tx_id: str,
        *,
        date: str | None = None,
        tx_type: str | None = None,
        category: str | None = None,
        amount: str | None = None,
        memo: str | None = None,
        tags: str | None = None,
    ) -> Transaction:
        """값을 준 항목만 바꾼다. (None = 그대로 둔다)"""
        if all(value is None for value in (date, tx_type, category, amount, memo, tags)):
            raise AppError(
                "수정할 항목이 없습니다.",
                "바꿀 항목을 옵션으로 주세요. 예: update -id TX-000001 -amount 20000 -memo 저녁",
            )
        tx = self.get_transaction(tx_id)
        if date is not None:
            tx.date = validate_date(date)
        if tx_type is not None:
            tx.type = validate_type(tx_type)
        if category is not None:
            tx.category = self.require_category(category)
        if amount is not None:
            tx.amount = validate_amount(amount)
        if memo is not None:
            tx.memo = memo.strip()
        if tags is not None:
            tx.tags = parse_tags(tags)
        self.transactions.replace(tx)
        return tx

    def delete_transaction(self, tx_id: str) -> Transaction:
        tx = self.get_transaction(tx_id)
        self.transactions.delete(tx.id)
        return tx

    # ----- 조회/검색 (스트리밍) --------------------------------------------

    def list_latest(self, limit: int) -> list[Transaction]:
        """최신순 상위 N건.

        heapq.nlargest는 제너레이터를 한 건씩 흘려보내면서 상위 N건만 기억한다.
        → 파일 전체를 메모리에 올리지 않는다.
        """
        validate_positive_int(limit, "-limit")
        return heapq.nlargest(limit, self.transactions.iter_all(), key=Transaction.sort_key)

    def iter_filtered(
        self,
        *,
        month: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        category: str | None = None,
        tx_type: str | None = None,
        keyword: str | None = None,
        tag: str | None = None,
    ) -> Iterator[Transaction]:
        """조건에 맞는 거래만 한 건씩 내보내는 제너레이터. (조건이 None이면 그 조건은 무시)"""
        keyword_lower = keyword.lower() if keyword else None
        tag_lower = tag.lower().lstrip("#") if tag else None
        for tx in self.transactions.iter_all():
            if month and tx.month != month:
                continue
            if date_from and tx.date < date_from:
                continue
            if date_to and tx.date > date_to:
                continue
            if category and tx.category != category:
                continue
            if tx_type and tx.type != tx_type:
                continue
            if keyword_lower and keyword_lower not in tx.memo.lower():
                continue
            if tag_lower and tag_lower not in (item.lower() for item in tx.tags):
                continue
            yield tx

    def _check_period(self, date_from: str | None, date_to: str | None) -> tuple[str | None, str | None]:
        start = validate_date(date_from) if date_from else None
        end = validate_date(date_to) if date_to else None
        if start and end and start > end:
            raise AppError(
                f"기간이 거꾸로 되어 있습니다: {start} ~ {end}",
                "-from 에는 시작일, -to 에는 종료일을 넣으세요.",
            )
        return start, end

    def search(
        self,
        *,
        date_from: str | None = None,
        date_to: str | None = None,
        category: str | None = None,
        tx_type: str | None = None,
        keyword: str | None = None,
        tag: str | None = None,
        limit: int | None = None,
    ) -> list[Transaction]:
        start, end = self._check_period(date_from, date_to)
        matched = self.iter_filtered(
            date_from=start,
            date_to=end,
            category=self.require_category(category) if category else None,
            tx_type=validate_type(tx_type) if tx_type else None,
            keyword=keyword,
            tag=tag,
        )
        if limit is not None:
            validate_positive_int(limit, "-limit")
            return heapq.nlargest(limit, matched, key=Transaction.sort_key)
        # 걸러진 결과만 정렬한다 (전체 파일이 아니라 '조건에 맞는 것'만 메모리에 올라간다)
        return sorted(matched, key=Transaction.sort_key, reverse=True)

    # ----- 예산/요약 --------------------------------------------------------

    def set_budget(self, month: str, amount: str | int) -> Budget:
        budget = Budget(month=validate_month(month), amount=validate_amount(amount))
        self.budgets.set(budget)
        return budget

    def list_budgets(self, month: str | None = None) -> list[Budget]:
        if month:
            target = validate_month(month)
            return [budget for budget in self.budgets.iter_all() if budget.month == target]
        return list(self.budgets.iter_all())

    def summarize(self, month: str, top: int = 3) -> MonthlySummary:
        target = validate_month(month)
        validate_positive_int(top, "-top")
        count = income = expense = 0
        by_category: Counter[str] = Counter()
        for tx in self.iter_filtered(month=target):  # 한 번만 훑으면서 누적
            count += 1
            if tx.type == "income":
                income += tx.amount
            else:
                expense += tx.amount
                by_category[tx.category] += tx.amount
        ranked = sorted(by_category.items(), key=lambda item: (-item[1], item[0]))
        budget = self.budgets.get(target)
        return MonthlySummary(
            month=target,
            count=count,
            income=income,
            expense=expense,
            top_categories=ranked[:top],
            budget=budget.amount if budget else None,
        )

    # ----- CSV 가져오기/내보내기 -------------------------------------------

    def export_csv(
        self, out: Path, *, month: str | None = None, date_from: str | None = None, date_to: str | None = None
    ) -> int:
        if not (month or date_from or date_to):
            raise AppError(
                "export 는 기간 조건이 하나 이상 필요합니다.",
                "예: export -out export.csv -month 2024-01  또는  export -out export.csv -from 2024-01-01 -to 2024-01-31",
            )
        target_month = validate_month(month) if month else None
        start, end = self._check_period(date_from, date_to)
        rows = sorted(
            self.iter_filtered(month=target_month, date_from=start, date_to=end),
            key=Transaction.sort_key,
        )
        if out.is_dir():
            raise AppError(f"-out 에 폴더가 지정되었습니다: {out}", "파일 이름까지 적어 주세요. 예: -out export.csv")
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(CSV_COLUMNS)
            for tx in rows:
                writer.writerow([tx.date, tx.type, tx.category, tx.amount, tx.memo, ",".join(tx.tags)])
        return len(rows)

    def import_csv(self, src: Path) -> ImportResult:
        """CSV의 거래를 일괄 등록한다.

        - 형식이 틀린 행은 건너뛰고(skipped) 이유를 기록한다.
        - 전체가 한 번에 반영된다. 도중에 실패하면 기존 데이터는 그대로다.
        """
        if not src.is_file():
            raise AppError(f"가져올 파일을 찾을 수 없습니다: {src}", "경로와 파일 이름을 확인하세요. 예: import -from import.csv")
        result = ImportResult()
        categories = set(self.categories.names())
        next_number = self.transactions.next_number()

        try:
            with src.open("r", encoding="utf-8-sig", newline="") as file:
                reader = csv.DictReader(file)
                headers = [(name or "").strip().lower() for name in (reader.fieldnames or [])]
                missing = [name for name in CSV_REQUIRED if name not in headers]
                if missing:
                    raise AppError(
                        f"CSV 헤더에 필수 열이 없습니다: {', '.join(missing)}",
                        f"첫 줄(헤더)을 다음과 같이 맞추세요: {','.join(CSV_COLUMNS)}",
                    )

                def valid_rows() -> Iterator[Transaction]:
                    nonlocal next_number
                    for raw in reader:
                        row = {
                            key.strip().lower(): (value or "").strip()
                            for key, value in raw.items()
                            if isinstance(key, str) and isinstance(value, (str, type(None)))
                        }
                        try:
                            category = row.get("category", "")
                            if category not in categories:
                                raise AppError(f"등록되지 않은 카테고리 '{category}'")
                            tx = Transaction(
                                id=format_tx_id(next_number),
                                type=validate_type(row.get("type", "")),
                                date=validate_date(row.get("date", "")),
                                amount=validate_amount(row.get("amount", "")),
                                category=category,
                                memo=row.get("memo", ""),
                                tags=parse_tags(row.get("tags", "")),
                            )
                        except AppError as error:
                            result.skipped += 1
                            result.problems.append(f"{reader.line_num}번째 줄: {error.message}")
                            continue
                        next_number += 1
                        result.imported += 1
                        yield tx

                self.transactions.extend(valid_rows())
        except UnicodeDecodeError:
            raise AppError(
                f"CSV 파일이 UTF-8 형식이 아닙니다: {src}",
                "엑셀에서는 'CSV UTF-8(쉼표로 분리)' 형식으로 다시 저장하세요.",
            ) from None
        except csv.Error as error:
            raise AppError(f"CSV 파일을 읽을 수 없습니다: {error}", "파일이 CSV 형식인지 확인하세요.") from None
        return result

    # ----- (보너스) 백업 ----------------------------------------------------

    def backup(self, out_dir: Path) -> tuple[Path, int]:
        """data 폴더의 저장 파일을 타임스탬프가 붙은 zip 1개로 묶는다."""
        files = sorted(self.data_dir.glob("*.jsonl"))
        if not files:
            raise AppError("백업할 저장 파일이 없습니다.", "먼저 add 등으로 데이터를 만든 뒤 실행하세요.")
        out_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target = out_dir / f"backup_{stamp}.zip"
        with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for path in files:
                archive.write(path, arcname=path.name)
        return target, len(files)

    # ----- (보너스) 반복 내역 -----------------------------------------------

    def add_recurring(
        self, *, day: str, tx_type: str, category: str, amount: str | int, memo: str = "", tags: list[str] | None = None
    ) -> RecurringRule:
        rule = RecurringRule(
            id=self.recurring.next_id(),
            day=validate_day(day),
            type=validate_type(tx_type),
            category=self.require_category(category),
            amount=validate_amount(amount),
            memo=memo.strip(),
            tags=list(tags or []),
        )
        self.recurring.add(rule)
        return rule

    def list_recurring(self) -> list[RecurringRule]:
        return self.recurring.all()

    def remove_recurring(self, rule_id: str) -> RecurringRule:
        normalized = rule_id.strip().upper()
        for rule in self.recurring.all():
            if rule.id == normalized:
                self.recurring.remove(normalized)
                return rule
        raise AppError(f"id={normalized} 반복 내역을 찾을 수 없습니다.", "recurring list 로 id를 확인하세요. 예: RC-0001")

    def apply_recurring(self, month: str) -> tuple[int, int]:
        """반복 규칙으로 해당 월의 거래를 만든다. (만든 건수, 이미 있어서 건너뛴 건수)

        같은 달에 여러 번 실행해도 중복으로 만들지 않는다:
        자동 생성 거래에는 'auto:RC-0001' 태그가 붙고, 그 태그가 이미 있으면 건너뛴다.
        """
        target = validate_month(month)
        rules = self.recurring.all()
        if not rules:
            raise AppError("등록된 반복 내역이 없습니다.", "recurring add 로 먼저 규칙을 등록하세요.")
        already: set[str] = set()
        for tx in self.iter_filtered(month=target):
            already.update(tag for tag in tx.tags if tag.startswith(AUTO_TAG_PREFIX))

        year, month_number = (int(part) for part in target.split("-"))
        last_day = calendar.monthrange(year, month_number)[1]
        next_number = self.transactions.next_number()
        created: list[Transaction] = []
        skipped = 0
        for rule in rules:
            marker = f"{AUTO_TAG_PREFIX}{rule.id}"
            if marker in already:
                skipped += 1
                continue
            day = min(rule.day, last_day)  # 31일이 없는 달은 말일로
            created.append(
                Transaction(
                    id=format_tx_id(next_number),
                    type=rule.type,
                    date=f"{target}-{day:02d}",
                    amount=rule.amount,
                    category=rule.category,
                    memo=rule.memo,
                    tags=[*rule.tags, marker],
                )
            )
            next_number += 1
        if created:
            self.transactions.extend(created)
        return len(created), skipped
