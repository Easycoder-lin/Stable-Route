from copy import deepcopy

import pytest

from stable_route.fees.loader import load_manual_fees
from stable_route.fees.validator import validate_manual_fees


def test_manual_fee_configuration_validates():
    manual = load_manual_fees()
    assert manual["metadata"]["schema_version"] == "1.0"
    assert manual["exchange_fees"]["max"]["trading_fee_rate"]["value"] is None


def test_low_base_high_ordering_validates():
    manual = load_manual_fees()
    manual["bank_wire_defaults"]["fx_markup_bps"]["base"] = 20
    manual["bank_wire_defaults"]["fx_markup_bps"]["high"] = 10
    with pytest.raises(ValueError):
        validate_manual_fees(manual)


def test_negative_fees_rejected():
    manual = deepcopy(load_manual_fees())
    manual["stablecoin_offramp"]["supplier_requires_usd"]["fee_usd"]["low"] = -1
    with pytest.raises(ValueError):
        validate_manual_fees(manual)
