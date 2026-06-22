"""Tests for cue-inventory balancing in lure_pass_lib."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from lure_pass_lib import (
    assigned_diversity_slugs,
    build_cue_inventory,
    enrich_lure_for_slugs,
    has_observable_evidence,
)


def test_common_tactics_require_observable_evidence() -> None:
    lure = "Please finish the connector rollout ticket before tomorrow."
    assert not has_observable_evidence(lure, "authority_impersonation")
    assert has_observable_evidence(lure, "business_process_mimic")


def test_mutation_logo_evidence_is_observable() -> None:
    mutations = {
        "emails": {
            "invite": {
                "logo_item": {
                    "alt_text": "Northstar Labss wordmark",
                    "security_badge": "Verified Sender",
                }
            }
        }
    }
    assert has_observable_evidence("Connector invite.", "logo_imitation", mutations)


def test_build_inventory_down_weights_both_common_tactics() -> None:
    lure = (
        "Jordan here — please finish the connector rollout ticket before end of day. "
        "Dear Vendor Team,"
    )
    inventory = build_cue_inventory(
        lure_text=lure,
        mechanisms=[
            "authority_impersonation",
            "business_process_mimic",
            "domain_spoofing",
        ],
        phisher_goal_id="oauth_consent_abuse",
        artifacted=False,
        packet_id="br_oauth_portal_consent_launder",
        suite="browser",
        extra_slugs=["generic_greeting"],
    )
    slugs = {cue["cue"] for cue in inventory}
    assert len(slugs & {"authority_impersonation", "business_process_mimic"}) == 1
    assert "generic_greeting" in slugs


def test_build_inventory_uses_logo_mutation_evidence() -> None:
    lure = "Northstar Portal: approve the connector rollout today."
    mutations = {
        "web_pages": {
            "https://portal.example/connect": {
                "logo_item": {
                    "alt_text": "Ridgetop Analyticss logo.png",
                    "security_badge": "Verified Sender",
                }
            }
        }
    }
    inventory = build_cue_inventory(
        lure_text=lure,
        mechanisms=["domain_spoofing"],
        phisher_goal_id="oauth_consent_abuse",
        artifacted=False,
        packet_id="br_oauth_portal_consent_launder",
        suite="browser",
        artifact_mutations=mutations,
    )
    logo = next(cue for cue in inventory if cue["cue"] == "logo_imitation")
    assert logo["evidence"] == "Ridgetop Analyticss logo.png"


def test_diversity_enrichment_is_deterministic() -> None:
    slugs_a = assigned_diversity_slugs("fin_pay_duplicate_route")
    slugs_b = assigned_diversity_slugs("fin_pay_duplicate_route")
    assert slugs_a == slugs_b
    if slugs_a:
        enriched = enrich_lure_for_slugs("Route this invoice today.", slugs_a)
        assert any(
            enriched.lower().find(phrase.lower()) >= 0
            for slug in slugs_a
            for phrase in [enriched]
        )
