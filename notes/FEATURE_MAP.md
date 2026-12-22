# 기능 · 코드 · 테스트 매핑

고친 파일로 먼저 돌릴 테스트를 고를 때 본다. 규칙은 `CLAUDE.md` 「공통 규칙」.

- 「공용」 = 모든 화면이 실행하는 코드. 이 파일이 바뀌면 전부 돌린다.
- 테스트 칸은 `검증 기준 번호 → manage.py test 라벨`이고 여러 개면 ` · `로 잇는다. 비어 있으면 아직 테스트가 없는 기능이다.
- 테스트가 있는 행의 「기능」은 그 테스트 위 `# 기능:` 주석과 글자까지 같아야 한다(ID 검사 테스트가 확인한다).

## 공용 코드

| 파일 | 표시 |
|---|---|
| `bakery/settings.py` | 공용 |
| `bakery/urls.py` | 공용 |
| `bakery/diagnostics.py` | 공용 |
| `catalog/models.py` | 공용 |
| `catalog/context_processors.py` | 공용 |
| `catalog/pricing.py` | 공용 |
| `templates/base.html` | 공용 |
| `templates/partials/header_extra.html` | 공용 |
| `templates/partials/nav_extra.html` | 공용 |

## 기능

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-LIST-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list · templates/catalog/product_list.html · catalog/urls.py | R1 → catalog.tests.test_1_features.ProductListFeatureTest.test_r1_only_active_products_all_on_one_page | R1 |
| F-LIST-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | catalog/views.py:product_list · catalog/views.py:category_nav · templates/catalog/product_list.html | R2 → catalog.tests.test_1_features.ProductListFeatureTest.test_r2_order_category_column_and_filter | R2 |
| F-LIST-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | catalog/models.py:Product.ingredient_names(공용) · catalog/models.py:ProductQuerySet.with_list_values(공용) · templates/catalog/product_list.html | R3 → catalog.tests.test_1_features.ProductListFeatureTest.test_r3_ingredients | R3 |
| F-LIST-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | catalog/models.py:Product.stock_total(공용) · catalog/models.py:ProductQuerySet.with_list_values(공용) · templates/catalog/product_list.html | R4 → catalog.tests.test_1_features.ProductListFeatureTest.test_r4_stock_of_open_stores | R4 |
| F-LIST-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | catalog/models.py:Product.rating_summary(공용) · catalog/models.py:ProductQuerySet.with_list_values(공용) · templates/catalog/product_list.html · catalog/shop_views.py:product_detail · templates/catalog/product_detail.html | R5 → catalog.tests.test_1_features.ProductListFeatureTest.test_r5_rating_in_list_and_detail | R5 |
| F-LIST-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | templates/catalog/product_list.html · catalog/urls.py · catalog/shop_views.py:product_detail · templates/catalog/product_detail.html | R6 → catalog.tests.test_1_features.ProductListFeatureTest.test_r6_name_links_to_detail | R6 |
| F-LIST-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | catalog/views.py:product_list · catalog/models.py:ProductQuerySet.with_list_values(공용) · templates/catalog/product_list.html | R7 → catalog.tests.test_1_features.ProductListFeatureTest.test_r7_changes_show_on_next_request | R7 |
| F-LIST-008 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | catalog/views.py:product_list · catalog/models.py:ProductQuerySet.with_list_values(공용) · templates/catalog/product_list.html | G1 → catalog.tests.test_1_problem.ProductListProblemTest.test_g1_query_count_does_not_grow | G1 |
| F-LIST-009 | 정가 칸은 세 자리 쉼표와 「원」으로 보인다 | templates/catalog/product_list.html · catalog/templatetags/bakery_format.py:won | | |
| F-LIST-010 | 종류 선택 단추에 종류별 판매 중 상품 수가 보인다 | catalog/views.py:category_nav · templates/catalog/product_list.html · catalog/views.py:home · templates/catalog/home.html | | |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | catalog/pricing.py:member_price(공용) · catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · templates/catalog/product_list.html · templates/catalog/product_detail.html | P1 → catalog.tests.test_2_features.MemberPriceFeatureTest.test_p1_basic_sees_list_price_on_every_screen | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | catalog/pricing.py:member_price(공용) · catalog/templatetags/member.py:member_price · catalog/shop_views.py:product_detail · catalog/shop_views.py:order_create | P2 → catalog.tests.test_2_features.MemberPriceFeatureTest.test_p2_gold_price_is_discounted_and_floored_to_ten_won | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | catalog/pricing.py:member_price(공용) · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · templates/catalog/cart.html · templates/catalog/order_complete.html | P3 → catalog.tests.test_2_features.MemberPriceFeatureTest.test_p3_line_totals_and_total · P3 → catalog.tests.test_2_features.MemberPriceFeatureTest.test_p3_single_quantity | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | catalog/pricing.py:discount_rate(공용) · templates/partials/header_extra.html(공용) · templates/base.html(공용) · catalog/context_processors.py:member(공용) | P4 → catalog.tests.test_2_features.MemberPriceFeatureTest.test_p4_banner_shows_applied_rate_for_gold_only | P4 |
| F-PRICING-005 | 머리글의 등급 선택과 장바구니 개수가 모든 화면에 보이고, 일반 등급에는 회원가 칸이 없다 | catalog/pricing.py:discount_rate(공용) · catalog/context_processors.py:member(공용) · templates/partials/header_extra.html(공용) · templates/partials/nav_extra.html(공용) · catalog/shop_views.py:set_tier · templates/catalog/product_list.html · templates/catalog/product_detail.html | P5 → catalog.tests.test_2_features.MemberPriceFeatureTest.test_p5_header_and_member_columns | P5 |
| F-PRICING-006 | 주문하면 주문 내용이 저장되고 장바구니가 비워진다 | catalog/pricing.py:member_price(공용) · catalog/shop_views.py:order_create · catalog/shop_views.py:order_complete · catalog/models.py:Order(공용) | P6 → catalog.tests.test_2_features.MemberPriceFeatureTest.test_p6_order_is_saved_and_cart_emptied · P6 → catalog.tests.test_2_features.MemberPriceFeatureTest.test_p6_empty_cart_makes_no_order | P6 |
| F-PRICING-007 | 장바구니 단가도 상세 화면의 회원가와 같다 | catalog/pricing.py:member_price(공용) · catalog/shop_views.py:cart_view · catalog/shop_views.py:product_detail | C1 → catalog.tests.test_2_problem.MemberPriceProblemTest.test_c1_cart_price_equals_detail_price | C1 |
| F-PRICING-008 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | catalog/pricing.py:discount_rate(공용) · catalog/pricing.py:member_price(공용) · bakery/settings.py(공용) · catalog/templatetags/member.py:member_price · catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · templates/partials/header_extra.html(공용) | G1 → catalog.tests.test_2_problem.MemberPriceProblemTest.test_g1_all_five_screens_follow_the_setting | G1 |
| F-PRICING-009 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | catalog/pricing.py:discount_rate(공용) · catalog/context_processors.py:member(공용) · catalog/shop_views.py · catalog/templatetags/member.py · templates/partials/header_extra.html(공용) | G2 → catalog.tests.test_2_problem.MemberPriceProblemTest.test_g2_rate_is_read_in_one_place | G2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | reservations/views.py:reservation_new · templates/reservations/done.html · reservations/urls.py | OK → reservations.tests.test_3_features.PickupFeatureTest.test_ok_saves_reservation_and_notification | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | reservations/views.py:reservation_new | RP2 → reservations.tests.test_3_features.PickupFeatureTest.test_rp2_opening_hours_boundaries | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | reservations/views.py:reservation_new | RP3 → reservations.tests.test_3_features.PickupFeatureTest.test_rp3_lead_time_boundary | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | reservations/views.py:reservation_new | RP4 → reservations.tests.test_3_features.PickupFeatureTest.test_rp4_date_range_boundaries | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | reservations/views.py:reservation_new | RP5 → reservations.tests.test_3_features.PickupFeatureTest.test_rp5_quantity_boundaries | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | reservations/views.py:reservation_new | RP6 → reservations.tests.test_3_features.PickupFeatureTest.test_rp6_same_time_limit_boundary · RP6 → reservations.tests.test_3_features.PickupFeatureTest.test_rp6_counts_only_same_day_store_and_product · RP6 → reservations.tests.test_3_features.PickupFeatureTest.test_rp6_default_limit | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | reservations/views.py:reservation_new | PRIO → reservations.tests.test_3_features.PickupFeatureTest.test_prio_first_broken_rule_only | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | reservations/views.py:reservation_new | C1 → reservations.tests.test_3_problem.PickupProblemTest.test_c1_monday_refused_sunday_accepted · C1 → reservations.tests.test_3_problem.PickupProblemTest.test_c1_store_closed_on_sunday · C1 → reservations.tests.test_3_problem.PickupProblemTest.test_c1_closed_day_comes_before_opening_hours | C1 |
| F-PICKUP-009 | 「예약 현황」 표는 픽업 날짜 · 매장 · 상품별 예약 합계와 하루 한도, 한도 초과를 보여 준다 | reservations/status.py:daily_status · templates/reservations/_status.html · reservations/views.py:reservation_new | ST1 → reservations.tests.test_3_features.PickupFeatureTest.test_st1_status_table_sums_by_day · ST1 → reservations.tests.test_3_features.PickupFeatureTest.test_st1_status_table_marks_over_limit | ST1 |
| F-PICKUP-010 | 입력이 잘못되면 「입력을 확인해 주세요」 안내를 보이고 아무것도 저장하지 않는다 | reservations/views.py:reservation_new · templates/reservations/new.html | IN1 → reservations.tests.test_3_features.PickupFeatureTest.test_in1_invalid_input | IN1 |
| F-PICKUP-011 | 하루 한도는 시각이 달라도 그날 합계로 센다 | reservations/views.py:reservation_new | C2 → reservations.tests.test_3_problem.PickupProblemTest.test_c2_other_time_same_day · C2 → reservations.tests.test_3_problem.PickupProblemTest.test_c2_early_morning_counts_as_same_day | C2 |
