"""문제 2 회귀 테스트 — 고치기 전후 모두 통과해야 한다. 정답은 업무 규칙(docs/rules-2.md)으로 정했다.

장바구니의 골드 단가가 지금 틀리는 정가(4,350원 · 4,355원)의 장바구니 확인은 재현 테스트(C1 · G1)가 맡는다.
"""

import re

from django.test import TestCase

from catalog.models import Order, OrderLine
from catalog.tests.factories import make_category, make_product
from catalog.tests.pages import read_rows
from catalog.tests.pricing_flow import screen_prices, set_tier


class MemberPriceFeatureTest(TestCase):
    def setUp(self):
        self.bread = make_category("식빵·하드빵", "bread")

    def product(self, price, slug):
        return make_product(f"빵 {slug}", self.bread, price=price, slug=slug)

    def page(self, url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, url)
        return response.content.decode("utf-8")

    def add(self, slug, quantity):
        self.client.post(f"/cart/add/{slug}/", {"quantity": quantity})

    def order(self):
        return self.client.post("/order/", follow=True)

    def lines(self, html):
        """장바구니 · 주문 표의 {slug: (단가, 줄 금액)}."""
        rows = read_rows(html.replace("<tr data-line=", "<tr data-product="))
        return {row["slug"]: (row["unit_price"], row["line_total"]) for row in rows}

    def element(self, html, element_id):
        match = re.search(rf'id="{element_id}"[^>]*>(.*?)</', html, flags=re.S)
        return match.group(1).strip() if match else None

    def every_screen(self):
        """머리글이 있는 화면들: {화면 이름: HTML}. 상품 "header"가 있어야 하고, 주문 완료는 주문을 하나 만들어 연다."""
        screens = {
            "홈": self.page("/"),
            "상품 목록": self.page("/products/"),
            "상품 상세": self.page("/products/header/"),
            "장바구니": self.page("/cart/"),
            "픽업 예약": self.page("/reservations/new/"),
        }
        self.add("header", 1)
        screens["주문 완료"] = self.order().content.decode("utf-8")
        return screens

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다
    def test_p1_basic_sees_list_price_on_every_screen(self):
        for price, slug, unit, line in [(4350, "plain", "4,350원", "8,700원"), (4355, "odd", "4,355원", "8,710원")]:
            with self.subTest(price=price):
                self.product(price, slug)
                seen = screen_prices(self.client, slug, quantity=2, tier="basic")
                self.assertEqual(
                    seen,
                    {"list": unit, "detail": unit, "cart_unit": unit, "cart_line": line, "cart_total": line,
                     "order_unit": unit, "order_total": line, "banner": ""},
                )

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다
    def test_p2_gold_price_is_discounted_and_floored_to_ten_won(self):
        cases = [(4350, "3,910원"), (4355, "3,910원"), (4356, "3,920원"), (2990, "2,690원"), (5000, "4,500원")]
        for price, expected in cases:
            with self.subTest(price=price):
                self.product(price, f"gold-{price}")
                seen = screen_prices(self.client, f"gold-{price}", quantity=1, tier="gold")
                self.assertEqual(
                    {key: seen[key] for key in ("list", "detail", "order_unit")},
                    {"list": expected, "detail": expected, "order_unit": expected},
                )

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다
    def test_p3_line_totals_and_total(self):
        self.product(5000, "five")
        self.product(2990, "three")
        set_tier(self.client, "gold")
        self.add("five", 3)
        self.add("three", 2)
        expected = {"five": ("4,500원", "13,500원"), "three": ("2,690원", "5,380원")}
        cart = self.page("/cart/")
        self.assertEqual(self.lines(cart), expected)
        self.assertEqual(self.element(cart, "cart-total"), "18,880원")
        order = self.order().content.decode("utf-8")
        self.assertEqual(self.lines(order), expected)
        self.assertEqual(self.element(order, "order-total"), "18,880원")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다
    def test_p3_single_quantity(self):
        self.product(5000, "one")
        set_tier(self.client, "gold")
        self.add("one", 1)
        cart = self.page("/cart/")
        self.assertEqual(self.lines(cart), {"one": ("4,500원", "4,500원")})
        self.assertEqual(self.element(cart, "cart-total"), "4,500원")

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다
    def test_p4_banner_shows_applied_rate_for_gold_only(self):
        self.product(5000, "header")
        for tier, banner in [("gold", "골드 회원 10% 할인"), ("basic", None)]:
            set_tier(self.client, tier)
            for name, html in self.every_screen().items():
                with self.subTest(tier=tier, screen=name):
                    self.assertEqual(self.element(html, "member-banner"), banner)

    # 기능: 머리글의 등급 선택과 장바구니 개수가 모든 화면에 보이고, 일반 등급에는 회원가 칸이 없다
    def test_p5_header_and_member_columns(self):
        self.product(5000, "first")
        self.product(2990, "second")
        screens = ["/", "/products/", "/products/first/", "/cart/", "/reservations/new/"]
        for url in screens:
            self.assertEqual(self.element(self.page(url), "nav-cart"), "장바구니 (0)", url)
        self.add("first", 3)
        self.add("second", 2)
        for tier, gold in [("gold", True), ("basic", False)]:
            set_tier(self.client, tier)
            for url in screens:
                with self.subTest(tier=tier, url=url):
                    html = self.page(url)
                    self.assertEqual(self.element(html, "nav-cart"), "장바구니 (5)")
                    self.assertRegex(html, rf'<option value="{tier}"\s+selected')
            rows = read_rows(self.page("/products/"))
            self.assertEqual([("member_price" in row) for row in rows], [gold, gold])
            self.assertEqual('id="member-price"' in self.page("/products/first/"), gold)

    # 기능: 주문하면 주문 내용이 저장되고 장바구니가 비워진다
    def test_p6_order_is_saved_and_cart_emptied(self):
        self.product(5000, "five")
        self.product(2990, "three")
        set_tier(self.client, "gold")
        self.add("five", 2)
        self.add("three", 1)
        response = self.order()
        self.assertEqual((Order.objects.count(), OrderLine.objects.count()), (1, 2))
        url = response.redirect_chain[-1][0]
        self.assertEqual(self.element(response.content.decode("utf-8"), "order-total"), "11,690원")
        self.assertEqual(self.element(self.page(url), "order-total"), "11,690원")
        cart = self.page("/cart/")
        self.assertEqual(self.element(cart, "nav-cart"), "장바구니 (0)")
        self.assertIn('id="cart-empty"', cart)

    # 기능: 주문하면 주문 내용이 저장되고 장바구니가 비워진다
    def test_p6_empty_cart_makes_no_order(self):
        response = self.order()
        self.assertEqual(response.redirect_chain[-1][0], "/cart/")
        self.assertEqual(Order.objects.count(), 0)
