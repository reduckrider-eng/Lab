# 코드 리뷰 2 — 골드 회원 금액 (review-diff, 비교 기준 baseline-2, 2026-12-22)

**필수 수정: 없음.**

- 약속한 범위: 지켰다. `[범위] 통과 — baseline-2 뒤 수정 파일 5개 중 5개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`
- 기능: `[회귀 테스트] 6개 중 6개 통과` · `[재현 테스트] 3개 중 3개 통과`
- 요청 완료: 완료 조건 두 가지를 채웠다.

리뷰어는 읽기 전용이라 `--label after`를 다시 실행하지 않았다. `check.py 2`, `[범위]` 함수, `check.py all`을 실행했고 측정값은 저장된 파일에서 읽었다.

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 참고 | 완료 조건 1: 골드 금액이 P1~P4대로 같다 | 장바구니 3,920원 → 3,910원, 합계 7,840원 → 7,820원 | `measure-before.json` · `measure-after.json` |
| 참고 | 완료 조건 2: 설정 한 곳만 바꾸면 다섯 화면이 따라간다 | 2/5 → 5/5, 설정 참조 2 → 1곳, 하드코딩 3 → 0곳 | `catalog/pricing.py:8`, G1 · G2 |
| 참고 | 제약 1~4 | 위반 없음. `bakery/settings.py`는 10% 그대로 | `catalog/pricing.py:13-16`, `templates/partials/header_extra.html:11` |
| 참고 | 다른 문제 | 문제 1 회귀 7/7 · 재현 1/1, 문제 3 회귀 9/9 · 재현 0/2(고치기 전) | `check.py all` |
| 참고 | 새 파일 | `catalog/pricing.py`를 커밋에서 빠뜨리면 import 오류가 난다 | `git status` |
| 참고 | 설정을 읽는 범위 | 모든 화면이 `MEMBER_DISCOUNT_RATES[tier]`를 읽는다. 키가 빠지면 모든 화면이 오류 | `catalog/context_processors.py:14` |
| 참고 | 테스트가 직접 보지 않는 경우 | 정가 4,355원의 골드 장바구니 단가, 예약 완료 화면의 배너(코드상 맞을 것 — 추측) | `test_2_problem.py:19`, `test_2_features.py:43-53` |

## 두 번째 리뷰 (requesting-code-review 절차, baseline-2..fixed-2, 2026-12-22)

**결론: 병합해도 된다. 필수 수정: 없음.**

`check.py 2`(회귀 6/6 · 재현 3/3 · 그 밖 1/1)와 `check.py all`을 실행했다. `--label after`, `[범위]`, 뮤테이션은 실행하지 않았다.

| 구분 | 항목 | 내용 | 근거 |
|---|---|---|---|
| 참고 | 옛 주문 화면 | 할인율을 바꾸면 배너는 새 비율, 주문 금액은 저장된 값이다(코드로 판단). 허용 여부는 운영팀 판단 | `catalog/shop_views.py:92-94`, `header_extra.html:11` |
| 참고 | 테스트가 직접 보지 않는 경우 | 골드 장바구니의 버림 경계(4,355원) | `test_2_problem.py:19-25` |
| 참고 | 설정 키 누락 | 모든 화면이 설정을 읽어 키가 빠지면 픽업 화면도 오류. 지금은 두 키가 있다 | `catalog/context_processors.py:14` |
