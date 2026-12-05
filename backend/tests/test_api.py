from app.core.config import settings
from app.modules.auth.security import create_access_token
from tests.factories import (
    make_booking,
    make_branch,
    make_business,
    make_employee,
    make_service,
    make_user,
    next_date_with_app_weekday,
    utc_at,
)


def auth_header(user):
    token = create_access_token(str(user.id), user.role)
    return {"Authorization": f"Bearer {token}"}


def test_business_owner_registration_is_visible_immediately(client, db):
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Owner Name",
            "email": "owner@example.com",
            "password": "12345678",
            "role": "business_owner",
            "business_name": "My Salon",
        },
    )

    assert response.status_code == 201

    from app.modules.businesses.models import Business

    business = db.query(Business).filter(Business.name == "My Salon").one()
    assert business.status == "active"


def test_login_with_unknown_user_and_wrong_password_look_the_same(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Real User",
            "email": "real@example.com",
            "password": "12345678",
        },
    )

    unknown = client.post(
        "/api/auth/login",
        json={"identifier": "nobody@example.com", "password": "whatever1"},
    )
    wrong = client.post(
        "/api/auth/login",
        json={"identifier": "real@example.com", "password": "wrong-password"},
    )

    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json() == wrong.json()


def test_paying_an_already_paid_booking_is_rejected(client, db, monkeypatch):
    monkeypatch.setattr(
        settings, "bookly_payment_callback_url", "https://example.com/cb"
    )

    business = make_business(db)
    branch = make_branch(db, business)
    service = make_service(db, business)
    employee = make_employee(db, business)
    customer = make_user(db)

    booking, _ = make_booking(
        db,
        branch,
        service,
        employee,
        utc_at(next_date_with_app_weekday(0), 9),
        payment_status="paid",
        customer=customer,
    )
    db.commit()

    response = client.post(
        "/api/payments",
        json={
            "booking_id": str(booking.id),
            "idempotency_key": "key-12345678",
        },
        headers=auth_header(customer),
    )

    assert response.status_code == 409
    assert "already paid" in response.json()["detail"]


def test_public_business_with_invalid_uuid_is_422_not_500(client):
    response = client.get("/api/public/businesses/not-a-uuid")

    assert response.status_code == 422
