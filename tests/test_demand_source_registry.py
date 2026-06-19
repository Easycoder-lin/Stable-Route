from stable_route.demand.evidence_registry import collectable_sources, load_source_registry


def test_evidence_registry_validates_and_skips_disabled_review_required():
    sources = load_source_registry()
    assert any(source.source_id == "tw_moea_sme_statistics" for source in sources)
    collectable = collectable_sources(sources)
    assert all(source.enabled for source in collectable)
    assert "review_required_forum" not in {source.source_id for source in collectable}


def test_manual_download_sources_are_not_scraped():
    sources = load_source_registry()
    manual = [source for source in sources if source.terms_review_status == "manual_download_only"]
    assert manual
    assert all(source.access_method in {"manual_fixture", "manual_import"} for source in manual)
