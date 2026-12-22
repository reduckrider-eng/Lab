"""문제 3 재현 테스트 — 고치기 전에는 실패하고, 고친 뒤 통과해야 한다. 정답은 업무 규칙(docs/rules-3.md)으로 정했다.

지금 = 2026-12-01(화) 14:00. 본점 08:00~20:00 월요일 휴무, 호두 깜빠뉴 본점 하루 한도 12개.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
DONE = r"^예약 완료: 확인 번호 P\d{5}$"
MSG_MONDAY = "선택한 날(월요일)은 본점 휴무일입니다."
MSG_OVER_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."
NOTHING = {"reservations": 0, "notifications": 0}


class PickupProblemTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        category = make_category("식빵·하드빵", "bread")
        self.walnut = make_product("호두 깜빠뉴", category, slug="walnut-campagne")
        DailyCapacity.objects.create(store=self.store, product=self.walnut, daily_limit=12)

    def message(self, date, time="11:00", quantity=2, store=None):
        with frozen_now(NOW):
            return reserve(self.client, store or self.store, "walnut-campagne", quantity, date, time)["message"]

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다
    def test_c1_monday_refused_sunday_accepted(self):
        self.assertEqual(self.message("2026-12-07"), MSG_MONDAY)
        self.assertEqual(saved_counts(), NOTHING)
        self.assertRegex(self.message("2026-12-06"), DONE)
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다
    def test_c1_store_closed_on_sunday(self):
        other = make_pickup_store("강남점", opens=8, closes=20, closed_weekday=6)
        self.assertEqual(self.message("2026-12-06", store=other), "선택한 날(일요일)은 강남점 휴무일입니다.")
        self.assertEqual(saved_counts(), NOTHING)
        self.assertRegex(self.message("2026-12-05", store=other), DONE)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다
    def test_c1_closed_day_comes_before_opening_hours(self):
        self.assertEqual(self.message("2026-12-07", time="07:00"), MSG_MONDAY)
        self.assertEqual(saved_counts(), NOTHING)

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다
    def test_c2_other_time_same_day(self):
        self.assertRegex(self.message("2026-12-02", time="11:00", quantity=10), DONE)
        self.assertEqual(self.message("2026-12-02", time="12:00", quantity=3), MSG_OVER_2)
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})
        self.assertRegex(self.message("2026-12-02", time="12:00", quantity=2), DONE)

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다
    def test_c2_early_morning_counts_as_same_day(self):
        self.assertRegex(self.message("2026-12-02", time="08:00", quantity=10), DONE)  # UTC로는 12-01
        self.assertEqual(self.message("2026-12-02", time="19:30", quantity=3), MSG_OVER_2)
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})
