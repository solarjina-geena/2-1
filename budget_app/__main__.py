"""`python -m budget_app` 의 시작점."""

import sys

from .cli import main

if __name__ == "__main__":
    # main()이 돌려준 숫자가 종료 코드가 된다. (정상 0 / 오류 0이 아닌 값)
    sys.exit(main())
