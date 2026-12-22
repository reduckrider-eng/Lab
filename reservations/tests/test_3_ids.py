"""ID 검사 — 기능 매핑의 ID 형식 · 중복과, 매핑과 reservations 테스트 주석이 맞는지 본다."""

from django.test import SimpleTestCase

from catalog.tests import ids


class ReservationIdMapTest(SimpleTestCase):
    def test_ids_match_feature_map(self):
        errors = ids.problems("reservations")
        self.assertFalse(errors, "\n" + "\n".join(errors))
