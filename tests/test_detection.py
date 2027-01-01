import copy
import json
import math
import unittest
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DETECTION = json.loads((ROOT / "dist/data/detection.json").read_text(encoding="utf-8"))
RAW = (ROOT / "dist/data/detection.json").read_text(encoding="utf-8")

LABELS = {"rule_not_kept_as_read", "inconsistency", "missing_evidence", "risk_signal"}
SURFACES = {"exceptions", "obligations"}
FLAG_FIELDS = {
    "id", "title", "kind", "surfaces", "rule", "thresholdSource",
    "epistemicLabel", "responsibleUnit", "amountAtRiskCr", "amountNote",
    "period", "firstFlagged", "persistence", "evidence",
}
CARD_FIELDS = {"id", "title", "rule", "thresholdSource", "status", "series", "summary", "gap", "evidence"}
HOP_STATUSES = {"evidenced", "point_evidence", "not_published"}
GAP_STATUSES = {"not_published", "point_evidence_gap"}


def _is_number(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


def validate_chain_value_rules(chain):
    """Mirror of the scripts/build.py chain value rules (Fix 2)."""
    for name, anchor in chain["stateAnchors"].items():
        status = anchor.get("status")
        if status in GAP_STATUSES and anchor.get("valueCr") is not None:
            raise AssertionError(f"gap-status anchor {name} carries a value")
        if "valueCr" in anchor:
            value = anchor["valueCr"]
            if not (value is None or (_is_number(value) and 0 <= value < 1e9)):
                raise AssertionError(f"anchor {name} valueCr out of range")
            if value is None and status not in GAP_STATUSES:
                raise AssertionError(f"anchor {name} null value without gap status")
    for scheme in chain["schemes"]:
        for hop in scheme["hops"]:
            owner = (scheme["id"], hop.get("hop"))
            value = hop.get("valueCr")
            if not (value is None or (_is_number(value) and 0 <= value < 1e9)):
                raise AssertionError(f"hop {owner} valueCr out of range")
            if hop["status"] == "evidenced" and not _is_number(value):
                raise AssertionError(f"evidenced hop {owner} has no numeric value")
            if hop["status"] == "point_evidence" and not (
                    _is_number(value) and 0 <= value < 1e9):
                raise AssertionError(f"point_evidence hop {owner} has no numeric value")
            if hop["status"] in GAP_STATUSES and value is not None:
                raise AssertionError(f"gap-status hop {owner} carries a value")


def flag(flag_id):
    return next(f for f in DETECTION["flags"] if f["id"] == flag_id)


class DetectionSchemaTest(unittest.TestCase):
    def test_top_level_shape(self):
        self.assertEqual(DETECTION["reviewed"], "2026-11-20")
        self.assertTrue(DETECTION["scope"])
        self.assertTrue(DETECTION["flags"])
        self.assertTrue(DETECTION["grantHealth"])
        self.assertIn("chain", DETECTION)

    def test_flag_schema_completeness(self):
        for f in DETECTION["flags"]:
            with self.subTest(flag=f["id"]):
                self.assertTrue(FLAG_FIELDS <= set(f), FLAG_FIELDS - set(f))
                self.assertIn(f["kind"], {"exception", "obligation"})
                self.assertTrue(f["surfaces"])
                self.assertTrue(set(f["surfaces"]) <= SURFACES)
                for key in ("title", "rule", "thresholdSource", "responsibleUnit",
                            "amountNote", "period", "firstFlagged", "persistence"):
                    self.assertIsInstance(f[key], str)
                    self.assertTrue(f[key].strip(), key)
                amount = f["amountAtRiskCr"]
                self.assertTrue(amount is None or
                                (isinstance(amount, (int, float)) and not isinstance(amount, bool)))

    def test_ids_unique_across_flags_and_cards(self):
        ids = [f["id"] for f in DETECTION["flags"]] + [c["id"] for c in DETECTION["grantHealth"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_epistemic_labels_valid_and_conservative(self):
        for f in DETECTION["flags"]:
            with self.subTest(flag=f["id"]):
                self.assertIn(f["epistemicLabel"], LABELS)
        # Risk patterns must not be upgraded to breaches.
        for flag_id in ("guarantees-surge", "off-budget-borrowings",
                        "committed-expenditure-squeeze", "sna-unspent-balances"):
            self.assertEqual(flag(flag_id)["epistemicLabel"], "risk_signal")

    def test_relabelled_flags_and_label_totals(self):
        # Round 2 coordinated relabels: estimation failures and a
        # within-source distribution pattern are risk signals, not
        # breaches or inconsistencies; audit timeliness stays as is.
        self.assertEqual(flag("unnecessary-supplementary-grants")["epistemicLabel"],
                         "risk_signal")
        self.assertEqual(flag("grant-level-budget-credibility")["epistemicLabel"],
                         "risk_signal")
        self.assertEqual(flag("audit-report-timeliness")["epistemicLabel"],
                         "missing_evidence")
        counts = {}
        for f in DETECTION["flags"]:
            counts[f["epistemicLabel"]] = counts.get(f["epistemicLabel"], 0) + 1
        self.assertEqual(len(DETECTION["flags"]), 16)
        self.assertEqual(counts, {"rule_not_kept_as_read": 5, "risk_signal": 6,
                                  "inconsistency": 1, "missing_evidence": 4})

    def test_evidence_is_https_with_title_and_locator(self):
        groups = [f["evidence"] for f in DETECTION["flags"]]
        groups += [c["evidence"] for c in DETECTION["grantHealth"]]
        chain = DETECTION["chain"]
        for anchor in chain["stateAnchors"].values():
            if anchor.get("evidence"):
                groups.append(anchor["evidence"])
            else:
                self.assertIn(anchor.get("status"),
                              {"not_published", "point_evidence_gap"})
        for scheme in chain["schemes"]:
            for hop in scheme["hops"]:
                if hop.get("evidence"):
                    groups.append(hop["evidence"])
                else:
                    self.assertIn(hop.get("status"),
                                  {"not_published", "point_evidence_gap"})
        for entries in groups:
            self.assertTrue(entries)
            for s in entries:
                with self.subTest(url=s["url"]):
                    u = urlsplit(s["url"])
                    self.assertEqual(u.scheme, "https")
                    self.assertTrue(u.hostname)
                    self.assertIsNone(u.username)
                    self.assertIsNone(u.password)
                    self.assertTrue(s["title"].strip())
                    self.assertTrue(s["locator"].strip())

    def test_grant_health_cards(self):
        for c in DETECTION["grantHealth"]:
            with self.subTest(card=c["id"]):
                self.assertTrue(CARD_FIELDS <= set(c), CARD_FIELDS - set(c))
                self.assertIn(c["status"], {"flagged", "gap"})
        savings = next(c for c in DETECTION["grantHealth"]
                       if c["id"] == "grant-health-persistent-savings")
        self.assertEqual(savings["status"], "gap")
        self.assertIn("index-only, historical benchmark", json.dumps(savings))


class DetectionAnchorTest(unittest.TestCase):
    def test_verified_anchor_values_exact(self):
        self.assertEqual(flag("sna-unspent-balances")["amountAtRiskCr"], 10083.87)
        self.assertEqual(flag("guarantees-surge")["amountAtRiskCr"], 122269.91)
        self.assertEqual(flag("tangedco-unremitted-electricity-tax")["amountAtRiskCr"], 507.43)
        self.assertEqual(flag("unregularised-excess-expenditure")["amountAtRiskCr"], 968.12)
        self.assertEqual(flag("expenditure-without-provision")["amountAtRiskCr"], 42.42)
        self.assertEqual(flag("off-budget-borrowings")["amountAtRiskCr"], 1672.01)

    def test_supplementary_grants_series_and_counts(self):
        supp = flag("unnecessary-supplementary-grants")
        self.assertEqual(supp["amountAtRiskCr"], 1078)
        series = {row["period"]: row["value"] for row in supp["series"]}
        self.assertEqual(series["2022-23"], 441)
        self.assertEqual(series["2023-24"], 1078)
        notes = {row["period"]: row["note"] for row in supp["series"]}
        self.assertIn("59 cases", notes["2022-23"])
        self.assertIn("81 cases", notes["2023-24"])
        self.assertIn("81", supp["amountNote"])
        self.assertIn("59", supp["amountNote"])

    def test_tangedco_components(self):
        tang = flag("tangedco-unremitted-electricity-tax")
        self.assertIn("1,985.03", tang["amountNote"])
        self.assertIn("1,457.75", tang["amountNote"])
        self.assertIn("1,985.03", tang["series"][0]["note"])
        self.assertIn("1,457.75", tang["series"][0]["note"])

    def test_tangedco_non_additivity_disclosed(self):
        tang = flag("tangedco-unremitted-electricity-tax")
        self.assertIn("could not make these three figures add up", tang["amountNote"])
        self.assertIn("527.28", tang["amountNote"])
        self.assertIn("19.85", tang["amountNote"])

    def test_guarantees_prior_year_and_shares(self):
        guar = flag("guarantees-surge")
        series = {row["period"]: row["value"] for row in guar["series"]}
        self.assertEqual(series["2022-23"], 90709)
        self.assertEqual(series["2023-24"], 122269.91)
        self.assertIn("4.49%", guar["amountNote"])
        self.assertIn("50.16%", guar["amountNote"])
        self.assertIn("4.49% of GSDP", guar["series"][1]["note"])
        self.assertIn("50.16%", guar["series"][1]["note"])

    def test_off_budget_and_committed_anchors(self):
        obb = flag("off-budget-borrowings")
        self.assertEqual([row["value"] for row in obb["series"]],
                         [1672.01, 28.0, 5.8])
        self.assertIn("28.00%", obb["amountNote"])
        self.assertIn("29.10%", obb["amountNote"])
        self.assertIn("29.10%", obb["thresholdSource"])
        committed = flag("committed-expenditure-squeeze")
        self.assertEqual([row["value"] for row in committed["series"]],
                         [68.68, 11.28, 31])
        self.assertEqual(committed["series"][0]["unit"], "% of revenue expenditure")
        self.assertEqual(committed["series"][1]["unit"], "% of total expenditure")
        self.assertEqual(committed["series"][2]["unit"], "% of borrowings")
        self.assertIn("68.68%", committed["amountNote"])
        self.assertIn("11.28%", committed["amountNote"])

    def test_reconciliation_and_advances_anchors(self):
        rec = flag("reconciliation-gaps")
        self.assertEqual([row["value"] for row in rec["series"]], [2.89, 6.14])
        self.assertIn("2.89%", rec["amountNote"])
        self.assertIn("6.14%", rec["amountNote"])
        adv = flag("unadjusted-temporary-advances")
        self.assertEqual(adv["amountAtRiskCr"], 216.46)
        self.assertIn("383", adv["amountNote"])
        self.assertIn("216.46", adv["amountNote"])
        self.assertIn("181.58", adv["amountNote"])
        self.assertEqual(adv["series"][0]["value"], 216.46)
        self.assertIn("383", adv["series"][0]["note"])
        self.assertIn("181.58", adv["series"][0]["note"])

    def test_pac_and_delay_range_anchors(self):
        pac = flag("pac-follow-through")
        self.assertEqual(pac["series"][0]["value"], 22)
        self.assertIn("207", pac["amountNote"])
        self.assertIn("22", pac["amountNote"])
        self.assertIn("207", pac["series"][0]["note"])
        delays = flag("sna-transfer-delays")
        self.assertIn("1–106", delays["amountNote"])
        self.assertIn("1–24", delays["amountNote"])
        anchor = DETECTION["chain"]["stateAnchors"]["transferDelays"]
        self.assertIn("1–106", anchor["sharedSchemes"])
        self.assertIn("1–24", anchor["centralSectorSchemes"])

    def test_fiscal_deficit_series_pinned_fully(self):
        deficit = flag("fiscal-deficit-tnfr-target")
        self.assertEqual(len(deficit["series"]), 1)
        row = deficit["series"][0]
        self.assertEqual(row["period"], "2023-24")
        self.assertEqual(row["value"], 3.32)
        self.assertEqual(row["unit"], "% of GSDP")
        self.assertIn("3.32%", deficit["amountNote"])

    def test_grant_health_card_series_pinned(self):
        cards = {c["id"]: c for c in DETECTION["grantHealth"]}
        supp = {row["period"]: row["value"]
                for row in cards["grant-health-unnecessary-supplementaries"]["series"]}
        self.assertEqual(supp["2022-23"], 441)
        self.assertEqual(supp["2023-24"], 1078)
        excess = {row["period"]: row["value"]
                  for row in cards["grant-health-excess-expenditure"]["series"]}
        self.assertEqual(excess["2014-22"], 2854.07)
        self.assertEqual(excess["2019-23"], 968.12)
        without = cards["grant-health-expenditure-without-provision"]["series"]
        self.assertEqual([row["value"] for row in without], [42.42])

    def test_pending_ucs_deterioration_series(self):
        ucs = flag("pending-utilisation-certificates")
        self.assertEqual(ucs["amountAtRiskCr"], 2805.94)
        self.assertEqual(ucs["epistemicLabel"], "missing_evidence")
        self.assertIn("obligations", ucs["surfaces"])
        series = {row["period"]: row["value"] for row in ucs["series"]}
        self.assertEqual(series["2022-23"], 1435.43)
        self.assertEqual(series["2023-24"], 2805.94)
        self.assertIn("111", ucs["amountNote"])
        self.assertIn("48", ucs["series"][0]["note"])

    def test_fiscal_deficit_against_tnfr_target(self):
        deficit = flag("fiscal-deficit-tnfr-target")
        self.assertEqual(deficit["epistemicLabel"], "rule_not_kept_as_read")
        self.assertEqual(deficit["series"][0]["value"], 3.32)
        self.assertIn("3%", deficit["thresholdSource"])

    def test_unregularised_excess_is_single_sourced_on_both_surfaces(self):
        excess = flag("unregularised-excess-expenditure")
        self.assertIn("exceptions", excess["surfaces"])
        self.assertIn("obligations", excess["surfaces"])
        series = {row["period"]: row["value"] for row in excess["series"]}
        self.assertEqual(series["2014-22"], 2854.07)

    def test_no_press_reported_mgnrega_social_audit_figures(self):
        # TN MGNREGA social-audit 2024-25 figures are press-reported in the
        # research and must never enter this dataset.
        for forbidden in ("17,128", "17128", "30,068", "30068",
                          "6,301", "78,784", "78784"):
            self.assertNotIn(forbidden, RAW)


class DetectionChainTest(unittest.TestCase):
    def test_state_anchors(self):
        anchors = DETECTION["chain"]["stateAnchors"]
        self.assertEqual(anchors["snaUnspent"]["valueCr"], 10083.87)
        releases = {row["period"]: row["valueCr"] for row in anchors["cssReleasesToState"]["series"]}
        self.assertEqual(releases["2023-24"], 28018.59)
        self.assertEqual(releases["2024-25"], 17674.73)
        # Snippet-only transfer totals stay a gap, never a value.
        self.assertIsNone(anchors["transferredToSna"]["valueCr"])
        self.assertEqual(anchors["transferredToSna"]["status"], "point_evidence_gap")

    def test_jjm_chain_has_all_five_hops(self):
        schemes = DETECTION["chain"]["schemes"]
        self.assertEqual(len(schemes), 1)
        jjm = schemes[0]
        self.assertEqual(jjm["id"], "jal-jeevan-mission")
        hops = jjm["hops"]
        self.assertEqual([h["hop"] for h in hops],
                         ["allocated", "released_centre", "received_state",
                          "transferred_sna", "spent"])
        for h in hops:
            with self.subTest(hop=h["hop"]):
                self.assertIn(h["status"], HOP_STATUSES)
        statuses = {h["hop"]: h["status"] for h in hops}
        self.assertEqual(statuses["received_state"], "not_published")
        self.assertEqual(statuses["transferred_sna"], "not_published")
        values = {h["hop"]: h["valueCr"] for h in hops}
        self.assertEqual(values["allocated"], 3615.56)
        self.assertEqual(values["released_centre"], 2617.10)
        self.assertEqual(values["spent"], 2617.49)
        self.assertIn("2023-24", jjm["yearLabellingCaution"])
        self.assertIn("latest year published in this form", jjm["yearLabellingCaution"])

    def test_chain_value_rules_hold_on_release_data(self):
        validate_chain_value_rules(DETECTION["chain"])

    def test_point_evidence_hop_requires_numeric_value(self):
        chain = copy.deepcopy(DETECTION["chain"])
        hop = chain["schemes"][0]["hops"][0]
        hop["status"] = "point_evidence"
        hop["valueCr"] = None
        with self.assertRaises(AssertionError):
            validate_chain_value_rules(chain)
        hop["valueCr"] = "not-a-number"
        with self.assertRaises(AssertionError):
            validate_chain_value_rules(chain)
        hop["valueCr"] = 123.45
        validate_chain_value_rules(chain)

    def test_gap_status_anchor_must_have_null_value(self):
        chain = copy.deepcopy(DETECTION["chain"])
        anchor = chain["stateAnchors"]["transferredToSna"]
        self.assertIn(anchor["status"], GAP_STATUSES)
        self.assertIsNone(anchor["valueCr"])
        anchor["valueCr"] = 123.45
        with self.assertRaises(AssertionError):
            validate_chain_value_rules(chain)

    def test_chain_cautions_present(self):
        chain = DETECTION["chain"]
        self.assertIn("all-India", chain["caution"])
        self.assertIn("never be shown as Tamil Nadu data", chain["caution"])
        self.assertIn("not yet chained", chain["notCovered"])

    def test_not_covered_names_use_expanded_official_forms(self):
        # Third sweep Fix A: the not-covered schemes are named in their full
        # official forms (with the PMAY-Gramin acronym kept in parentheses),
        # so natural citizen name forms can match them.
        not_covered = DETECTION["chain"]["notCovered"]
        self.assertIn("Samagra Shiksha Abhiyan", not_covered)
        self.assertIn("the National Health Mission", not_covered)
        self.assertIn("Pradhan Mantri Awaas Yojana-Gramin (PMAY-Gramin)", not_covered)
        self.assertIn("Samagra Shiksha", not_covered)
        self.assertIn("PMAY-Gramin", not_covered)


if __name__ == "__main__":
    unittest.main()
