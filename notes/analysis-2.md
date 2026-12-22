# 원인 분석 2 — 골드 회원 금액이 화면마다 다르다

기준 코드는 지금 작업 폴더의 고치기 전 코드다. git이 dubious ownership으로 실패해 `baseline-2` 태그와는 대조하지 못했다. 코드의 화면 값은 1단계 측정(`harness/results/2/measure-repro.json`)과 맞는다.

## 1. 따라간 길 — 주소에서 모델까지

`bakery/urls.py:4` 가 `catalog.urls` 를 연결한다.

| 화면 | 주소 (`catalog/urls.py`) | 회원가를 계산하는 곳 | 템플릿 | 할인율을 어디서 |
|---|---|---|---|---|
| 목록 | `products/` (9줄) → `views.product_list` | `catalog/templatetags/member.py:14-18` | `templates/catalog/product_list.html:22` | 설정 (`member.py:16`) |
| 상세 | `products/<slug>/` (10줄) → `shop_views.product_detail` | `catalog/shop_views.py:17-19` | `templates/catalog/product_detail.html:9` | 설정 (`shop_views.py:17`) |
| 장바구니 | `cart/` (12줄) → `shop_views.cart_view` | `catalog/shop_views.py:68-73` | `templates/catalog/cart.html:13,15,20` | 직접 적은 `0.9`, 반올림 |
| 주문 | `order/` (15줄) → `shop_views.order_create` | `catalog/shop_views.py:91-97` | `templates/catalog/order_complete.html:12,14,19` (저장한 값) | 직접 적은 `0.9`, 버림 |
| 배너 | 모든 화면 (`templates/base.html:57`) | 계산 없음 | `templates/partials/header_extra.html:11` | 직접 적은 `10%` |

- 설정값: `bakery/settings.py:69` `MEMBER_DISCOUNT_RATES = {"basic": 0, "gold": 10}`
- 등급: 세션 `member_tier`. 화면 공통 값은 `catalog/context_processors.py:6-13` 이 넘긴다(`bakery/settings.py:43` 에 등록).
- 표시 형식: `catalog/templatetags/bakery_format.py:8-12` `won` — 계산에는 관여하지 않는다.
- 모델: `catalog/models.py:131-132` 의 `unit_price` · `line_total` 은 주문할 때의 값을 저장할 뿐이다.

## 2. 원인과 잰 값의 대조

원인: 회원가 계산이 한 곳에 있지 않다. 네 곳이 따로 계산하고 배너는 문구를 직접 적었다. 이 중 장바구니만 끝자리를 반올림한다.

### 지금 설정 (10%), 4,350원 × 2개

| 화면 | 코드대로 계산 | 잰 값 |
|---|---|---|
| 목록 | 4350 × 90 // 100 = 3915 → 3910 | 3,910원 |
| 상세 | 같은 식 → 3910 | 3,910원 |
| 장바구니 | `Decimal(4350 * 0.9)` = 3915 → 10원 단위 ROUND_HALF_UP → 3920, × 2 = 7840 | 3,920원 / 7,840원 |
| 주문 | `int(4350 * 0.9) // 10 * 10` = 3910, × 2 = 7820 | 7,820원 |
| 배너 | 고정 문구 | 「골드 회원 10% 할인」 |

### 설정을 15%로 덮어쓴 때

| 화면 | 코드대로 계산 | 잰 값 | 설정을 따르나 |
|---|---|---|---|
| 목록 | 4350 × 85 // 100 = 3697 → 3690 | 3,690원 | 따름 |
| 상세 | 같은 식 → 3690 | 3,690원 | 따름 |
| 장바구니 | `0.9` 고정 → 3920 | 3,920원 | 안 따름 |
| 주문 | `0.9` 고정 → 3910 | 3,910원 | 안 따름 |
| 배너 | `10%` 고정 | 10% 문구 | 안 따름 |

- 설정 반영 화면 2/5, 설정 참조 2곳(`shop_views.py:17`, `member.py:16`), 하드코딩 3곳(`shop_views.py:70`, `:92`, `header_extra.html:11`), 15%로 바꿀 곳 4곳(설정 1 + 화면 3) — 잰 값이 모두 설명된다.
- 장바구니가 틀리는 정가: 할인한 값의 일의 자리가 5 이상일 때다. seed의 무작위 정가는 50원 단위(`catalog/seeding.py:92`)라, 50원의 홀수 배(예: 4,350원)는 90% 값이 5로 끝나 장바구니가 10원 비싸다. 5,000원 · 2,990원은 지금도 맞는다.
- 주문의 `int(price * 0.9)` 는 10%에서 규칙과 같은 값을 낸다. 지금 틀린 것은 아니고, 설정을 바꾸면 틀린다.

## 3. 방법 두 가지

공통: 장바구니 · 주문의 `0.9` 를 없애고, 배너 할인율은 `context_processors.member` 가 넘긴다. 할인율 설정을 읽는 곳은 1곳으로 모은다.

| | A. 새 모듈 `catalog/pricing.py` (추천) | B. 기존 필터 파일 `templatetags/member.py` 에 계산을 모음 |
|---|---|---|
| 바꾸는 파일 | 5개 (`pricing.py` 새로, `shop_views.py`, `member.py`, `context_processors.py`, `header_extra.html`) | 4개 (`pricing.py` 만 빠짐) |
| 화면 값 (10%) | 장바구니 단가 · 줄 금액 · 합계만 바뀜. 나머지는 같음(예상) | 같음(예상) |
| 영향 | 목록 · 상세 · 장바구니 · 주문 · 모든 화면의 머리글 | 같음 |
| 제약 1 · 2 | 지킬 수 있음. 계산과 버림 규칙이 화면 코드 밖에 있음 | 설정은 1곳이지만 버림 규칙이 템플릿 도구 파일에 남음 |
| 구조 | 뷰 · 필터 · 공통 값이 한 모듈을 씀 | 뷰와 공통 값이 템플릿 필터를 import 함 |
| 테스트 | C1 · G1 · G2와 화면 회귀 테스트로 확인 가능 | 같음 |

한 곳씩 식만 고치는 방법(뷰마다 설정을 읽음)은 설정 참조가 여러 곳이 되어 G2를 통과하지 못하고 제약 2에 어긋나 제외했다.

추천은 A다. 가격 규칙은 화면 도구가 아니라 업무 규칙이므로 따로 두는 편이 읽기 쉽다. 두 방법 모두 아직 실행해 보지 않았다.

A의 모양 (설계이며 코드는 고치지 않았다):

- `discount_rate(tier)` — `settings.MEMBER_DISCOUNT_RATES[tier]` 를 읽는 유일한 곳
- `member_price(price, tier)` — 일반 등급이면 정가 그대로, 그 밖에는 할인 후 10원 미만 버림

### 위험

- **일반 등급에 버림을 적용하면 P1이 깨진다.** 지금 식(`member.py:17-18`, `shop_views.py:18-19`)은 할인율 0%여도 일의 자리를 버린다. 지금은 일반 등급에 회원가 칸이 없어 드러나지 않지만, 장바구니 · 주문이 같은 함수를 쓰면 4,355원이 4,350원이 된다. 일반 등급은 정가를 그대로 돌려줘야 한다.
- 함수 하나를 다섯 화면이 함께 쓰므로 그 함수의 실수는 모든 화면에 퍼진다.
- 배너 문구는 설정에서 읽되 「골드 회원 N% 할인」 형식과 화면 구성은 그대로 둔다(제약 4).
- 이미 저장된 주문은 다시 계산하지 않는다. 할인율을 바꾼 뒤 옛 주문 화면은 옛 금액과 새 배너가 함께 보인다(업무 규칙에 정한 것 없음).

## 4. 범위

- 수정 파일: `catalog/pricing.py`(새로) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`
- 건드리지 않을 파일: `bakery/settings.py`(제약 3), `catalog/views.py`, `catalog/models.py`, `catalog/urls.py`, `catalog/templatetags/bakery_format.py`, `templates/base.html` 과 `templates/catalog/` 의 템플릿, `reservations/` 전체, seed, 검증 도구, 제공 테스트 도구
- 함께 영향받는 화면: 홈과 픽업 예약 신청 · 완료 화면. `base.html:57` 의 머리글(등급 선택 · 배너)과 `context_processors.member` 를 함께 쓴다.

## 5. 영향받는 기능

`harness/CONTRACT-2.md` 「영향 범위」 표에 적었다. `notes/keep-2.md` 에는 일반 등급 정가(F-PRICING-001) 한 줄만 있다. 빠진 기능은 다음과 같다.

- 골드 회원가는 할인율만큼 깎고 10원 미만을 버린 값이다 (P2)
- 줄 금액은 단가 × 수량이고 합계는 줄 금액의 합이다 (P3)
- 헤더 배너의 할인율은 실제 할인율과 같다 (P4)
- 머리글의 등급 선택과 장바구니 개수가 모든 화면에 보인다 (새 기능)
- 주문하면 단가 · 금액이 저장되고 장바구니가 비워진다 (새 기능)

## 6. 3단계에서 조심할 것

- `keep-2.md` F-PRICING-001의 「골드 등급 → 3,910원」을 장바구니까지 확인하면 지금 코드에서 회귀 테스트가 실패한다. 장바구니의 골드 금액은 재현 테스트 C1이 맡는다.
- P2 · P3 회귀 테스트의 장바구니 확인에는 지금도 맞는 정가(예: 5,000원)를 써야 한다. 4,350원처럼 90% 값이 5로 끝나는 정가는 고치기 전에 실패한다.
