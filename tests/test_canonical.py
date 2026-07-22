import pytest

from uae_cars_index import canonical


def _minimal():
    row = {f: None for f in canonical.FIELDS}
    row["external_id"] = "dubizzle:abc"
    row["url"] = "https://dubai.dubizzle.com/x"
    return row


def test_fields_contract():
    assert canonical.FIELDS[0] == "external_id"
    assert canonical.FIELDS[-1] == "raw_json"
    # new ADR-0002 exposure + retained essentials
    for f in ("variant", "pre_discount_price_aed", "discount_pct", "neighbourhood",
              "car_condition", "has_phone", "regional_specs", "target_market",
              "steering_side", "n_cylinders", "horsepower", "feat_safety",
              "listing_created_at", "user_id", "has_whatsapp", "listing_ref", "raw_json"):
        assert f in canonical.FIELDS
    # dead columns dropped (ADR-0002)
    for dead in ("condition", "is_verified_business", "is_inspected", "inventory_type"):
        assert dead not in canonical.FIELDS


def test_validate_ok():
    assert canonical.validate(_minimal())["external_id"] == "dubizzle:abc"


def test_validate_rejects_missing_required_and_unknown_keys():
    row = _minimal()
    row["url"] = None
    with pytest.raises(ValueError):
        canonical.validate(row)
    row2 = _minimal()
    row2["phone_number"] = "0501234567"
    with pytest.raises(ValueError):
        canonical.validate(row2)
