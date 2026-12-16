#!/usr/bin/env python3
"""Offline tests for place_refs.py (no network)."""
import place_refs as pr


class FakeFetcher:
    def __init__(self, responses):
        self.responses = responses
        self.stopped = False

    def get_json(self, url):
        for key, val in self.responses.items():
            if key in url:
                return val
        return None


SHINODA = {
    "entities": {
        "Q111": {
            "labels": {"en": {"value": "Masami Shinoda"}},
            "claims": {
                "P19": [{"mainsnak": {"datavalue": {"value": {"id": "Q222"}}}}],
            },
        },
        "Q222": {
            "labels": {"ja": {"value": "東京"}, "en": {"value": "Tokyo"}},
            "claims": {
                "P625": [{"mainsnak": {"datavalue": {"value": {
                    "latitude": 35.68, "longitude": 139.69}}}}],
                "P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q1490"}}}}],
            },
        },
    }
}


def test_proposals_for_extracts_birthplace_with_coords():
    fetcher = FakeFetcher({"wbgetentities": SHINODA})
    rows = pr.proposals_for(fetcher, "ent-0001", "篠田昌已", known_qid="Q111")
    assert len(rows) == 1
    r = rows[0]
    assert r["relation"] == "born"
    assert r["place_name"] == "東京"
    assert r["lat"] == "35.68" and r["lon"] == "139.69"
    assert r["qid_basis"] == "confirmed"
    assert r["review_state"] == "unreviewed"
    assert r["proposal_id"].startswith("p-")
    assert r["source_url"] == "https://www.wikidata.org/wiki/Q111"


def test_no_qid_no_rows():
    fetcher = FakeFetcher({})
    assert pr.proposals_for(fetcher, "ent-x", "Nobody", known_qid="") == []


def test_precision_country():
    ent = {"claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q6256"}}}}]}}
    assert pr.precision_guess(ent, "Nigeria") == "country"
    assert pr.precision_guess({"claims": {}}, "Lagos") == "unknown"


if __name__ == "__main__":
    test_proposals_for_extracts_birthplace_with_coords()
    test_no_qid_no_rows()
    test_precision_country()
    print("place_refs tests OK")
