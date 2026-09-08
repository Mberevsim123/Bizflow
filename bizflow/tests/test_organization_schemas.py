from __future__ import annotations

from uuid import uuid4

import pytest
from pydantic import ValidationError as PydanticValidationError

from app.modules.organization.schemas import (
    BranchCreateRequest,
    InviteMemberRequest,
    MembershipCreateRequest,
    WarehouseCreateRequest,
)


def test_branch_create_normalizes_code_country_and_text() -> None:
    request = BranchCreateRequest(
        name="  Lagos HQ  ",
        code=" hq-01 ",
        country=" ng ",
        city="  Lagos  ",
    )

    assert request.name == "Lagos HQ"
    assert request.code == "HQ-01"
    assert request.country == "NG"
    assert request.city == "Lagos"


def test_warehouse_create_rejects_unknown_type() -> None:
    with pytest.raises(PydanticValidationError):
        WarehouseCreateRequest(
            name="Main Store",
            code="MAIN",
            branch_id=uuid4(),
            type="mobile",
        )


def test_membership_role_rejects_blank_or_malformed_code() -> None:
    with pytest.raises(PydanticValidationError):
        MembershipCreateRequest(user_id=uuid4(), role="   ")

    with pytest.raises(PydanticValidationError):
        MembershipCreateRequest(user_id=uuid4(), role="owner admin")


def test_invite_member_requires_email_or_phone() -> None:
    with pytest.raises(PydanticValidationError):
        InviteMemberRequest(role="member")


def test_invite_member_normalizes_and_validates_phone() -> None:
    request = InviteMemberRequest(phone_number=" 234 801 234 5678 ", role="member")

    assert request.phone_number == "+2348012345678"

    with pytest.raises(PydanticValidationError):
        InviteMemberRequest(phone_number="+0123", role="member")
