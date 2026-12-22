"""회원가 규칙(docs/rules-2.md P1 · P2). 할인율 설정은 여기에서만 읽는다."""

from django.conf import settings


def discount_rate(tier):
    """회원 등급의 할인율(%)."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


def member_price(price, tier):
    """일반 등급은 정가, 그 밖의 등급은 할인한 뒤 10원 미만을 버린 금액(원)."""
    if tier == "basic":
        return price
    discounted = price * (100 - discount_rate(tier)) // 100
    return discounted - discounted % 10
