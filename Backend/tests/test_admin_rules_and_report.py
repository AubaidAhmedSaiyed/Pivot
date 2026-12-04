from services.auth_service import hash_password
from services.jwt_service import create_access_token
from models.user import User


def test_admin_rules_requires_admin_role(client, db_session):
    user = User(
        email="standard@pivot.local",
        password_hash=hash_password("strongpass123"),
        role="USER",
    )
    admin = User(
        email="admin@pivot.local",
        password_hash=hash_password("strongpass123"),
        role="ADMIN",
    )
    db_session.add_all([user, admin])
    db_session.commit()
    db_session.refresh(user)
    db_session.refresh(admin)

    user_token = create_access_token(user.id, user.role)
    admin_token = create_access_token(admin.id, admin.role)

    forbidden = client.get(
        "/api/admin/rules",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert forbidden.status_code == 403

    allowed = client.get(
        "/api/admin/rules",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert allowed.status_code == 200
    assert len(allowed.json()["rules"]) >= 20

    updated = client.put(
        "/api/admin/rules/ENUM",
        json={"target_type": "VARCHAR(64)", "rules": "CUSTOM_ENUM_TO_VARCHAR"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert updated.status_code == 200
    assert updated.json()["customized"] is True
