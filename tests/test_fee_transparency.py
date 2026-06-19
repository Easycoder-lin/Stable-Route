from stable_route.demand.fee_transparency import fee_transparency_score


def test_fee_transparency_handles_missing_and_not_applicable():
    result = fee_transparency_score(
        [
            {"name": "a", "status": "known"},
            {"name": "b", "status": "missing"},
            {"name": "c", "status": "not_applicable"},
        ]
    )
    assert result["fee_transparency_score"] == 50
    assert len(result["component_explanation"]) == 3
