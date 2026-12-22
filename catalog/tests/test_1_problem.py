"""문제 1 재현 테스트 — 고치기 전에는 실패하고, 고친 뒤 통과한다."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store


class ProductListProblemTest(TestCase):
    # 기능: 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_does_not_grow(self):
        category = make_category("대량", "bulk", display_order=1)
        stores = [make_store(), make_store(), make_store(is_open=False)]
        counts = []
        for added in (5, 20):
            make_products(added, category=category, stores=stores)
            with CaptureQueriesContext(connection) as captured:
                self.client.get("/products/")
            counts.append(len(captured.captured_queries))
        few, many = counts
        self.assertEqual(few, many, f"상품 5개 → 쿼리 {few}개, 상품 25개 → 쿼리 {many}개({many - few}개 증가)")
        self.assertLessEqual(many, 8, f"상품 25개 → 쿼리 {many}개(8개 이하여야 한다)")
