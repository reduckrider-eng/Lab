"""문제 3 회귀 테스트 — 고치기 전후 모두 통과해야 한다. 정답은 업무 규칙(docs/rules-3.md)으로 정했다.

지금 = 2026-12-01(화) 14:00. 본점 08:00~20:00 월요일 휴무, 호두 깜빠뉴 본점 하루 한도 12개.
픽업 날짜는 화~토요일로 잡는다(월 · 일요일의 휴무 판단은 test_3_problem.py가 맡는다).
"""

import re

from django.test import TestCase
from django.utils.html import strip_tags

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Notification, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
DONE = r"^예약 완료: 확인 번호 P\d{5}$"
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_INPUT = "입력을 확인해 주세요(매장, 상품, 수량, 날짜, 시각)."
NOTHING = {"reservations": 0, "notifications": 0}


def msg_over(left):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {left}개)."


class PickupFeatureTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        category = make_category("식빵·하드빵", "bread")
        self.walnut = make_product("호두 깜빠뉴", category, slug="walnut-campagne")
        self.plain = make_product("바게트", category, slug="baguette")  # 한도를 정하지 않은 상품(기본 20개)
        DailyCapacity.objects.create(store=self.store, product=self.walnut, daily_limit=12)

    def try_reserve(self, date="2026-12-02", time="11:00", quantity=2, slug="walnut-campagne", store=None):
        with frozen_now(NOW):
            return reserve(self.client, store or self.store, slug, quantity, date, time)

    def assert_done(self, **kwargs):
        result = self.try_reserve(**kwargs)
        self.assertRegex(result["message"], DONE, f"{kwargs} → {result['message']}")

    def assert_refused(self, message, **kwargs):
        before = saved_counts()
        result = self.try_reserve(**kwargs)
        self.assertEqual(result["message"], message, f"{kwargs} → {result['message']}")
        self.assertEqual(saved_counts(), before, f"{kwargs}: 거절했는데 저장 수가 바뀌었다")

    def saved(self, when, quantity, product=None, store=None):
        """이미 저장되어 있던 예약(화면을 거치지 않는다)."""
        Reservation.objects.create(store=store or self.store, product=product or self.walnut, quantity=quantity,
                                   pickup_at=at(when), created_at=at(NOW))

    def status_rows(self):
        """「예약 현황」 표의 행: [{"date", "store", "product", "total", "limit", "state"}]."""
        with frozen_now(NOW):
            html = self.client.get("/reservations/new/").content.decode("utf-8")
        table = re.search(r'id="reservation-status">(.*?)</table>', html, flags=re.S).group(1)
        rows = []
        for tr in re.findall(r"<tr>(.*?)</tr>", table, flags=re.S):
            cells = re.findall(r'data-col="(\w+)">(.*?)</td>', tr, flags=re.S)
            if cells:
                rows.append({name: " ".join(strip_tags(value).split()) for name, value in cells})
        return rows

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다
    def test_ok_saves_reservation_and_notification(self):
        self.assert_done()
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})
        reservation = Reservation.objects.get()
        self.assertEqual((reservation.store, reservation.product, reservation.quantity, reservation.pickup_at),
                         (self.store, self.walnut, 2, at("2026-12-02 11:00")))
        self.assertEqual(Notification.objects.get().reservation, reservation)
        self.assert_done(date="2026-12-03", quantity=1)
        self.assertEqual(saved_counts(), {"reservations": 2, "notifications": 2})

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다
    def test_rp2_opening_hours_boundaries(self):
        self.assert_done(time="19:30")
        self.assert_refused(MSG_HOURS, time="19:31")
        self.assert_done(time="08:00")
        self.assert_refused(MSG_HOURS, time="07:59")

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다
    def test_rp3_lead_time_boundary(self):
        self.assert_done(date="2026-12-01", time="16:00")
        self.assert_refused(MSG_LEAD, date="2026-12-01", time="15:59")

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다
    def test_rp4_date_range_boundaries(self):
        self.assert_done(date="2026-12-08")
        self.assert_refused(MSG_DAYS, date="2026-12-09")
        self.assert_done(date="2026-12-01", time="16:00")
        self.assert_refused(MSG_DAYS, date="2026-11-28")

    # 기능: 한 번에 1~10개만 받는다
    def test_rp5_quantity_boundaries(self):
        self.assert_done(quantity=1)
        self.assert_done(date="2026-12-03", quantity=10)
        self.assert_refused(MSG_QUANTITY, quantity=0)
        self.assert_refused(MSG_QUANTITY, quantity=11)

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다
    def test_rp6_same_time_limit_boundary(self):
        self.assert_done(quantity=10)
        self.assert_refused(msg_over(2), quantity=3)
        self.assert_done(quantity=2)
        self.assert_refused(msg_over(0), quantity=1)

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다
    def test_rp6_counts_only_same_day_store_and_product(self):
        other_store = make_pickup_store("강남점", opens=8, closes=20, closed_weekday=0)
        self.saved("2026-12-03 08:00", 10)  # 다음 날 아침(UTC로는 12-02)
        self.saved("2026-12-02 11:00", 10, product=self.plain)
        self.saved("2026-12-02 11:00", 10, store=other_store)
        self.assert_done(quantity=10)

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다
    def test_rp6_default_limit(self):
        self.assert_done(quantity=10, slug="baguette")
        self.assert_done(quantity=10, slug="baguette")
        self.assert_refused(msg_over(0), quantity=1, slug="baguette")

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다
    def test_prio_first_broken_rule_only(self):
        self.assert_refused(MSG_QUANTITY, date="2026-12-09", quantity=11)
        self.assert_refused(MSG_QUANTITY, time="07:00", quantity=11)
        self.assert_refused(MSG_DAYS, date="2026-12-09", time="07:00")
        self.assert_refused(MSG_DAYS, date="2026-12-14")  # 월요일(휴무)이면서 7일 밖
        self.assert_refused(MSG_HOURS, date="2026-12-01", time="07:00")
        self.saved("2026-12-02 19:45", 12)
        self.assert_refused(MSG_HOURS, time="19:45")
        self.saved("2026-12-01 15:00", 12)
        self.assert_refused(MSG_LEAD, date="2026-12-01", time="15:00")

    # 기능: 「예약 현황」 표는 픽업 날짜 · 매장 · 상품별 예약 합계와 하루 한도, 한도 초과를 보여 준다
    def test_st1_status_table_sums_by_day(self):
        self.assert_done(time="08:00", quantity=3)  # 서울 08:00은 UTC로 전날
        self.assert_done(time="11:00", quantity=4)
        self.assert_done(date="2026-12-03", slug="baguette", quantity=2)
        self.assert_refused(MSG_QUANTITY, quantity=11)
        rows = self.status_rows()
        self.assertEqual([(r["date"], r["product"], r["total"], r["limit"], r["state"]) for r in rows],
                         [("12-02(수)", "호두 깜빠뉴", "7개", "12개", "정상"),
                          ("12-03(목)", "바게트", "2개", "20개", "정상")])
        self.assertEqual(rows[0]["store"], "본점 (08:00~20:00, 월요일 휴무)")

    # 기능: 「예약 현황」 표는 픽업 날짜 · 매장 · 상품별 예약 합계와 하루 한도, 한도 초과를 보여 준다
    def test_st1_status_table_marks_over_limit(self):
        self.saved("2026-12-02 11:00", 12)
        self.assertEqual(self.status_rows()[0]["state"], "정상")
        self.saved("2026-12-02 12:00", 1)
        row = self.status_rows()[0]
        self.assertEqual((row["total"], row["state"]), ("13개", "한도 초과"))

    # 기능: 입력이 잘못되면 「입력을 확인해 주세요」 안내를 보이고 아무것도 저장하지 않는다
    def test_in1_invalid_input(self):
        self.assert_refused(MSG_INPUT, quantity="두개")
        self.assert_refused(MSG_INPUT, date="")
        self.assertEqual(saved_counts(), NOTHING)
