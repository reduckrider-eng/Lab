"""문제 1 회귀 테스트 — 고치기 전후 모두 통과해야 한다. 정답은 업무 규칙(docs/rules-1.md)으로 정했다."""

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows


class ProductListFeatureTest(TestCase):
    def rows(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return read_rows(response.content)

    # 기능: 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_all_on_one_page(self):
        cake = make_category("케이크", "cake")
        for i in range(30):
            make_product(f"상품 {i:02d}", cake)
        make_product("중지 상품", cake, is_active=False)
        response = self.client.get("/products/")
        rows = read_rows(response.content)
        self.assertEqual(len(rows), 30)
        self.assertNotIn("중지 상품", names(rows))
        self.assertContains(response, ">30개</span>")

    # 기능: 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_order_category_column_and_filter(self):
        bread = make_category("식빵", "bread", display_order=2)
        cake = make_category("케이크", "cake", display_order=1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        rows = self.rows()
        self.assertEqual(names(rows), ["녹차 롤", "호두 롤", "우유 식빵"])
        self.assertEqual([row["category"] for row in rows], ["케이크", "케이크", "식빵"])
        self.assertEqual(names(self.rows("/products/?category=bread")), ["우유 식빵"])

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients(self):
        cake = make_category("케이크", "cake")
        make_product("다섯", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        make_product("넷", cake, ingredients=["호두", "버터", "밀가루", "달걀"])
        make_product("셋", cake, ingredients=["호두", "버터", "달걀"])
        make_product("없음", cake)
        rows = by_name(self.rows())
        self.assertEqual(rows["다섯"]["ingredients"], "달걀, 밀가루, 버터 외 2개")
        self.assertEqual(rows["넷"]["ingredients"], "달걀, 밀가루, 버터 외 1개")
        self.assertEqual(rows["셋"]["ingredients"], "달걀, 버터, 호두")
        self.assertEqual(rows["없음"]["ingredients"], "")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_of_open_stores(self):
        cake = make_category("케이크", "cake")
        main, branch = make_store("본점"), make_store("강남점")
        closed = make_store("수원점", is_open=False)
        # 리뷰를 여러 개 두어, 재고 합계가 리뷰 수만큼 곱해지는 실수를 잡는다
        make_product("있음", cake, stocks=[(main, 3), (branch, 4), (closed, 10)], reviews=[4, 5, 3])
        make_product("휴업만", cake, stocks=[(main, 0), (closed, 5)])
        make_product("하나", cake, stocks=[(main, 1)])
        make_product("재고행 없음", cake)
        rows = by_name(self.rows())
        self.assertEqual(rows["있음"]["stock"], "7개")
        self.assertEqual(rows["휴업만"]["stock"], "품절")
        self.assertEqual(rows["하나"]["stock"], "1개")
        self.assertEqual(rows["재고행 없음"]["stock"], "품절")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_in_list_and_detail(self):
        cake = make_category("케이크", "cake")
        main, branch = make_store("본점"), make_store("강남점")
        # 재고 행을 둘 두어, 리뷰 수가 재고 행 수만큼 곱해지는 실수를 잡는다
        rated = make_product("별점", cake, stocks=[(main, 1), (branch, 1)], reviews=[4, 4, 5, 4, (1, True)])
        make_product("숨김만", cake, reviews=[(1, True)])
        rows = by_name(self.rows())
        self.assertEqual(rows["별점"]["rating"], "4.3 (4)")
        self.assertEqual(rows["숨김만"]["rating"], "리뷰 없음")
        self.assertContains(self.client.get(f"/products/{rated.slug}/"), "4.3 (4)")

    # 기능: 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        cake = make_category("케이크", "cake")
        make_product("링크", cake, slug="cake-001")
        href = self.rows()[0]["href"]
        self.assertEqual(href, "/products/cake-001/")
        self.assertEqual(self.client.get(href).status_code, 200)

    # 기능: 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_changes_show_on_next_request(self):
        cake = make_category("케이크", "cake")
        main, branch = make_store("본점"), make_store("강남점")
        product = make_product("변경", cake, stocks=[(main, 3), (branch, 4)], reviews=[4])
        row = self.rows()[0]
        self.assertEqual((row["stock"], row["rating"]), ("7개", "4.0 (1)"))
        Stock.objects.filter(product=product, store=main).update(quantity=8)
        Review.objects.create(product=product, rating=5)
        row = self.rows()[0]
        self.assertEqual((row["stock"], row["rating"]), ("12개", "4.5 (2)"))
