"""budget_app — 파일 기반 콘솔 가계부(용돈 기입장).

계층 구조
    cli.py        사용자와 대화 (명령/옵션 해석, input, print)
    services.py   규칙 (검증, 요약 계산, 예산, import/export)
    repository.py 파일 입출력 (JSONL, 제너레이터, 원자적 저장)
    models.py     데이터 구조 (dataclass)
"""

__version__ = "1.0.0"
