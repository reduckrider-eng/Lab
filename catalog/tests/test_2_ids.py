"""ID 검사 — 기능 매핑의 ID 형식 · 중복과, 매핑과 catalog 테스트 주석이 맞는지 본다."""

from django.test import SimpleTestCase

from catalog.tests import ids


class CatalogIdMapTest(SimpleTestCase):
    def test_ids_match_feature_map(self):
        errors = ids.problems("catalog")
        self.assertFalse(errors, "\n" + "\n".join(errors))
