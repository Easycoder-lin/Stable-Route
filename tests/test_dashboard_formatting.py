from dashboard.utils.formatting import money_twd, money_usd, percent, usdc


def test_monetary_and_percentage_formatting():
    assert money_usd("18.5") == "US$18.50"
    assert money_twd("315420") == "NT$315,420"
    assert percent("0.0019") == "0.19%"
    assert usdc("10000") == "10,000.000000 USDC"


def test_null_values_not_formatted_as_zero():
    assert money_usd(None) == "-"
    assert money_twd(None) == "-"
    assert percent(None) == "-"
