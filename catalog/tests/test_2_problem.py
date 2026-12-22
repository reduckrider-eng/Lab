"""문제 2 재현 테스트 — 고치기 전에는 실패가 정상이고, 고친 뒤 통과한다. 정답은 업무 규칙(docs/rules-2.md)으로 정했다."""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import follow_report, source_report


class MemberPriceProblemTest(TestCase):
    def setUp(self):
        bread = make_category("식빵·하드빵", "bread")
        make_product("호두 깜빠뉴", bread, price=4350, slug="walnut-campagne")

    def gold_screens(self):
        return screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다
    def test_c1_cart_price_equals_detail_price(self):
        seen = self.gold_screens()
        self.assertEqual(
            {key: seen[key] for key in ("detail", "cart_unit", "cart_total", "order_total")},
            {"detail": "3,910원", "cart_unit": "3,910원", "cart_total": "7,820원", "order_total": "7,820원"},
        )

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다
    @override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15})
    def test_g1_all_five_screens_follow_the_setting(self):
        report = follow_report(self.gold_screens())
        behind = {name: shown for name, (follows, shown) in report.items() if not follows}
        self.assertEqual(behind, {}, "설정을 따르지 않는 화면")

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다
    def test_g2_rate_is_read_in_one_place(self):
        found = source_report()
        self.assertEqual(
            (len(found["setting_reads"]), found["literals"]), (1, []), f"설정 참조: {found['setting_reads']}"
        )
