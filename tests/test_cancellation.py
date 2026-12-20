from datetime import datetime, timedelta
import pytest
from orders import build_order_report, cancel_order, evaluate_order_cancellation

def _sample_order(status="PAID", payment_method="CARD", minutes_ago=10):
    created = (datetime(2026, 1, 1, 12, 0, 0) - timedelta(minutes=minutes_ago)).isoformat(timespec="seconds")
    return {"id": "ORD-0001", "customer_id": "CUS-001", "created_at": created, "status": status, "payment_method": payment_method, "delivery_method": "COURIER", "items": [], "total": 100.0}

def test_new_order_has_no_time_limit():
    order = _sample_order(status="NEW", payment_method="CASH_ON_DELIVERY", minutes_ago=9999)
    result = cancel_order(order, now=datetime(2026, 1, 1, 12, 0, 0))
    assert order["status"] == "CANCELLED"
    assert result["requires_refund_notice"] is False

def test_paid_boundary_30_minutes_allowed():
    order = _sample_order(status="PAID", payment_method="CARD", minutes_ago=30)
    result = cancel_order(order, now=datetime(2026, 1, 1, 12, 0, 0))
    assert order["status"] == "CANCELLED"
    assert result["requires_refund_notice"] is True

def test_paid_over_30_minutes_blocked():
    order = _sample_order(status="PAID", payment_method="TRANSFER", minutes_ago=31)
    with pytest.raises(ValueError):
        cancel_order(order, now=datetime(2026, 1, 1, 12, 0, 0))
    assert order["status"] == "PAID"

def test_processing_boundary_15_minutes_allowed():
    order = _sample_order(status="PROCESSING", payment_method="CASH_ON_DELIVERY", minutes_ago=15)
    result = cancel_order(order, now=datetime(2026, 1, 1, 12, 0, 0))
    assert order["status"] == "CANCELLED"
    assert result["requires_refund_notice"] is False

@pytest.mark.parametrize("status", ["SHIPPED", "DELIVERED", "CANCELLED"])
def test_blocked_statuses_cannot_be_cancelled(status):
    order = _sample_order(status=status, payment_method="CARD", minutes_ago=1)
    assert evaluate_order_cancellation(order, now=datetime(2026, 1, 1, 12, 0, 0))["allowed"] is False
    with pytest.raises(ValueError):
        cancel_order(order, now=datetime(2026, 1, 1, 12, 0, 0))

def test_cancelled_order_remains_in_report():
    order = _sample_order(status="NEW", minutes_ago=1)
    cancel_order(order, now=datetime(2026, 1, 1, 12, 0, 0))
    report = build_order_report([order])
    assert report["order_count"] == 1
    assert report["status_counts"]["CANCELLED"] == 1
    assert report["total_value"] == 100.0
