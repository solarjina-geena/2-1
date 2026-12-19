"""CLI 계층 — 사용자와의 대화만 담당한다.

명령/옵션 해석(argparse), 대화형 입력(input), 화면 출력(print).
계산과 규칙은 services.py, 파일 입출력은 repository.py에 있다.

옵션 표기: 과제 규칙에 따라 대시 1개(-limit)를 기본으로 하고, 대시 2개(--limit)도 함께 받는다.
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Callable, Sequence
from datetime import date
from pathlib import Path
from typing import NoReturn, TypeVar

from .decorators import handle_errors, log_execution, logger, print_error
from .errors import AppError
from .formatter import format_money, format_table, format_transactions
from .services import (
    BudgetService,
    parse_tags,
    validate_amount,
    validate_category_name,
    validate_date,
    validate_day,
    validate_type,
)

PROG = "python -m budget_app"
DEFAULT_DATA_DIR = "./data"
DEFAULT_LIMIT = 10
DEFAULT_TOP = 3

T = TypeVar("T")
Handler = Callable[[argparse.Namespace, BudgetService], int]


# ---------------------------------------------------------------------------
# 대화형 입력 도우미
# ---------------------------------------------------------------------------

def ask(label: str, parse: Callable[[str], T]) -> T:
    """올바른 값이 들어올 때까지 다시 묻는다."""
    while True:
        raw = input(label)
        try:
            return parse(raw.strip())
        except AppError as error:
            print_error(error.message, error.hint)


YES_ANSWERS: tuple[str, ...] = ("y", "yes", "ㅛ", "예", "네")  # 'ㅛ'는 한글 입력 상태에서 y를 누른 경우


def ask_category(service: BudgetService) -> str:
    """카테고리를 입력받는다. 등록되지 않은 이름이면 그 자리에서 새로 만들지 물어본다."""
    while True:
        print(f"  등록된 카테고리: {', '.join(service.list_categories())}")
        name = input("카테고리: ").strip()
        if not name:
            print_error("카테고리가 비어 있습니다.", "위 목록에서 고르거나 새 이름을 입력하세요.")
            continue
        if name in service.list_categories():
            return name
        answer = input(f"'{name}' 은(는) 등록되지 않은 카테고리입니다. 새로 만들까요? (y/n): ")
        if answer.strip().lower() not in YES_ANSWERS:
            continue  # 만들지 않으면 목록을 다시 보여 주고 다시 묻는다
        try:
            created = service.add_category(name)
        except AppError as error:  # 쉼표가 들어간 이름 등
            print_error(error.message, error.hint)
            continue
        print(f"[저장 완료] category={created}")
        return created


def ask_transaction_fields(service: BudgetService) -> tuple[str, str, int, str, list[str]]:
    """타입/카테고리/금액/메모/태그를 순서대로 입력받는다. (add, recurring add 공용)"""
    tx_type = ask("타입(income/expense): ", validate_type)
    category = ask_category(service)
    amount = ask("금액(양수): ", validate_amount)
    memo = input("메모(선택): ").strip()
    tags = parse_tags(input("태그(쉼표로 구분, 없으면 엔터): "))
    return tx_type, category, amount, memo, tags


# ---------------------------------------------------------------------------
# 명령 처리 함수 — 모두 @log_execution 데코레이터로 실행 로그/시간을 남긴다.
# ---------------------------------------------------------------------------

@log_execution
def cmd_add(args: argparse.Namespace, service: BudgetService) -> int:
    today = date.today().isoformat()
    tx_date = ask("날짜(YYYY-MM-DD, 엔터=오늘): ", lambda text: validate_date(text or today))
    tx_type, category, amount, memo, tags = ask_transaction_fields(service)
    tx = service.add_transaction(
        date=tx_date, tx_type=tx_type, category=category, amount=amount, memo=memo, tags=tags
    )
    print(f"[저장 완료] id={tx.id}")
    return 0


@log_execution
def cmd_list(args: argparse.Namespace, service: BudgetService) -> int:
    transactions = service.list_latest(args.limit)
    if not transactions:
        print("[안내] 거래 내역이 없습니다. add 명령으로 첫 거래를 추가하세요.")
        return 0
    print(format_transactions(transactions))
    return 0


@log_execution
def cmd_search(args: argparse.Namespace, service: BudgetService) -> int:
    transactions = service.search(
        date_from=args.date_from,
        date_to=args.date_to,
        category=args.category,
        tx_type=args.type,
        keyword=args.q,
        tag=args.tag,
        limit=args.limit,
    )
    if not transactions:
        print("[안내] 조건에 맞는 거래가 없습니다.")
        return 0
    print(format_transactions(transactions))
    print(f"\n총 {len(transactions)}건")
    return 0


@log_execution
def cmd_summary(args: argparse.Namespace, service: BudgetService) -> int:
    month = args.month or date.today().strftime("%Y-%m")
    summary = service.summarize(month, args.top)
    print(f"[{summary.month} 요약]")
    if summary.count == 0:
        print("데이터 없음")
        if summary.budget is not None:
            print(f"예산: {format_money(summary.budget)}원 (사용률 0.0%)")
        return 0

    print(f"총 수입: {format_money(summary.income)}원")
    print(f"총 지출: {format_money(summary.expense)}원")
    print(f"잔액: {format_money(summary.balance)}원")
    if summary.budget is not None and summary.usage_rate is not None:
        print(f"예산: {format_money(summary.budget)}원 (사용률 {summary.usage_rate:.1f}%)")
        if summary.over_budget:
            print(f"[경고] 예산을 {format_money(summary.expense - summary.budget)}원 초과했습니다!")
        elif summary.usage_rate >= 80:
            print(f"[주의] 예산의 80% 이상을 사용했습니다. 남은 예산: {format_money(summary.budget - summary.expense)}원")
    else:
        print(f"예산: 미설정 (budget set -month {summary.month} -amount <금액> 으로 설정)")

    print(f"\n지출 TOP {args.top}")
    if not summary.top_categories:
        print("(지출 내역 없음)")
    for rank, (category, total) in enumerate(summary.top_categories, start=1):
        print(f"{rank}) {category} {format_money(total)}원")
    return 0


@log_execution
def cmd_budget_set(args: argparse.Namespace, service: BudgetService) -> int:
    budget = service.set_budget(args.month, args.amount)
    print(f"[저장 완료] {budget.month} 예산 {format_money(budget.amount)}원")
    return 0


@log_execution
def cmd_budget_show(args: argparse.Namespace, service: BudgetService) -> int:
    budgets = service.list_budgets(args.month)
    if not budgets:
        print("[안내] 설정된 예산이 없습니다. 예: budget set -month 2024-01 -amount 500000")
        return 0
    for budget in budgets:
        print(f"{budget.month} 예산 {format_money(budget.amount)}원")
    return 0


@log_execution
def cmd_category_add(args: argparse.Namespace, service: BudgetService) -> int:
    if args.name is not None:
        name = service.add_category(args.name)
    else:
        name = ask("카테고리명: ", service.add_category)
    print(f"[저장 완료] category={name}")
    return 0


@log_execution
def cmd_category_list(args: argparse.Namespace, service: BudgetService) -> int:
    for name in service.list_categories():
        print(f"- {name}")
    return 0


@log_execution
def cmd_category_remove(args: argparse.Namespace, service: BudgetService) -> int:
    interactive = args.name is None
    raw = ask("삭제할 카테고리명: ", validate_category_name) if interactive else args.name
    replace: str | None = args.replace

    # 대화형으로 실행했는데 사용 중인 카테고리라면, 대체 카테고리를 그 자리에서 물어본다.
    if interactive and replace is None:
        name, tx_count, rule_count = service.category_usage(raw)
        if tx_count or rule_count:
            print(f"'{name}' 카테고리는 거래 {tx_count}건, 반복 내역 규칙 {rule_count}건에서 사용 중입니다.")
            others = [item for item in service.list_categories() if item != name]
            print(f"  대체할 수 있는 카테고리: {', '.join(others) if others else '(없음)'}")
            replace = ask(
                "대체할 카테고리(엔터=삭제 취소): ",
                lambda text: service.check_replacement(name, text) if text else None,
            )
            if replace is None:
                print("[취소] 삭제하지 않았습니다.")
                return 0

    result = service.remove_category(raw, replace)
    if result.moved_transactions or result.moved_rules:
        print(
            f"[안내] '{result.name}' → '{result.replaced_by}' 로 변경: "
            f"거래 {result.moved_transactions}건, 반복 내역 규칙 {result.moved_rules}건"
        )
    print(f"[삭제 완료] category={result.name}")
    return 0


@log_execution
def cmd_update(args: argparse.Namespace, service: BudgetService) -> int:
    tx = service.update_transaction(
        args.id,
        date=args.date,
        tx_type=args.type,
        category=args.category,
        amount=args.amount,
        memo=args.memo,
        tags=args.tags,
    )
    print(f"[수정 완료] id={tx.id}")
    print(format_transactions([tx]))
    return 0


@log_execution
def cmd_delete(args: argparse.Namespace, service: BudgetService) -> int:
    tx = service.delete_transaction(args.id)
    print(f"[삭제 완료] id={tx.id} ({tx.date} {tx.type} {tx.category} {format_money(tx.amount)}원)")
    return 0


@log_execution
def cmd_export(args: argparse.Namespace, service: BudgetService) -> int:
    out = Path(args.out).expanduser()
    count = service.export_csv(out, month=args.month, date_from=args.date_from, date_to=args.date_to)
    print(f"[완료] {out} ({count} records)")
    return 0


@log_execution
def cmd_import(args: argparse.Namespace, service: BudgetService) -> int:
    result = service.import_csv(Path(args.src).expanduser())
    print(f"[완료] imported={result.imported}, skipped={result.skipped}")
    for problem in result.problems[:10]:
        print(f"  - 건너뜀: {problem}")
    if len(result.problems) > 10:
        print(f"  - ... 외 {len(result.problems) - 10}건")
    return 0


@log_execution
def cmd_backup(args: argparse.Namespace, service: BudgetService) -> int:
    target, count = service.backup(Path(args.out).expanduser())
    print(f"[백업 완료] {target} (파일 {count}개)")
    return 0


@log_execution
def cmd_recurring_add(args: argparse.Namespace, service: BudgetService) -> int:
    day = ask("매월 며칠(1~31): ", validate_day)
    tx_type, category, amount, memo, tags = ask_transaction_fields(service)
    rule = service.add_recurring(
        day=str(day), tx_type=tx_type, category=category, amount=amount, memo=memo, tags=tags
    )
    print(f"[저장 완료] id={rule.id} (매월 {rule.day}일 {rule.type} {rule.category} {format_money(rule.amount)}원)")
    return 0


@log_execution
def cmd_recurring_list(args: argparse.Namespace, service: BudgetService) -> int:
    rules = service.list_recurring()
    if not rules:
        print("[안내] 등록된 반복 내역이 없습니다. recurring add 로 등록하세요.")
        return 0
    rows = [
        (rule.id, f"매월 {rule.day}일", rule.type, rule.category, format_money(rule.amount), rule.memo, ",".join(rule.tags))
        for rule in rules
    ]
    print(format_table(
        ("ID", "주기", "타입", "카테고리", "금액", "메모", "태그"),
        rows,
        ("left", "left", "left", "left", "right", "left", "left"),
    ))
    return 0


@log_execution
def cmd_recurring_remove(args: argparse.Namespace, service: BudgetService) -> int:
    rule = service.remove_recurring(args.id)
    print(f"[삭제 완료] id={rule.id}")
    return 0


@log_execution
def cmd_recurring_apply(args: argparse.Namespace, service: BudgetService) -> int:
    created, skipped = service.apply_recurring(args.month)
    print(f"[완료] {args.month} 반복 내역 생성: created={created}, skipped={skipped}(이미 생성됨)")
    return 0


# ---------------------------------------------------------------------------
# 명령/옵션 정의
# ---------------------------------------------------------------------------

class KoreanArgumentParser(argparse.ArgumentParser):
    """옵션을 잘못 썼을 때도 '[오류] / [힌트]' 형식으로 출력한다."""

    def error(self, message: str) -> NoReturn:
        print_error(f"명령 형식이 올바르지 않습니다: {message}", f"사용 방법 확인: {self.prog} -help")
        raise SystemExit(2)


def _add_common(parser: argparse.ArgumentParser, *, top_level: bool = False) -> None:
    """모든 명령에 공통인 옵션: -help, -data-dir"""
    parser._optionals.title = "옵션"
    parser.add_argument("-h", "-help", "--help", action="help", help="사용 방법을 출력하고 종료합니다.")
    parser.add_argument(
        "-data-dir", "--data-dir",
        dest="data_dir",
        metavar="DIR",
        default=DEFAULT_DATA_DIR if top_level else argparse.SUPPRESS,
        help=f"저장 폴더 (기본값: {DEFAULT_DATA_DIR})",
    )


def _new_command(subparsers: argparse._SubParsersAction, name: str, summary: str, example: str) -> argparse.ArgumentParser:
    parser = subparsers.add_parser(
        name,
        help=summary,
        description=summary,
        epilog=f"예시:\n  {example}",
        add_help=False,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    _add_common(parser)
    return parser


def _new_group(parser: argparse.ArgumentParser) -> argparse._SubParsersAction:
    """하위 명령 묶음(budget, category, recurring). 하위 명령 없이 부르면 사용법을 보여 준다."""

    def show_help(args: argparse.Namespace, service: BudgetService) -> int:
        parser.print_help()
        return 0

    parser.set_defaults(handler=show_help)
    return parser.add_subparsers(title="하위 명령", metavar="<subcommand>")


def build_parser() -> argparse.ArgumentParser:
    parser = KoreanArgumentParser(
        prog=PROG,
        description="나만의 용돈 기입장 — 파일 기반 콘솔 가계부",
        epilog=(
            "예시:\n"
            f"  {PROG} add\n"
            f"  {PROG} list -limit 5\n"
            f"  {PROG} summary -month 2024-01 -top 3\n"
            f"  {PROG} <command> -help    각 명령의 자세한 사용법"
        ),
        add_help=False,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    _add_common(parser, top_level=True)
    commands = parser.add_subparsers(title="명령", metavar="<command>")

    # add
    p = _new_command(commands, "add", "거래를 추가합니다 (대화형 입력).", f"{PROG} add")
    p.set_defaults(handler=cmd_add)

    # list
    p = _new_command(commands, "list", "거래 목록을 최신순으로 출력합니다.", f"{PROG} list -limit 5")
    p.add_argument("-limit", "--limit", type=int, default=DEFAULT_LIMIT, metavar="N", help=f"출력할 건수 (기본값: {DEFAULT_LIMIT})")
    p.set_defaults(handler=cmd_list)

    # search
    p = _new_command(
        commands, "search", "조건에 맞는 거래를 최신순으로 검색합니다.",
        f"{PROG} search -from 2024-01-01 -to 2024-01-31 -category food -q 점심",
    )
    p.add_argument("-from", "--from", dest="date_from", metavar="YYYY-MM-DD", help="시작일")
    p.add_argument("-to", "--to", dest="date_to", metavar="YYYY-MM-DD", help="종료일")
    p.add_argument("-category", "--category", metavar="NAME", help="카테고리")
    p.add_argument("-type", "--type", metavar="TYPE", help="income 또는 expense")
    p.add_argument("-q", "--q", metavar="KEYWORD", help="메모에 포함된 키워드")
    p.add_argument("-tag", "--tag", metavar="TAG", help="태그")
    p.add_argument("-limit", "--limit", type=int, default=None, metavar="N", help="출력할 최대 건수 (기본값: 전체)")
    p.set_defaults(handler=cmd_search)

    # summary
    p = _new_command(
        commands, "summary", "월별 요약(총수입/총지출/잔액, 지출 TOP N, 예산 사용률)을 출력합니다.",
        f"{PROG} summary -month 2024-01 -top 3",
    )
    p.add_argument("-month", "--month", metavar="YYYY-MM", help="대상 월 (기본값: 이번 달)")
    p.add_argument("-top", "--top", type=int, default=DEFAULT_TOP, metavar="N", help=f"카테고리별 지출 상위 N개 (기본값: {DEFAULT_TOP})")
    p.set_defaults(handler=cmd_summary)

    # budget
    p = _new_command(commands, "budget", "월 예산을 설정/조회합니다.", f"{PROG} budget set -month 2024-01 -amount 500000")
    budget_commands = _new_group(p)
    p = _new_command(budget_commands, "set", "월 예산을 저장합니다.", f"{PROG} budget set -month 2024-01 -amount 500000")
    p.add_argument("-month", "--month", required=True, metavar="YYYY-MM", help="대상 월")
    p.add_argument("-amount", "--amount", required=True, metavar="금액", help="예산 금액(양수)")
    p.set_defaults(handler=cmd_budget_set)
    p = _new_command(budget_commands, "show", "저장된 예산을 조회합니다.", f"{PROG} budget show -month 2024-01")
    p.add_argument("-month", "--month", metavar="YYYY-MM", help="대상 월 (생략하면 전체)")
    p.set_defaults(handler=cmd_budget_show)

    # category
    p = _new_command(commands, "category", "카테고리를 관리합니다 (add/list/remove).", f"{PROG} category list")
    category_commands = _new_group(p)
    p = _new_command(category_commands, "add", "카테고리를 추가합니다 (대화형, -name 으로 바로 지정 가능).", f"{PROG} category add")
    p.add_argument("-name", "--name", metavar="NAME", help="카테고리명 (생략하면 입력을 받습니다)")
    p.set_defaults(handler=cmd_category_add)
    p = _new_command(category_commands, "list", "카테고리 목록을 출력합니다.", f"{PROG} category list")
    p.set_defaults(handler=cmd_category_list)
    p = _new_command(
        category_commands, "remove", "카테고리를 삭제합니다 (사용 중이면 -replace 로 대체 카테고리를 지정).",
        f"{PROG} category remove -name cafe\n  {PROG} category remove -name cafe -replace food",
    )
    p.add_argument("-name", "--name", metavar="NAME", help="카테고리명 (생략하면 입력을 받습니다)")
    p.add_argument("-replace", "--replace", metavar="NAME", help="사용 중인 거래와 반복 내역을 옮길 대체 카테고리")
    p.set_defaults(handler=cmd_category_remove)

    # update (옵션 방식으로 고정)
    p = _new_command(
        commands, "update", "거래를 수정합니다 (옵션으로 준 항목만 바뀝니다).",
        f"{PROG} update -id TX-000001 -amount 20000 -memo 저녁",
    )
    p.add_argument("-id", "--id", required=True, metavar="ID", help="수정할 거래 id (예: TX-000001)")
    p.add_argument("-date", "--date", metavar="YYYY-MM-DD", help="날짜")
    p.add_argument("-type", "--type", metavar="TYPE", help="income 또는 expense")
    p.add_argument("-category", "--category", metavar="NAME", help="카테고리")
    p.add_argument("-amount", "--amount", metavar="금액", help="금액(양수)")
    p.add_argument("-memo", "--memo", metavar="TEXT", help='메모 (지우려면 -memo "")')
    p.add_argument("-tags", "--tags", metavar="A,B", help='태그, 쉼표로 구분 (지우려면 -tags "")')
    p.set_defaults(handler=cmd_update)

    # delete
    p = _new_command(commands, "delete", "거래를 삭제합니다.", f"{PROG} delete -id TX-000001")
    p.add_argument("-id", "--id", required=True, metavar="ID", help="삭제할 거래 id (예: TX-000001)")
    p.set_defaults(handler=cmd_delete)

    # export
    p = _new_command(
        commands, "export", "조건에 맞는 거래를 CSV로 내보냅니다 (-month 또는 -from/-to 중 하나 이상 필수).",
        f"{PROG} export -out export.csv -month 2024-01",
    )
    p.add_argument("-out", "--out", required=True, metavar="CSV", help="저장할 CSV 파일 경로")
    p.add_argument("-month", "--month", metavar="YYYY-MM", help="대상 월")
    p.add_argument("-from", "--from", dest="date_from", metavar="YYYY-MM-DD", help="시작일")
    p.add_argument("-to", "--to", dest="date_to", metavar="YYYY-MM-DD", help="종료일")
    p.set_defaults(handler=cmd_export)

    # import
    p = _new_command(commands, "import", "CSV 파일의 거래를 일괄 등록합니다.", f"{PROG} import -from import.csv")
    p.add_argument("-from", "--from", dest="src", required=True, metavar="CSV", help="가져올 CSV 파일 경로")
    p.set_defaults(handler=cmd_import)

    # backup (보너스)
    p = _new_command(commands, "backup", "저장 파일을 타임스탬프가 붙은 zip으로 백업합니다.", f"{PROG} backup")
    p.add_argument("-out", "--out", default="./backups", metavar="DIR", help="백업 폴더 (기본값: ./backups)")
    p.set_defaults(handler=cmd_backup)

    # recurring (보너스)
    p = _new_command(commands, "recurring", "매월 반복되는 내역(월급/월세 등)을 관리합니다.", f"{PROG} recurring apply -month 2024-02")
    recurring_commands = _new_group(p)
    p = _new_command(recurring_commands, "add", "반복 내역 규칙을 등록합니다 (대화형 입력).", f"{PROG} recurring add")
    p.set_defaults(handler=cmd_recurring_add)
    p = _new_command(recurring_commands, "list", "반복 내역 규칙 목록을 출력합니다.", f"{PROG} recurring list")
    p.set_defaults(handler=cmd_recurring_list)
    p = _new_command(recurring_commands, "remove", "반복 내역 규칙을 삭제합니다.", f"{PROG} recurring remove -id RC-0001")
    p.add_argument("-id", "--id", required=True, metavar="ID", help="삭제할 규칙 id (예: RC-0001)")
    p.set_defaults(handler=cmd_recurring_remove)
    p = _new_command(
        recurring_commands, "apply", "해당 월에 반복 내역을 거래로 생성합니다 (중복 생성 없음).",
        f"{PROG} recurring apply -month 2024-02",
    )
    p.add_argument("-month", "--month", required=True, metavar="YYYY-MM", help="대상 월")
    p.set_defaults(handler=cmd_recurring_apply)

    return parser


# ---------------------------------------------------------------------------
# 실행
# ---------------------------------------------------------------------------

def _configure_logging(data_dir: Path) -> None:
    """실행 로그를 data/app.log 에 남긴다. (로그를 못 써도 프로그램은 계속 동작)"""
    try:
        handler = logging.FileHandler(data_dir / "app.log", encoding="utf-8")
    except OSError:
        return
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


@handle_errors
def run(args: argparse.Namespace, handler: Handler) -> int:
    """저장소를 준비하고 명령을 실행한다. 모든 오류는 @handle_errors가 처리한다."""
    data_dir = Path(args.data_dir).expanduser()
    service = BudgetService.open(data_dir)
    for notice in service.initialize():
        print(f"[안내] {notice}")
    _configure_logging(data_dir)
    return handler(args, service)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    handler: Handler | None = getattr(args, "handler", None)
    if handler is None:  # 명령 없이 실행하면 사용법을 보여 준다
        parser.print_help()
        return 0
    return run(args, handler)


if __name__ == "__main__":
    sys.exit(main())
