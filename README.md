# 나만의 용돈 기입장 (budget_app)

터미널에서 명령어로 쓰는 **파일 기반 콘솔 가계부**입니다.
수입·지출 기록, 수정/삭제, 검색, 월별 요약, 카테고리 관리, 예산 초과 경고, CSV 가져오기/내보내기를 지원합니다.

- Python 3.10 이상
- 표준 라이브러리만 사용 (별도 설치 없음)

> 코드를 처음 읽는 분은 [초보자를 위한 코드 설명서](코드설명서.md)를 먼저 보세요.
>
> **시연할 때는 [15. 시연 순서와 설명](#15-시연-순서와-설명)을 위에서부터 따라가면 됩니다.** 입력할 명령, 확인할 결과, 말할 내용이 단계별로 정리되어 있습니다.
>
> 이 구조를 재고 관리로 응용하는 계획은 [13. 확장 계획](#13-확장-계획-재고-수불-관리로-응용하기), 과제를 진행하며 바꾸고 고친 내용은 [14. 과제 진행 과정](#14-과제-진행-과정)에 있습니다.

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

등록되지 않은 카테고리를 입력하면 **그 자리에서 새로 만들 수 있습니다.** 입력을 중단하고 `category add`를 따로 실행할 필요가 없습니다.

```
  등록된 카테고리: food, transport, rent, salary, etc
카테고리: cafe
'cafe' 은(는) 등록되지 않은 카테고리입니다. 새로 만들까요? (y/n): y
[저장 완료] category=cafe
금액(양수): 4500
```

`n`을 누르면 만들지 않고 카테고리를 다시 묻습니다(오타로 엉뚱한 카테고리가 생기는 것을 막기 위한 확인입니다).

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
python -m budget_app category remove -name cafe -replace food   # 사용 중이면 대체 카테고리로 옮기고 삭제
```

사용 중인 카테고리는 그냥은 삭제되지 않습니다. `-replace`로 대체 카테고리를 주면, 해당 거래와 반복 내역 규칙을 한 번에 옮긴 뒤 삭제합니다.

```
$ python -m budget_app category remove -name cafe
[오류] 'cafe' 카테고리는 거래 2건, 반복 내역 규칙 1건에서 사용 중이라 삭제할 수 없습니다.
[힌트] 대체 카테고리를 지정하면 옮긴 뒤 삭제합니다. 예: category remove -name cafe -replace <다른 카테고리>

$ python -m budget_app category remove -name cafe -replace food
[안내] 'cafe' → 'food' 로 변경: 거래 2건, 반복 내역 규칙 1건
[삭제 완료] category=cafe
```

`-name` 없이 대화형으로 실행하면, 사용 중일 때 대체할 카테고리를 그 자리에서 물어봅니다(엔터만 치면 삭제 취소).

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
| 사용 중인 카테고리 삭제 | 기본은 삭제 차단. 대체 카테고리(`-replace`)를 주면 거래·반복 내역을 옮긴 뒤 삭제 (과제의 두 방식 모두 지원) |
| 입력 중 등록되지 않은 카테고리 | 새로 만들지 y/n으로 확인 후 바로 등록 (`add`, `recurring add` 공통) |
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
| dataclass | `models.py` 의 `Transaction`, `Budget`, `RecurringRule`, `MonthlySummary`, `CategoryRemoval`, `ImportResult` |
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

---

# 과제 수행 보고

## 9. 요구사항 충족 현황

| # | 요구사항 | 상태 | 구현 위치 / 비고 |
| --- | --- | --- | --- |
| 1 | 거래 추가(add) — 대화형 입력, 저장 후 id 출력 | 완료 | `cli.cmd_add`, `services.add_transaction` |
| 2 | 거래 목록(list) — 최신순, `-limit`(기본 10), 스트리밍 | 완료 | `services.list_latest` (`heapq.nlargest` + 제너레이터) |
| 3 | 거래 검색(search) — `-from/-to`, `-category`, `-type`, `-q`, `-tag` | 완료 | `services.iter_filtered`, `services.search` |
| 4 | 월별 요약(summary) — 총수입/총지출/잔액, TOP N, 데이터 없음 | 완료 | `services.summarize` |
| 5 | 예산(budget set) — 저장, summary에 사용률·초과 경고 | 완료 | `repository.BudgetStore`, `cli.cmd_summary` |
| 6 | 카테고리(category add/list/remove) — 사용 중이면 삭제 차단 또는 대체 카테고리 지정 | 완료 | `repository.CategoryStore`, `services.remove_category` |
| 7 | 거래 수정(update) — 옵션 방식, 없는 id 처리 | 완료 | `services.update_transaction` |
| 8 | 거래 삭제(delete) — 없는 id 처리 | 완료 | `services.delete_transaction` |
| 9 | 가져오기(import) — 처리 건수 출력 | 완료 | `services.import_csv` |
| 10 | 내보내기(export) — 기간 조건 필수 | 완료 | `services.export_csv` |
| - | 저장 파일 3개 이상 영구 저장 | 완료 | transactions / categories / budgets (+ recurring) `.jsonl` |
| - | 모든 명령 `-help` | 완료 | `cli._add_common` |
| - | 옵션 표기 `-` 통일 | 완료 | `-limit` 형식 기본, `--limit` 도 허용 |
| - | `-data-dir` 로 저장 폴더 변경 | 완료 | 명령 앞·뒤 어디에 써도 동작 |
| - | 초기 실행 시 파일 자동 생성 + 기본 카테고리(안 A) | 완료 | `services.initialize` |
| - | 입력 검증(날짜/금액/type/category) | 완료 | `services.validate_*` — add·update·import 공용 |
| - | dataclass 모델, 클래스 2개 이상 | 완료 | dataclass 6개, 저장소 클래스 5개, 서비스 클래스 1개 |
| - | 모듈 3개 이상 분리 | 완료 | 8개 모듈 (CLI / 서비스 / 저장소 / 모델 등) |
| - | 제너레이터 스트리밍 | 완료 | 파일은 `for line in file` + `yield` 로만 읽음 |
| - | 데코레이터 1개 이상 실제 적용 | 완료 | `@handle_errors`, `@log_execution` |
| - | 타입 힌트 | 완료 | 전 함수 |
| - | 스택트레이스 금지, 원인+힌트 출력 | 완료 | `decorators.handle_errors` |
| - | 종료 코드(정상 0 / 오류 0 아님) | 완료 | 0 / 1 / 2 |
| - | 표준 라이브러리만 사용 | 완료 | argparse, csv, json, heapq, zipfile 등 |
| 보너스 | 백업 | 완료 | `backup` → `backups/backup_YYYYMMDD_HHMMSS.zip` |
| 보너스 | 반복 내역 | 완료 | `recurring add/list/remove/apply` |
| 보너스 | 표 정렬 출력 | 완료 | `formatter.py` (한글 폭 계산) |
| 보너스 | 저장 원자성 | 완료 | `JsonlFile.rewrite` (임시 파일 + `os.replace`) |

## 10. 실행 결과 (검증 기록)

- 실행 환경: Python 3.13, Linux
- 실행일: 2026-12-13
- 빈 저장 폴더에서 시작해 아래 순서대로 실행한 실제 출력입니다. (대화형 입력값은 스크립트로 넣었고, 저장 폴더 경로는 `data`로 줄여 적었습니다.)

<details>
<summary>전체 실행 기록 펼치기</summary>

```text
$ python -m budget_app category list
[안내] 저장 파일을 새로 만들었습니다: data (transactions.jsonl, categories.jsonl, budgets.jsonl, recurring.jsonl)
[안내] 기본 카테고리를 만들었습니다: food, transport, rent, salary, etc
- food
- transport
- rent
- salary
- etc
(종료 코드: 0)

$ python -m budget_app add
날짜(YYYY-MM-DD, 엔터=오늘): 2024-13-40
[오류] 날짜 형식이 올바르지 않습니다 (YYYY-MM-DD).
[힌트] 예: 2024-01-15
날짜(YYYY-MM-DD, 엔터=오늘): 2024-01-15
타입(income/expense): expense
  등록된 카테고리: food, transport, rent, salary, etc
카테고리: food
금액(양수): 0
[오류] 금액은 0보다 큰 양수여야 합니다.
[힌트] 예: 15000 (지출도 양수로 입력하고, 타입을 expense로 지정합니다)
금액(양수): 15000
메모(선택): 점심
태그(쉼표로 구분, 없으면 엔터): meal
[저장 완료] id=TX-000001
(종료 코드: 0)

$ python -m budget_app add
날짜(YYYY-MM-DD, 엔터=오늘): 2024-01-14
타입(income/expense): income
  등록된 카테고리: food, transport, rent, salary, etc
카테고리: salary
금액(양수): 3000000
메모(선택): 
태그(쉼표로 구분, 없으면 엔터): 
[저장 완료] id=TX-000002
(종료 코드: 0)

$ python -m budget_app add
날짜(YYYY-MM-DD, 엔터=오늘): 2024-01-12
타입(income/expense): expense
  등록된 카테고리: food, transport, rent, salary, etc
카테고리: transport
금액(양수): 20000
메모(선택): 버스
태그(쉼표로 구분, 없으면 엔터): 
[저장 완료] id=TX-000003
(종료 코드: 0)

$ python -m budget_app add
날짜(YYYY-MM-DD, 엔터=오늘): 2024-01-05
타입(income/expense): expense
  등록된 카테고리: food, transport, rent, salary, etc
카테고리: rent
금액(양수): 150000
메모(선택): 월세
태그(쉼표로 구분, 없으면 엔터): fixed
[저장 완료] id=TX-000004
(종료 코드: 0)

$ python -m budget_app list -limit 3
ID        | 날짜       | 타입    | 카테고리  |      금액 | 메모 | 태그
----------+------------+---------+-----------+-----------+------+-----
TX-000001 | 2024-01-15 | expense | food      |    15,000 | 점심 | meal
TX-000002 | 2024-01-14 | income  | salary    | 3,000,000 |      |
TX-000003 | 2024-01-12 | expense | transport |    20,000 | 버스 |
(종료 코드: 0)

$ python -m budget_app search -from 2024-01-01 -to 2024-01-31 -type expense -q 점심
ID        | 날짜       | 타입    | 카테고리 |   금액 | 메모 | 태그
----------+------------+---------+----------+--------+------+-----
TX-000001 | 2024-01-15 | expense | food     | 15,000 | 점심 | meal

총 1건
(종료 코드: 0)

$ python -m budget_app update -id TX-000001 -amount 45000
[수정 완료] id=TX-000001
ID        | 날짜       | 타입    | 카테고리 |   금액 | 메모 | 태그
----------+------------+---------+----------+--------+------+-----
TX-000001 | 2024-01-15 | expense | food     | 45,000 | 점심 | meal
(종료 코드: 0)

$ python -m budget_app budget set -month 2024-01 -amount 500000
[저장 완료] 2024-01 예산 500,000원
(종료 코드: 0)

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
(종료 코드: 0)

$ python -m budget_app budget set -month 2024-01 -amount 200000
[저장 완료] 2024-01 예산 200,000원
(종료 코드: 0)

$ python -m budget_app summary -month 2024-01 -top 3
[2024-01 요약]
총 수입: 3,000,000원
총 지출: 215,000원
잔액: 2,785,000원
예산: 200,000원 (사용률 107.5%)
[경고] 예산을 15,000원 초과했습니다!

지출 TOP 3
1) rent 150,000원
2) food 45,000원
3) transport 20,000원
(종료 코드: 0)

$ python -m budget_app summary -month 1999-01
[1999-01 요약]
데이터 없음
(종료 코드: 0)

$ python -m budget_app export -out export.csv -month 2024-01
[완료] export.csv (4 records)
(종료 코드: 0)

$ python -m budget_app import -from export.csv
[완료] imported=4, skipped=0
(종료 코드: 0)

$ python -m budget_app category remove -name food
[오류] 'food' 카테고리는 거래 2건에서 사용 중이라 삭제할 수 없습니다.
[힌트] 대체 카테고리를 지정하면 옮긴 뒤 삭제합니다. 예: category remove -name food -replace <다른 카테고리>
(종료 코드: 1)

$ python -m budget_app delete -id TX-999999
[오류] id=TX-999999 거래를 찾을 수 없습니다 (없는 데이터).
[힌트] list 또는 search 명령으로 id를 확인하세요. 예: TX-000001
(종료 코드: 1)

$ python -m budget_app delete -id TX-000003
[삭제 완료] id=TX-000003 (2024-01-12 expense transport 20,000원)
(종료 코드: 0)

$ python -m budget_app export -out x.csv
[오류] export 는 기간 조건이 하나 이상 필요합니다.
[힌트] 예: export -out export.csv -month 2024-01  또는  export -out export.csv -from 2024-01-01 -to 2024-01-31
(종료 코드: 1)

```

</details>

### 확인한 핵심 결과

| 확인 항목 | 결과 |
| --- | --- |
| 잘못된 날짜(2024-13-40), 금액 0 입력 | 오류+힌트 출력 후 같은 항목 재입력 |
| list 최신순 | 2024-01-15 → 01-14 → 01-12 순서로 출력 |
| 예산 500,000원 / 지출 215,000원 | 사용률 43.0% |
| 예산 200,000원 / 지출 215,000원 | 사용률 107.5%, 초과 경고 출력 |
| 데이터 없는 달(1999-01) | `데이터 없음` |
| export → import 왕복 | 4건 내보내고 4건 그대로 가져옴 (skipped=0) |
| 사용 중 카테고리 삭제 | 차단, 종료 코드 1 |
| 없는 id 삭제 | `없는 데이터` 메시지, 종료 코드 1 |
| 기간 조건 없는 export | 오류, 종료 코드 1 |
| 모든 오류 상황 | 스택트레이스 없음 |

## 11. 과제 목표 정리 (스스로 설명하기)

### ① 파일 기반 저장으로 CRUD/검색/요약/입출력 구현

변수에 담은 데이터는 프로그램이 끝나면 사라지므로 파일에 저장합니다. JSONL은 한 줄이 거래 1건이라 **추가(Create)** 는 파일 끝에 한 줄을 붙이면 되고, **조회(Read)** 는 한 줄씩 읽으면 됩니다. **수정/삭제(Update/Delete)** 는 파일 중간만 고칠 수 없기 때문에, 바뀐 내용으로 파일 전체를 임시 파일에 다시 쓴 뒤 원본과 교체합니다.

### ② 계층(모델/저장소/서비스/CLI)의 책임

| 계층 | 책임 | 바뀌는 이유 |
| --- | --- | --- |
| 모델 `models.py` | 데이터의 모양 | 필드가 추가될 때 |
| 저장소 `repository.py` | 파일 읽기/쓰기 | 저장 형식(JSONL→CSV 등)이 바뀔 때 |
| 서비스 `services.py` | 검증·계산·규칙 | 업무 규칙이 바뀔 때 |
| CLI `cli.py` | 입력·출력 | 화면 문구나 명령이 바뀔 때 |

서비스에는 `print`/`input`이 없고, CLI는 파일을 직접 열지 않습니다. 그래서 한 곳을 고쳐도 다른 계층으로 변경이 번지지 않습니다.

### ③ 제너레이터로 스트리밍 처리하는 이유와 동작

```python
def iter_all(self) -> Iterator[Transaction]:
    for line_no, record in self._file.iter_records():
        yield Transaction.from_dict(record)
```

`return`은 결과를 전부 만들어 한 번에 돌려주지만, `yield`는 요청받을 때마다 한 건씩 내보내고 그 자리에서 멈춰 기다립니다. 따라서 거래가 100만 건이어도 메모리에는 지금 처리 중인 한 건만 올라갑니다. "최신순 N건"은 `heapq.nlargest(N, 제너레이터)`로 흘려보내면서 상위 N건만 기억하고, 검색은 조건에 맞는 건만 걸러낸 뒤 그 결과만 정렬합니다.

### ④ 데코레이터로 공통 관심사를 분리한 구조와 이유

```python
@handle_errors          # 바깥: 예외 → [오류]/[힌트] + 종료 코드
def run(args, handler): ...

@log_execution          # 안쪽: 실행 로그 + 실행 시간
def cmd_list(args, service): ...
```

오류 출력, 로그, 시간 측정은 모든 명령에 똑같이 필요합니다. 명령 함수마다 `try/except`를 복사하면 20곳을 고쳐야 하지만, 데코레이터로 한 곳에 모으면 **한 번만** 고치면 되고 명령 함수는 자기 일만 하게 됩니다. `log_execution`은 실패를 기록한 뒤 예외를 다시 던지고, 바깥의 `handle_errors`가 그것을 사용자용 메시지로 바꿉니다.

### ⑤ 타입 힌트의 이점 (실제 코드 예)

```python
def get(self, tx_id: str) -> Transaction | None: ...
def validate_amount(value: str | int) -> int: ...
```

- `-> Transaction | None`: "없으면 None이 온다"는 약속이 드러나서, 호출하는 쪽(`get_transaction`)이 None일 때 "없는 데이터" 오류를 내도록 빠뜨리지 않고 처리했습니다.
- `-> int`: 입력이 문자열("15,000")이든 숫자든 검증을 통과하면 항상 정수라는 것이 보장되어, 합계 계산 쪽에서는 형 변환을 신경 쓰지 않아도 됩니다.

## 12. 설계에서 신경 쓴 점

| 문제 | 선택한 해결 방법 |
| --- | --- |
| 과제 문서의 옵션 표기가 `-limit`과 `--limit`으로 섞여 있음 | 두 표기를 모두 등록해 어느 쪽이든 동작 |
| `-from`은 파이썬 예약어(`from`)라 `args.from`으로 읽을 수 없음 | `dest="date_from"`으로 이름 지정 |
| "최신순"과 "전체를 한 번에 읽지 않기"가 충돌 | `heapq.nlargest`로 상위 N건만 유지 |
| 수정/삭제 도중 프로그램이 꺼지면 파일이 깨질 수 있음 | 임시 파일에 다 쓴 뒤 `os.replace`로 교체 |
| import 도중 실패하면 일부만 들어갈 수 있음 | 기존 + 새 데이터를 임시 파일에 쓰고 한 번에 교체 |
| 삭제 후 id가 겹칠 수 있음 | "줄 수 + 1"이 아니라 "가장 큰 번호 + 1" |
| 한글이 섞이면 표가 어긋남 | `unicodedata.east_asian_width`로 화면 폭 계산 |
| 반복 내역을 두 번 실행하면 중복 생성 | 자동 생성 거래에 `auto:<규칙 id>` 태그를 붙여 확인 |
| 엑셀에서 저장한 CSV의 BOM | `utf-8-sig`로 읽어 BOM이 있어도 처리 |

---

# 확장 계획과 진행 과정

## 13. 확장 계획: 재고 수불 관리로 응용하기

> 이 절은 **계획**입니다. 2-1 과제 제출물은 과제 요구사항 그대로의 가계부이며, 아래 내용은 아직 구현하지 않았습니다. 구현할 때는 이 저장소가 아닌 별도 저장소에서 진행합니다.

### 13-1. 왜 재고 관리인가

가계부와 재고 수불 관리는 **"거래를 한 건씩 기록하고, 합산해서 현재 상태를 구한다"** 는 뼈대가 같습니다. 그래서 이 프로젝트의 구조를 거의 그대로 살릴 수 있습니다.

| 2-1 가계부 | 재고 수불 관리 |
| --- | --- |
| 수입 / 지출 | 입고 / 출고 |
| 카테고리 | 품목 (자재, 반제품, 완제품) |
| 금액 | 수량 × 단가 |
| 잔액 = 수입 - 지출 | 현재고 = 입고 - 출고 |
| 월별 요약 | 기간별 수불부 (기초, 입고, 출고, 기말) |
| 카테고리별 지출 TOP N | 품목별 재고금액 TOP N |
| 예산 초과 경고 | 안전재고 미달 경고 |
| 태그 | 로트 번호, 창고 위치 |
| CSV 가져오기 | 입출고 내역 일괄 등록 |
| 반복 내역 | 정기 입고 |

반대로 기업 재무·회계(복식부기)는 거래 모델 자체가 "전표 1건 + 차변/대변 여러 줄"로 바뀌어야 해서, 확장이 아니라 새로 만드는 일에 가깝습니다. 그래서 확장 방향을 재고 관리로 잡았습니다.

### 13-2. 현재 아키텍처

```mermaid
flowchart LR
    U["사용자<br/>(터미널)"] --> CLI["cli.py<br/>명령 해석 · 입력 · 출력"]
    CLI --> SVC["services.py<br/>검증 · 계산 · 규칙"]
    SVC --> REPO["repository.py<br/>파일 읽기/쓰기"]
    REPO --> F1[("transactions.jsonl")]
    REPO --> F2[("categories.jsonl")]
    REPO --> F3[("budgets.jsonl")]
    DEC["decorators.py<br/>오류 처리 · 실행 로그"] -.-> CLI
    MODEL["models.py<br/>Transaction · Budget"] -.-> SVC
    MODEL -.-> REPO
```

호출은 CLI → 서비스 → 저장소 한 방향입니다. 서비스에는 화면 코드가 없고, CLI는 파일을 직접 열지 않습니다.

### 13-3. 확장 아키텍처

```mermaid
flowchart LR
    subgraph IN["입력 경로"]
        A1["수동 입력<br/>(콘솔 / 웹 화면)"]
        A2["CSV 일괄 등록<br/>(발주서 · 입출고 내역)"]
        A3["작업일보<br/>(생산량 · 검사량 · 출하량)"]
    end
    subgraph CORE["서비스 계층 (규칙)"]
        V["공통 검증<br/>품목 · 수량 · 단가 · 날짜"]
        T["작업일보 변환<br/>생산 → 완제품 입고 + 자재 출고"]
        S["수불 처리<br/>현재고 · 마이너스 재고 확인"]
        E["재고 평가<br/>이동평균 단가 · 재고금액"]
    end
    subgraph OUT["조회 · 알림"]
        O1["현재고 · 재고금액"]
        O2["기간별 수불부"]
        O3["안전재고 미달 경고"]
    end
    subgraph STORE["저장소 계층"]
        D1[("입출고 내역")]
        D2[("품목 마스터")]
        D3[("안전재고 기준")]
    end
    A1 --> V
    A2 --> V
    A3 --> T --> V
    V --> S --> E
    S --> D1
    V -.-> D2
    E --> O1
    E --> O2
    S --> O3
    O3 -.-> D3
```

핵심은 두 가지입니다.

- **입력 경로가 늘어도 검증은 한 곳을 지납니다.** 지금 `add`, `update`, `import`가 같은 `validate_*` 함수를 쓰는 것과 같은 원칙입니다.
- **작업일보가 입출고 내역 역할을 합니다.** 생산량은 완제품 입고이면서 동시에 자재 출고이므로, 재고를 따로 입력하지 않아도 계산됩니다.

### 13-4. 데이터 모델 변화

| 현재 | 확장 후 | 바뀌는 내용 |
| --- | --- | --- |
| `Transaction` (type, date, amount, category, memo, tags) | `StockMovement` (type, date, item, qty, unit_price, lot, location, memo) | `amount` → `qty`와 `unit_price`로 분리, `type`은 in / out / adjust |
| 카테고리 (이름만) | `Item` (code, name, spec, unit, kind) | 품목 코드, 규격, 단위, 종류(자재/반제품/완제품) 추가 |
| `Budget` (month, amount) | `SafetyStock` (item, min_qty) | 월 단위 예산 → 품목 단위 최소 수량 |
| `MonthlySummary` (수입, 지출, 잔액) | `StockLedger` (기초, 입고, 출고, 기말, 재고금액) | 기초 재고를 이월해서 계산 |

### 13-5. 명령 변화

| 현재 명령 | 확장 후 | 비고 |
| --- | --- | --- |
| `add` | `in`, `out` | 입고와 출고를 나눠 입력 실수를 줄임 |
| `list`, `search` | 그대로 | 조건에 품목, 로트 추가 |
| `summary -month` | `ledger -month` | 수불부 출력 |
| (없음) | `stock` | 품목별 현재고와 재고금액 |
| `budget set` | `safety set -item <코드> -qty <수량>` | |
| `category add/list/remove` | `item add/list/remove` | 사용 중 품목 삭제 차단은 그대로 |
| `update`, `delete` | `adjust` | 지우지 않고 조정 내역을 추가 (이력 보존) |
| `import`, `export` | 그대로 | CSV 스키마만 변경 |

### 13-6. 새로 필요한 규칙

| 규칙 | 내용 | 가계부에 없던 이유 |
| --- | --- | --- |
| 마이너스 재고 처리 | 출고 수량이 현재고보다 많을 때 막을지, 허용하고 경고할지 결정 | 가계부는 잔액이 음수여도 기록 가능 |
| 재고 평가 방법 | 같은 품목이 다른 단가로 입고됐을 때 출고 단가 계산 (1차: 이동평균) | 가계부는 금액을 그대로 합산 |
| 조정 내역 | 실사 수량과 장부가 다를 때 원본을 고치지 않고 차이를 기록 | 가계부는 `update`/`delete`로 직접 수정 |
| 묶음 처리 | 작업일보 1건의 완제품 입고와 자재 출고는 함께 반영되거나 함께 취소 | 가계부 거래는 서로 독립 |
| 로트 추적 | 어느 입고분이 어느 출고로 나갔는지 로트별 잔량 관리 | 가계부는 추적 대상이 없음 |

### 13-7. 재사용 범위

| 모듈 | 재사용 | 내용 |
| --- | --- | --- |
| `errors.py`, `decorators.py`, `formatter.py` | 그대로 | 오류 양식, 로그, 표 출력은 주제와 무관 |
| `repository.py`의 `JsonlFile` | 그대로 | 한 줄씩 읽기, 원자적 교체 |
| `repository.py`의 저장소 클래스 | 일부 수정 | 파일 이름과 다루는 모델만 변경 |
| `models.py` | 다시 작성 | 13-4의 모델로 교체 |
| `services.py` | 구조 유지, 규칙 교체 | 검증 함수 추가, 수불·평가 계산 새로 작성 |
| `cli.py` | 구조 유지, 명령 교체 | 13-5의 명령으로 교체 |

### 13-8. 단계별 계획

| 단계 | 범위 | 완료 기준 |
| --- | --- | --- |
| 1 | 수량·단가 입출고, 현재고 조회 (파일 기반 콘솔) | `in` / `out` / `stock`이 동작하고 현재고가 맞음 |
| 2 | 품목 마스터, 안전재고 경고, 수불부 | 안전재고 미달 품목이 경고로 나옴 |
| 3 | 이동평균 평가, 조정 내역, 로트 | 재고금액이 계산되고 실사 조정 이력이 남음 |
| 4 | 저장소를 데이터베이스로, 화면을 웹으로 교체 | 서비스 계층은 그대로 두고 저장소와 화면만 교체됨 |
| 5 | BOM 기반 자재소요량, 구매필요수량 | 발주 수량을 넣으면 필요한 자재와 부족 수량이 나옴 |

4단계에서 저장소와 화면만 바꾸면 되는 것이 이 프로젝트에서 계층을 나눈 이유입니다. 5단계 이후의 생산일정 계획(설비·검사 능력 고려)은 "현재고가 정확하다"는 전제 위에서 계산되므로 가장 나중에 둡니다.

### 13-9. 한계와 주의

- 파일 기반 콘솔 프로그램은 한 사람이 한 PC에서 쓰는 범위까지입니다. 여러 사람이 동시에 입력하려면 4단계가 필요합니다.
- 공개 저장소에 올리는 예시 데이터(품목명, 수량, 단가)는 모두 가상의 값을 씁니다.

## 14. 과제 진행 과정

### 14-1. 진행 기록

| 일시 | 구분 | 내용 |
| --- | --- | --- |
| 2026-12-13 | 계획 | 과제 문서를 분석해 과제 가이드 작성. 저장 포맷(JSONL), 빈 카테고리 처리(안 A), update 방식(안 A), 사용 중 카테고리 삭제 차단을 결정 |
| 2026-12-13 | 확인 | 주제를 바꿀 수 있는지 검토 → 데이터 모델과 명령이 과제 문서에 고정되어 있어 가계부로 진행하기로 함 |
| 2026-12-13 15:48 | 구현 | 8개 모듈, 필수 10가지 기능과 보너스 4가지 구현 후 첫 커밋 (`29535ab`) |
| 2026-12-13 15:49 | 변경 | README가 사용 설명 위주라 보고서로 부족하다는 지적 → 요구사항 충족 현황, 실제 실행 결과, 과제 목표 정리, 설계 이유를 추가 (`49fe00a`) |
| 2026-12-13 15:55 | 추가 | 초보자를 위한 코드 설명서 작성, README 상단에 링크 추가 (`ce6a659`) |
| 2026-12-19 | 검토 | 영수증 사진으로 지출을 입력하는 기능 검토 (14-3) |
| 2026-12-19 | 검토 | 이전 과제(B1-3, 노코드 자동화)와 비교, 재무·회계 및 재고 관리로의 응용 가능성 검토 |
| 2026-12-19 | 추가 | 확장 계획(13절)과 진행 과정(14절)을 README에 추가 |
| 2026-12-19 | 수정 | 입력 도중 새 카테고리를 바로 만들 수 있게 변경 (14-2) |
| 2026-12-19 | 수정 | 사용 중인 카테고리를 대체 카테고리로 옮기고 삭제하는 `-replace` 옵션 추가 (14-2) |
| 2026-12-19 | 추가 | 시연 가이드(15절) 작성: 명령 순서, 입력값, 확인할 결과, 설명을 실제 실행으로 검증해 정리 |

### 14-2. 구현 과정에서 다룬 문제와 해결

| 문제 | 원인 | 해결 |
| --- | --- | --- |
| 과제 문서의 옵션 표기가 서로 다름 | 규칙은 `-limit`, 예시는 `--limit` | 두 표기를 모두 등록 |
| `-help`가 동작하지 않음 | argparse 기본값은 `-h`, `--help`뿐 | 기본 도움말을 끄고 `-h`, `-help`, `--help`를 직접 등록 |
| `-from` 값을 읽을 수 없음 | `from`이 파이썬 예약어 | `dest="date_from"`으로 이름 지정 |
| 옵션을 잘못 쓰면 영어 사용법과 함께 종료 | argparse의 기본 오류 출력 | `error()`를 재정의해 `[오류]` / `[힌트]` 형식으로 출력 |
| `-data-dir`을 명령 뒤에 쓰면 인식되지 않음 | 하위 명령은 상위 옵션을 모름 | 모든 하위 명령에 같은 옵션을 등록하되 기본값은 덮어쓰지 않게 설정 |
| "최신순"과 "전체를 한 번에 읽지 않기"의 충돌 | 정렬은 전체를 봐야 함 | `heapq.nlargest`로 상위 N건만 유지 |
| import 도중 실패하면 일부만 반영될 수 있음 | 한 줄씩 추가하는 방식 | 기존 + 새 데이터를 임시 파일에 쓴 뒤 한 번에 교체 |
| 입력이 중간에 끊기면 스택트레이스 출력 | `input()`의 `EOFError` 미처리 | `handle_errors`에서 `EOFError`, `KeyboardInterrupt`도 처리 |
| 저장 파일의 한 줄이 깨지면 스택트레이스 출력 | JSON 해석 오류 미처리 | 몇 번째 줄이 손상됐는지 알려 주는 오류로 변환 |
| `add` 도중 새 카테고리가 필요하면 입력을 중단하고 `category add` 후 처음부터 다시 해야 함 | 없는 카테고리는 오류만 내고 다시 묻도록 만들었음 | `ask_category()`를 추가해 "새로 만들까요? (y/n)" 확인 후 바로 등록. 한글 입력 상태의 `ㅛ`도 y로 인정 |
| 사용 중인 카테고리를 지우려면 거래를 `update`로 한 건씩 바꿔야 함 | 과제의 두 방식(삭제 차단 / 대체 카테고리 요구) 중 차단만 구현했음 | `category remove -replace <카테고리>` 추가. 거래와 반복 내역 규칙을 먼저 옮기고 마지막에 카테고리를 지워, 중간에 실패해도 없는 카테고리를 가리키는 거래가 생기지 않게 함 |

### 14-3. 검토했지만 넣지 않은 것

| 검토 항목 | 결론 | 이유 |
| --- | --- | --- |
| 영수증 사진으로 지출 입력 | 보류 | 사진에서 글자를 읽으려면 외부 서비스(AI API)나 별도 설치(OCR)가 필요해 "표준 라이브러리만" 제약과 맞지 않음. 넣는다면 선택 기능으로 분리 |
| 프로그램에서 직접 촬영 | 제외 | 웹캠 제어에 외부 라이브러리가 필요 |
| 폰에서 입력 | 대안 확인 | 폼으로 입력받은 응답을 CSV로 내려받으면 기존 `import`로 등록 가능 (코드 추가 없음) |
| 주제를 재고 관리로 변경 | 제외 | 필드, 출력 항목, CSV 스키마가 과제 문서와 달라짐. 별도 저장소에서 확장으로 진행 (13절) |

### 14-4. 남은 일

- [ ] Windows 환경에서 전체 명령 재실행 후 10절의 실행 환경 갱신
- [ ] 배운 점과 어려웠던 점(회고) 작성

---

# 시연 가이드

## 15. 시연 순서와 설명

VS Code의 터미널(PowerShell)에서 **위에서부터 순서대로** 입력하면 됩니다. 각 단계의 결과는 이 순서 그대로 실제 실행해 확인한 것입니다.

각 단계 끝의 번호는 그 단계가 뒷받침하는 **과제 목표**입니다.

| 번호 | 과제 목표 (스스로 설명할 수 있어야 하는 것) |
| --- | --- |
| ① | 파일 기반 저장으로 영구 저장하고 CRUD/검색/요약/입출력을 구현 |
| ② | 클래스/모듈 구조와 각 계층(모델/저장소/서비스/CLI)의 책임 |
| ③ | `yield` 제너레이터로 스트리밍 처리하는 이유와 동작 |
| ④ | 데코레이터로 공통 관심사(로그/예외/시간 측정)를 분리한 구조와 이유 |
| ⑤ | 타입 힌트로 입출력 계약을 명확히 했을 때의 이점 |

### 15-1. 시연 전 준비

```powershell
cd 2-1                       # 프로젝트 폴더로 이동 (README.md가 있는 곳)
python --version             # 3.10 이상인지 확인
Rename-Item data data_old    # data 폴더가 이미 있을 때만: 빈 상태에서 시작하기 위해 이름 변경
```

- 터미널 글자 크기를 키워 둡니다 (`Ctrl` + `+`).
- VS Code 왼쪽 탐색기에서 `budget_app` 폴더를 펼쳐 둡니다. 파일 8개가 보이는 것 자체가 ②의 근거입니다.

### 15-2. 한눈에 보는 순서

| 단계 | 명령 | 보여 주는 것 | 목표 |
| --- | --- | --- | --- |
| 1 | `python -m budget_app -help` | 전체 명령, `-help` 지원 | ② |
| 2 | `python -m budget_app category list` | 첫 실행 시 저장 파일·기본 카테고리 자동 생성 | ① |
| 3 | `python -m budget_app add` (일부러 틀리게) | 대화형 입력, 검증, 재입력 | ①④ |
| 4 | `python -m budget_app add` × 3 | 시연용 데이터 입력 | ① |
| 5 | `Get-Content data\transactions.jsonl -Encoding UTF8` | 영구 저장, JSONL 형식 | ① |
| 6 | `python -m budget_app list -limit 3` | 최신순, 스트리밍 | ③ |
| 7 | `python -m budget_app search ...` | 조건 검색 | ①③ |
| 8 | `python -m budget_app update -id TX-000001 -amount 45000` | 수정, 원자적 저장 | ① |
| 9 | `python -m budget_app delete -id TX-999999` | 없는 id, 종료 코드 | ④⑤ |
| 10 | `budget set` → `summary` | 예산, 사용률 | ① |
| 11 | `budget set`(낮게) → `summary` | 초과 경고 | ① |
| 12 | `python -m budget_app summary -month 1999-01` | 데이터 없음 | ① |
| 13 | `python -m budget_app add` (새 카테고리) | 입력 중 카테고리 생성 | ② |
| 14 | `category remove` → `-replace` | 사용 중 삭제 차단, 대체 카테고리 | ① |
| 15 | `export` → `import` | CSV 내보내기/가져오기 | ① |
| 16 | `Get-Content data\app.log -Encoding UTF8 -Tail 6` | 데코레이터가 남긴 실행 로그 | ④ |
| 17 | `backup`, `recurring` | 보너스 기능 | ① |
| 18 | 코드 열어 설명 | 제너레이터, 데코레이터, 타입 힌트, 계층 | ②③④⑤ |

시간이 부족하면 **1, 2, 3, 6, 9, 10, 11, 15, 18** 만 해도 필수 요구사항과 목표 5가지를 모두 보여 줄 수 있습니다.

### 15-3. 단계별 명령과 설명

#### 1단계. 사용법 확인 ②

```powershell
python -m budget_app -help
python -m budget_app list -help
```

- **확인:** 명령 12개 목록이 나오고, 명령별 `-help`에도 옵션 설명과 예시가 나온다.
- **설명:** "모든 명령이 `-help`를 지원합니다. 옵션은 과제 규칙대로 하이픈 1개(`-limit`)로 통일했고, 과제 예시에 나온 하이픈 2개(`--limit`)도 함께 받습니다."

#### 2단계. 첫 실행 — 저장 파일 자동 생성 ①

```powershell
python -m budget_app category list
```

- **확인:** `[안내] 저장 파일을 새로 만들었습니다`, `[안내] 기본 카테고리를 만들었습니다: food, transport, rent, salary, etc` 가 나오고, 탐색기에 `data` 폴더가 생긴다.
- **설명:** "저장 파일이 없으면 자동으로 만듭니다. 카테고리 파일이 비어 있을 때는 과제의 (안 A)를 골라 기본 카테고리를 자동 생성합니다. 저장 파일은 거래, 카테고리, 예산으로 나눠 3개 이상입니다."

#### 3단계. 거래 추가 — 일부러 틀리게 입력 ①④

```powershell
python -m budget_app add
```

| 질문 | 입력 | 결과 |
| --- | --- | --- |
| 날짜 | `2024-13-40` | 오류와 힌트가 나오고 날짜를 다시 물음 |
| 날짜 | `2024-01-15` | 통과 |
| 타입 | `expense` | |
| 카테고리 | `food` | |
| 금액 | `0` | 오류와 힌트가 나오고 금액을 다시 물음 |
| 금액 | `15000` | 통과 |
| 메모 | `점심` | |
| 태그 | `meal` | |

- **확인:** `[저장 완료] id=TX-000001`
- **설명:** "입력은 대화형입니다. 틀린 값을 넣으면 스택트레이스 대신 `[오류]` 원인과 `[힌트]` 해결 방법을 보여 주고, 처음부터가 아니라 **틀린 항목만** 다시 묻습니다. 저장이 끝나면 발급된 id를 출력합니다."

#### 4단계. 시연용 데이터 3건 추가 ①

`python -m budget_app add` 를 세 번 실행하고 아래처럼 입력합니다.

| 날짜 | 타입 | 카테고리 | 금액 | 메모 | 태그 | 발급 id |
| --- | --- | --- | --- | --- | --- | --- |
| `2024-01-14` | `income` | `salary` | `3000000` | `월급` | (엔터) | TX-000002 |
| `2024-01-12` | `expense` | `transport` | `20000` | `버스` | (엔터) | TX-000003 |
| `2024-01-05` | `expense` | `rent` | `150000` | `월세` | `fixed` | TX-000004 |

- **설명:** "수입도 지출도 금액은 양수로 넣고, 구분은 타입으로 합니다. 날짜를 일부러 뒤섞어 넣었는데, 다음 단계에서 최신순으로 정렬되는 것을 보겠습니다."

#### 5단계. 저장된 파일 확인 — 영구 저장 ①

```powershell
Get-Content data\transactions.jsonl -Encoding UTF8
```

- **확인:** 거래 4건이 한 줄에 1건씩 보인다. (VS Code 탐색기에서 파일을 클릭해 열어도 됩니다.)
- **설명:** "저장 포맷은 JSONL입니다. 한 줄이 거래 1건이고, 프로그램이 끝나도 이 파일에 남아 있어서 다음 실행 때 다시 읽습니다. 이것이 영구 저장입니다. 명령마다 프로그램이 새로 실행됐는데도 id가 이어서 발급된 것이 그 증거입니다."

#### 6단계. 목록 조회 — 최신순과 스트리밍 ③

```powershell
python -m budget_app list -limit 3
```

- **확인:** 입력 순서가 아니라 날짜순(01-15 → 01-14 → 01-12)으로 3건이 나온다.
- **설명:** "파일 전체를 한 번에 읽지 않습니다. 저장소가 `yield`로 한 줄씩 내보내고, `heapq.nlargest`가 지나가는 거래 중 최신 3건만 기억합니다. 거래가 100만 건이어도 메모리에는 3건만 올라갑니다. `-limit`을 생략하면 기본값 10입니다."

#### 7단계. 검색 ①③

```powershell
python -m budget_app search -from 2024-01-01 -to 2024-01-31 -type expense
python -m budget_app search -q 점심
python -m budget_app search -tag fixed
```

- **확인:** 차례로 3건, 1건(점심), 1건(월세)이 최신순으로 나온다.
- **설명:** "기간, 타입, 카테고리, 메모 키워드, 태그로 검색합니다. 조건을 안 주면 그 조건은 무시합니다. 검색도 제너레이터로 한 건씩 걸러 내고, 조건에 맞는 결과만 모아서 정렬합니다."

#### 8단계. 수정 ①

```powershell
python -m budget_app update -id TX-000001 -amount 45000
```

- **확인:** `[수정 완료] id=TX-000001` 과 함께 금액이 45,000으로 바뀐 내용이 나온다.
- **설명:** "update는 과제의 (안 A) 옵션 방식으로 고정했습니다. 옵션으로 준 항목만 바뀝니다. 파일 중간만 고칠 수 없어서 전체를 **임시 파일에 다시 쓴 뒤 원본과 교체**합니다. 쓰는 도중에 꺼져도 원본은 그대로 남습니다."

#### 9단계. 없는 id와 종료 코드 ④⑤

```powershell
python -m budget_app delete -id TX-999999
echo $LASTEXITCODE
python -m budget_app list -limit 1
echo $LASTEXITCODE
```

- **확인:** 첫 명령은 `[오류] id=TX-999999 거래를 찾을 수 없습니다 (없는 데이터).` 와 힌트가 나오고 종료 코드 `1`. 정상 명령 뒤에는 `0`.
- **설명:** "없는 id는 '없는 데이터'로 처리합니다. 오류는 한 곳, `@handle_errors` 데코레이터가 받아서 원인과 힌트로 바꿔 출력하고 종료 코드를 정합니다. 정상은 0, 오류는 0이 아닌 값입니다. 그리고 id로 찾는 함수의 반환 타입이 `Transaction | None`이라서, 없을 때의 처리를 빠뜨리지 않았습니다."

#### 10단계. 예산과 월별 요약 ①

```powershell
python -m budget_app budget set -month 2024-01 -amount 500000
python -m budget_app summary -month 2024-01 -top 3
```

- **확인:** 총 수입 3,000,000원 / 총 지출 215,000원 / 잔액 2,785,000원 / **예산 500,000원 (사용률 43.0%)** / 지출 TOP 3: rent 150,000 → food 45,000 → transport 20,000
- **설명:** "한 달의 거래를 한 번만 훑으면서 수입, 지출, 카테고리별 합계를 누적합니다. 예산이 설정되어 있으면 사용률을 함께 보여 줍니다. 예산도 `budgets.jsonl`에 영구 저장됩니다. 215,000 ÷ 500,000 = 43.0%입니다."

#### 11단계. 예산 초과 경고 ①

```powershell
python -m budget_app budget set -month 2024-01 -amount 200000
python -m budget_app summary -month 2024-01 -top 3
```

- **확인:** `예산: 200,000원 (사용률 107.5%)` 와 `[경고] 예산을 15,000원 초과했습니다!`
- **설명:** "같은 달에 예산을 다시 설정하면 덮어씁니다. 지출이 예산을 넘으면 경고 문구가 나옵니다."

#### 12단계. 데이터가 없는 달 ①

```powershell
python -m budget_app summary -month 1999-01
```

- **확인:** `데이터 없음`
- **설명:** "거래가 없는 달은 0원을 나열하지 않고 '데이터 없음'을 명확히 출력합니다."

#### 13단계. 입력 중 새 카테고리 만들기 ②

```powershell
python -m budget_app add
```

| 질문 | 입력 |
| --- | --- |
| 날짜 | `2024-01-20` |
| 타입 | `expense` |
| 카테고리 | `cafe` |
| 새로 만들까요? (y/n) | `y` |
| 금액 | `4500` |
| 메모 | `아메리카노` |
| 태그 | (엔터) |

- **확인:** `[저장 완료] category=cafe` 다음에 `[저장 완료] id=TX-000005`
- **설명:** "등록되지 않은 카테고리는 그대로 저장하지 않고, 만들지 확인한 뒤 등록합니다. 처음에는 오류만 내고 다시 묻게 했는데, 새 카테고리가 필요하면 입력을 중단해야 해서 불편했습니다. 그래서 고쳤습니다. 묻는 일은 CLI가 하고, 이름 검사와 저장은 서비스가 하므로 `category add` 명령과 같은 규칙이 적용됩니다."

#### 14단계. 카테고리 삭제 — 사용 중이면 차단, 대체 카테고리 ①

```powershell
python -m budget_app category remove -name cafe
python -m budget_app category remove -name cafe -replace food
python -m budget_app category list
```

- **확인:** 첫 명령은 `[오류] 'cafe' 카테고리는 거래 1건에서 사용 중이라 삭제할 수 없습니다.` 두 번째는 `[안내] 'cafe' → 'food' 로 변경: 거래 1건, 반복 내역 규칙 0건` 과 `[삭제 완료] category=cafe`
- **설명:** "사용 중인 카테고리를 그냥 지우면 그 거래가 없는 카테고리를 가리키게 되므로 막습니다. 과제가 제시한 두 방식, 삭제 차단과 대체 카테고리 요구를 모두 지원합니다. 거래를 먼저 옮기고 카테고리를 마지막에 지워서, 중간에 실패해도 데이터가 어긋나지 않습니다."

#### 15단계. CSV 내보내기와 가져오기 ①

```powershell
python -m budget_app export -out export.csv -month 2024-01
Get-Content export.csv -Encoding UTF8
python -m budget_app export -out x.csv
python -m budget_app import -from export.csv
```

- **확인:** `[완료] export.csv (5 records)` → CSV 내용(헤더 `date,type,category,amount,memo,tags` + 5줄) → 조건 없는 export는 `[오류] export 는 기간 조건이 하나 이상 필요합니다.` → `[완료] imported=5, skipped=0`
- **설명:** "export는 `-month` 또는 `-from`/`-to` 중 하나 이상이 필수입니다. CSV는 UTF-8에 헤더를 포함하고 스키마를 고정했습니다. import는 한 행씩 add와 **같은 검증 함수**로 검사해서, 틀린 행은 건너뛰고 skipped로 셉니다. 전체가 한 번에 반영되어, 도중에 실패하면 기존 데이터는 그대로입니다."
- **참고:** 같은 파일을 가져왔으므로 거래가 5건 늘어납니다(TX-000006 ~ TX-000010). 중복을 막지 않는 것은 README 4절에 명시한 정책입니다.

#### 16단계. 실행 로그 — 데코레이터의 결과 ④

```powershell
Get-Content data\app.log -Encoding UTF8 -Tail 6
```

- **확인:** `시작 cmd_import`, `완료 cmd_import (0.5ms)` 처럼 명령 이름, 성공/실패, 걸린 시간이 기록되어 있다(시간은 실행마다 다름). 15단계에서 일부러 실패시킨 export도 `실패 cmd_export ... AppError` 로 남아 있다.
- **설명:** "이 로그는 명령 함수 안에 쓴 코드가 아니라 `@log_execution` 데코레이터가 남긴 것입니다. 명령 함수 18개에 `@` 한 줄씩만 붙였습니다."

#### 17단계. 보너스 기능 ①

```powershell
python -m budget_app backup
python -m budget_app recurring add
python -m budget_app recurring apply -month 2024-02
python -m budget_app recurring apply -month 2024-02
python -m budget_app search -from 2024-02-01 -to 2024-02-29
```

`recurring add` 입력: 매월 며칠 `25` / 타입 `income` / 카테고리 `salary` / 금액 `3000000` / 메모 `월급` / 태그 `pay`

- **확인:** `[백업 완료] backups\backup_날짜_시각.zip (파일 4개)` → `[저장 완료] id=RC-0001` → 첫 apply는 `created=1, skipped=0` → 두 번째 apply는 `created=0, skipped=1` → 2024-02-25 월급 1건(태그 `pay,auto:RC-0001`)
- **설명:** "백업은 저장 파일을 타임스탬프가 붙은 zip으로 묶습니다. 반복 내역은 규칙을 등록해 두고 원하는 달에 거래로 만듭니다. 자동 생성된 거래에 `auto:RC-0001` 태그를 붙여 두기 때문에, 같은 달에 두 번 실행해도 중복으로 만들지 않습니다."

#### 18단계. 코드를 열어 설명 ②③④⑤

VS Code 탐색기에서 파일을 클릭해 엽니다. `Ctrl` + `F` 로 함수 이름을 찾으면 빠릅니다.

| 목표 | 열 파일 | 찾을 이름 | 설명 |
| --- | --- | --- | --- |
| ② 계층 | (탐색기의 `budget_app` 폴더) | 파일 8개 | "CLI → 서비스 → 저장소 한 방향으로만 부릅니다. `services.py`에는 `print`와 `input`이 없고, `cli.py`는 파일을 직접 열지 않습니다. 그래서 화면을 바꿔도 규칙은 그대로고, 저장 방식을 바꿔도 `repository.py`만 고치면 됩니다." |
| ② 모델 | `models.py` | `class Transaction` | "`@dataclass`로 거래 1건의 항목을 정의했습니다. id, type, date, amount, category는 필수이고 memo와 tags는 선택입니다." |
| ③ 제너레이터 | `repository.py` | `def iter_records` | "`for line in file`로 한 줄씩 읽고 `yield`로 한 건씩 내보냅니다. `return`은 전부 만들어 한 번에 돌려주지만, `yield`는 달라고 할 때마다 하나씩 주고 멈춥니다." |
| ③ 최신순 | `services.py` | `def list_latest` | "`heapq.nlargest`에 제너레이터를 그대로 넘깁니다. 전체를 목록으로 만들지 않고 상위 N건만 유지합니다." |
| ④ 예외 처리 | `decorators.py` | `def handle_errors` | "`try`로 원래 함수를 실행하고, 오류가 나면 종류별로 받아 `[오류]`/`[힌트]`를 출력한 뒤 종료 코드를 돌려줍니다. 예상하지 못한 오류도 스택트레이스 없이 처리합니다." |
| ④ 적용 위치 | `cli.py` | `@handle_errors`, `@log_execution` | "`run` 함수에 예외 처리, 모든 `cmd_` 함수에 실행 로그를 붙였습니다. 각 함수에 try/except를 복사하지 않고 한 곳에서 관리합니다." |
| ⑤ 타입 힌트 | `repository.py` | `def get` | "`-> Transaction | None`만 봐도 '없으면 None이 온다'는 약속이 보입니다. 그래서 호출하는 쪽이 None일 때 '없는 데이터' 오류를 내도록 처리했습니다." |
| ⑤ 타입 힌트 | `services.py` | `def validate_amount` | "`(value: str | int) -> int`. 입력이 문자열이든 숫자든, 통과하면 항상 정수라는 것이 보장됩니다." |
| ① 원자적 저장 | `repository.py` | `def rewrite` | "임시 파일에 전부 쓴 뒤 `os.replace`로 한 번에 교체합니다. 실패하면 임시 파일만 지우고 원본은 그대로 둡니다." |

### 15-4. 예상 질문과 답

| 질문 | 답 |
| --- | --- |
| 왜 CSV가 아니라 JSONL인가요? | 태그가 목록이라 JSONL은 그대로 저장되고, 한 줄이 완전한 1건이라 한 줄씩 읽는 스트리밍에 맞습니다. CSV는 엑셀과 주고받는 import/export에만 씁니다. |
| 검색은 정렬을 하는데 스트리밍이 맞나요? | 파일은 한 줄씩 읽고, 조건에 맞는 거래만 모아 정렬합니다. 파일 전체를 메모리에 올리지 않습니다. `-limit`을 주면 list처럼 상위 N건만 유지합니다. |
| id는 어떻게 만드나요? | 지금까지의 가장 큰 번호 + 1입니다. 줄 수로 만들면 삭제 후 번호가 겹칩니다. |
| 수정 중에 프로그램이 꺼지면요? | 임시 파일에 쓰는 중이었다면 원본이 그대로 남습니다. 교체는 마지막 한 번에 일어납니다. |
| 데코레이터를 안 쓰면 어떻게 되나요? | 명령 함수 18개에 같은 try/except와 시간 측정 코드를 반복해야 하고, 오류 문구 형식을 바꾸려면 18곳을 고쳐야 합니다. |
| 타입 힌트가 틀리면 실행이 안 되나요? | 실행은 됩니다. 타입 힌트는 실행을 막는 장치가 아니라, 읽는 사람과 편집기에게 주는 약속입니다. |
| 외부 라이브러리를 썼나요? | 쓰지 않았습니다. argparse, csv, json, heapq, zipfile, logging 등 표준 라이브러리만 사용했습니다. |
| 클래스는 몇 개인가요? | dataclass 6개(모델), 저장소 클래스 5개, 서비스 클래스 1개, 오류 클래스 1개입니다. |
| 같은 CSV를 두 번 가져오면요? | 두 번 등록됩니다. 규칙을 단순하게 유지하려는 선택이며 README에 명시했습니다. |
| 개선하고 싶은 점은요? | 여러 사람이 함께 쓰려면 저장소를 데이터베이스로 바꿔야 합니다. 계층을 나눠 두어서 `repository.py`만 교체하면 됩니다. 응용 방향은 13절의 재고 수불 관리입니다. |

### 15-5. 시연 중 문제가 생기면

| 증상 | 대처 |
| --- | --- |
| `No module named budget_app` | 프로젝트 폴더(README.md가 있는 곳)가 아닌 곳에서 실행했습니다. `cd`로 이동합니다. |
| `python`을 찾을 수 없음 | `py -m budget_app ...` 으로 실행합니다. |
| `Get-Content` 결과의 한글이 깨짐 | `-Encoding UTF8`을 붙였는지 확인합니다. 또는 VS Code에서 파일을 직접 엽니다. |
| id가 가이드와 다름 | 이전 데이터가 남아 있습니다. 15-1의 `Rename-Item data data_old` 후 다시 시작합니다. |
| 대화형 입력 중 잘못 들어감 | `Ctrl` + `C` 로 중단하면 저장되지 않습니다. 명령을 다시 실행합니다. |
| 시연 후 원래 데이터로 복구 | `Remove-Item -Recurse data` 후 `Rename-Item data_old data` |
