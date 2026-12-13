# 나만의 용돈 기입장 (budget_app)

터미널에서 명령어로 쓰는 **파일 기반 콘솔 가계부**입니다.
수입·지출 기록, 수정/삭제, 검색, 월별 요약, 카테고리 관리, 예산 초과 경고, CSV 가져오기/내보내기를 지원합니다.

- Python 3.10 이상
- 표준 라이브러리만 사용 (별도 설치 없음)

## 1. 실행 방법

프로젝트 최상위 폴더(이 README가 있는 폴더)에서 실행합니다.

```bash
python -m budget_app <command> [options]
python -m budget_app -help            # 전체 사용법
python -m budget_app <command> -help  # 명령별 사용법
```

처음 실행하면 `./data` 폴더와 저장 파일, 기본 카테고리가 자동으로 만들어집니다.

### 옵션 표기

옵션은 대시 1개(`-limit`, `-month`, `-help`)로 통일했습니다. 대시 2개(`--limit`, `--month`)로 써도 똑같이 동작합니다.

### 저장 폴더 바꾸기

```bash
python -m budget_app -data-dir ./my_data list
```

## 2. 저장 파일 위치/형식

기본 저장 폴더는 `./data` 이며 형식은 **JSONL**(한 줄 = 데이터 1건, UTF-8)입니다.

| 파일 | 내용 | 한 줄 예시 |
| --- | --- | --- |
| `data/transactions.jsonl` | 거래 내역 | `{"id": "TX-000001", "type": "expense", "date": "2024-01-15", "amount": 15000, "category": "food", "memo": "점심", "tags": ["meal"]}` |
| `data/categories.jsonl` | 카테고리 | `{"name": "food"}` |
| `data/budgets.jsonl` | 월 예산 | `{"month": "2024-01", "amount": 500000}` |
| `data/recurring.jsonl` | 반복 내역 규칙(보너스) | `{"id": "RC-0001", "day": 25, "type": "income", "category": "salary", "amount": 3000000, "memo": "월급", "tags": []}` |
| `data/app.log` | 실행 로그(명령, 성공/실패, 실행 시간) | |

## 3. 주요 명령 예시

### 거래 추가 (대화형)

```
$ python -m budget_app add
날짜(YYYY-MM-DD, 엔터=오늘): 2024-01-15
타입(income/expense): expense
  등록된 카테고리: food, transport, rent, salary, etc
카테고리: food
금액(양수): 15000
메모(선택): 점심
태그(쉼표로 구분, 없으면 엔터): meal
[저장 완료] id=TX-000001
```

잘못 입력하면 `[오류]`와 `[힌트]`를 보여 주고 같은 항목을 다시 묻습니다.

### 목록 / 검색

```bash
python -m budget_app list -limit 5
python -m budget_app search -from 2024-01-01 -to 2024-01-31 -category food
python -m budget_app search -type expense -q 점심
python -m budget_app search -tag meal
```

결과는 항상 최신순(날짜가 같으면 나중에 등록한 것 먼저)입니다. `list`의 `-limit` 기본값은 10입니다.

### 월별 요약 / 예산

```
$ python -m budget_app budget set -month 2024-01 -amount 500000
[저장 완료] 2024-01 예산 500,000원

$ python -m budget_app summary -month 2024-01 -top 3
[2024-01 요약]
총 수입: 3,000,000원
총 지출: 215,000원
잔액: 2,785,000원
예산: 500,000원 (사용률 43.0%)

지출 TOP 3
1) rent 150,000원
2) food 45,000원
3) transport 20,000원
```

- 지출이 예산을 넘으면 `[경고] 예산을 ...원 초과했습니다!`, 80% 이상이면 `[주의]` 문구가 나옵니다.
- 거래가 없는 달은 `데이터 없음`을 출력합니다.
- `budget show` 로 저장된 예산을 볼 수 있습니다.

### 카테고리 관리

```bash
python -m budget_app category list
python -m budget_app category add              # 카테고리명을 입력받음
python -m budget_app category add -name cafe   # 바로 지정
python -m budget_app category remove -name cafe
```

### 수정 / 삭제

```bash
python -m budget_app update -id TX-000001 -amount 20000 -memo 저녁
python -m budget_app update -id TX-000001 -tags ""        # 태그 지우기
python -m budget_app delete -id TX-000001
```

없는 id는 `[오류] id=TX-999999 거래를 찾을 수 없습니다 (없는 데이터).` 로 처리합니다.

### 가져오기 / 내보내기

```
$ python -m budget_app export -out export.csv -month 2024-01
[완료] export.csv (12 records)

$ python -m budget_app export -out q1.csv -from 2024-01-01 -to 2024-03-31

$ python -m budget_app import -from import.csv
[완료] imported=5, skipped=0
```

`export` 는 `-month` 또는 `-from`/`-to` 중 하나 이상이 필수입니다.

## 4. import/export CSV 스키마

공통: UTF-8, 첫 줄은 헤더.

| column | required | 설명 |
| --- | --- | --- |
| date | Y | YYYY-MM-DD |
| type | Y | income / expense |
| category | Y | 등록된 카테고리 |
| amount | Y | 양수 정수 |
| memo | N | 문자열 |
| tags | N | 쉼표(,) 구분 문자열 |

```csv
date,type,category,amount,memo,tags
2024-01-15,expense,food,15000,점심,"meal,lunch"
2024-01-14,income,salary,3000000,,
```

import 규칙
- 형식이 틀린 행(날짜 오류, 0 이하 금액, 잘못된 타입, 등록되지 않은 카테고리)은 **건너뛰고** `skipped`로 세며, 몇 번째 줄이 왜 빠졌는지 출력합니다.
- 올바른 행은 모두 새 id를 받아 등록됩니다(같은 파일을 두 번 가져오면 두 번 등록됩니다).
- 전체가 한 번에 반영됩니다. 도중에 실패하면 기존 데이터는 그대로입니다.

## 5. 이 프로젝트에서 고정한 정책

| 항목 | 선택 |
| --- | --- |
| 저장 포맷 | JSONL |
| 카테고리 파일이 비어 있을 때 | (안 A) 기본 카테고리 자동 생성: food, transport, rent, salary, etc |
| update 방식 | (안 A) 옵션 기반: `update -id <id> [-date] [-type] [-category] [-amount] [-memo] [-tags]` |
| 사용 중인 카테고리 삭제 | 삭제를 막고 안내 메시지 출력 |
| 금액 | 양수 정수 |
| 종료 코드 | 정상 0 / 실행 오류 1 / 명령 형식 오류 2 |

## 6. 구조

```
budget_app/
├── __main__.py     python -m budget_app 의 시작점
├── cli.py          CLI: 명령/옵션 해석, 대화형 입력, 화면 출력
├── services.py     서비스: 입력 검증, 검색, 요약 계산, 예산, import/export
├── repository.py   저장소: JSONL 파일 읽기/쓰기
├── models.py       모델: Transaction, Budget 등 dataclass
├── decorators.py   공통 기능: 예외 처리, 실행 로그/시간 측정
├── formatter.py    표 정렬 출력
└── errors.py       AppError (원인 + 해결 힌트)
```

호출 방향은 **CLI → 서비스 → 저장소 → 파일** 한 방향입니다.

| 요구사항 | 구현 위치 |
| --- | --- |
| 제너레이터 스트리밍 | `repository.py` 의 `JsonlFile.iter_records`, `TransactionRepository.iter_all` / `services.py` 의 `iter_filtered` (모두 `yield`로 한 건씩 처리). 최신순 N건은 `heapq.nlargest`로 상위 N건만 메모리에 유지 |
| 데코레이터 | `decorators.py` 의 `@handle_errors`(스택트레이스 대신 원인+힌트, 종료 코드), `@log_execution`(실행 로그·시간). `cli.py` 의 `run`과 모든 `cmd_*` 함수에 적용 |
| 타입 힌트 | 모든 함수의 인자와 반환값 |
| dataclass | `models.py` 의 `Transaction`, `Budget`, `RecurringRule`, `MonthlySummary`, `ImportResult` |
| 원자적 저장 | `repository.py` 의 `JsonlFile.rewrite` — 임시 파일에 모두 쓴 뒤 `os.replace`로 교체 |

## 7. 보너스 기능

```bash
# 백업: 저장 파일을 타임스탬프가 붙은 zip으로 묶음 → backups/backup_20240115_093000.zip
python -m budget_app backup

# 반복 내역: 월급/월세 등록 후 특정 월에 자동 생성
python -m budget_app recurring add
python -m budget_app recurring list
python -m budget_app recurring apply -month 2024-02
python -m budget_app recurring remove -id RC-0001
```

- 반복 내역으로 만들어진 거래에는 `auto:RC-0001` 태그가 붙으며, 같은 달에 `apply`를 다시 실행해도 중복으로 만들지 않습니다.
- 31일처럼 그 달에 없는 날짜는 말일로 처리합니다.
- 목록/검색 결과는 한글 폭을 고려해 표로 정렬됩니다(외부 라이브러리 없음).
- update/delete/import는 임시 파일 + rename 방식으로 저장합니다.

## 8. 오류 처리

```
$ python -m budget_app delete -id TX-999999
[오류] id=TX-999999 거래를 찾을 수 없습니다 (없는 데이터).
[힌트] list 또는 search 명령으로 id를 확인하세요. 예: TX-000001
```

모든 오류는 스택트레이스 없이 **원인 + 해결 힌트**로 출력하고, 0이 아닌 종료 코드로 끝납니다.

종료 코드 확인: PowerShell `echo $LASTEXITCODE` / Mac·Linux `echo $?`
