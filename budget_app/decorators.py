"""데코레이터 — 모든 명령에 공통인 기능(공통 관심사)을 한 곳에 모은다.

- handle_errors : 어떤 오류든 스택트레이스 대신 '[오류] 원인 / [힌트] 해결 방법'으로 출력하고
                  0이 아닌 종료 코드를 돌려준다.
- log_execution : 명령 이름, 성공/실패, 걸린 시간을 로그 파일(data/app.log)에 남긴다.
"""

from __future__ import annotations

import functools
import logging
import sys
import time
from collections.abc import Callable
from typing import ParamSpec, TypeVar

from .errors import AppError

P = ParamSpec("P")
R = TypeVar("R")

logger = logging.getLogger("budget_app")
logger.addHandler(logging.NullHandler())  # 로그 파일 설정 전에도 오류가 나지 않게


def print_error(message: str, hint: str = "") -> None:
    print(f"[오류] {message}", file=sys.stderr)
    if hint:
        print(f"[힌트] {hint}", file=sys.stderr)


def handle_errors(func: Callable[P, int]) -> Callable[P, int]:
    """예외를 사용자용 메시지와 종료 코드로 바꾼다."""

    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> int:
        try:
            return func(*args, **kwargs)
        except AppError as error:
            print_error(error.message, error.hint)
            return error.exit_code
        except KeyboardInterrupt:
            print()
            print_error("사용자가 실행을 중단했습니다 (Ctrl+C).", "저장 완료 메시지가 나오기 전이라면 저장되지 않았습니다.")
            return 130
        except EOFError:
            print()
            print_error("입력이 중간에 끝났습니다.", "명령을 다시 실행해 끝까지 입력하세요.")
            return 1
        except PermissionError as error:
            print_error(f"파일에 접근할 권한이 없습니다: {error.filename}", "파일이 다른 프로그램(엑셀 등)에서 열려 있는지, 폴더 권한을 확인하세요.")
            return 1
        except OSError as error:
            print_error(f"파일을 읽거나 쓸 수 없습니다: {error.strerror or error}", "경로가 올바른지, 디스크 공간과 폴더 권한을 확인하세요.")
            return 1
        except Exception as error:  # 예상하지 못한 오류도 스택트레이스 없이
            logger.exception("예상하지 못한 오류")
            print_error(f"예상하지 못한 문제가 발생했습니다: {type(error).__name__}: {error}", "입력값을 확인하고 다시 시도하세요. 자세한 내용은 data 폴더의 app.log에 기록됩니다.")
            return 1

    return wrapper


def log_execution(func: Callable[P, R]) -> Callable[P, R]:
    """실행 로그와 실행 시간을 기록한다."""

    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        started = time.perf_counter()
        logger.info("시작 %s", func.__name__)
        try:
            result = func(*args, **kwargs)
        except BaseException as error:
            elapsed_ms = (time.perf_counter() - started) * 1000
            logger.warning("실패 %s (%.1fms) %s: %s", func.__name__, elapsed_ms, type(error).__name__, error)
            raise
        elapsed_ms = (time.perf_counter() - started) * 1000
        logger.info("완료 %s (%.1fms)", func.__name__, elapsed_ms)
        return result

    return wrapper
