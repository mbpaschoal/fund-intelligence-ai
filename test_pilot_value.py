import json
import unittest

from pilot_value import _decision, paired_lots, report


class PilotValueTests(unittest.TestCase):
    def setUp(self):
        self.report = report()
        self.family = self.report["profiles"]["family_office"]
        self.institutional = self.report["profiles"]["institutional"]

    def test_synthetic_json_contract_and_equivalent_lots(self):
        payload = json.loads(json.dumps(self.report, allow_nan=False))
        self.assertEqual(payload["classification"], "synthetic_simulation")
        self.assertEqual(payload["actual_spend_brl"], 0)
        self.assertEqual(payload["horizon_months"], 12)
        for profile in payload["profiles"].values():
            with self.subTest(profile=profile["profile"]["buyer"]):
                self.assertEqual([lot["order"] for lot in profile["paired_lots"]],
                                 [["manual", "assisted"], ["assisted", "manual"]])
                for lot in profile["paired_lots"]:
                    self.assertEqual(lot["items_per_workflow"], 1)
                    for outcome in lot["observations"].values():
                        self.assertTrue(outcome["result"]["source_linked"])
                        self.assertEqual(outcome["result"]["disposition"], "hold_for_review")
                        self.assertEqual(outcome["result"], lot["expected"])
                        self.assertEqual(outcome["total_minutes"], sum(outcome["minutes"].values()))
                        self.assertGreater(outcome["minutes"]["review"], 0)
                        self.assertGreater(outcome["minutes"]["rework"], 0)

    def test_base_value_uses_realizable_benefit_only(self):
        base = self.institutional["alternatives"]["build"]["base"]
        self.assertEqual(base["assumptions"]["manual_minutes_per_item"], 48)
        self.assertEqual(base["assumptions"]["assisted_minutes_per_item"], 28)
        self.assertEqual(base["baseline_handling_cost_brl"], 820800)
        self.assertEqual(base["hours_released"], 2520)
        self.assertEqual(base["capacity_brl"], 239400)
        self.assertEqual(base["realizable_brl"], 119700)
        self.assertEqual(base["costs"]["once_brl"],
                         {"implementation": 10000, "integration": 5400, "training": 2100})
        self.assertEqual(base["costs"]["monthly_brl"],
                         {"infrastructure": 200, "maintenance": 1100, "supervision": 800,
                          "support": 500, "license": 0})
        self.assertEqual(base["total_incremental_cost_brl"], 48700)
        self.assertEqual(base["net_brl"], 71000)
        self.assertAlmostEqual(base["roi"], 71000 / 48700, places=6)
        self.assertAlmostEqual(base["payback_months"], 17500 / 7375, places=6)

    def test_downside_blocks_family_office_investment(self):
        for profile in (self.family, self.institutional):
            self.assertEqual(set(profile["alternatives"]), {"build", "contract", "maintain"})
            for scenarios in profile["alternatives"].values():
                self.assertEqual(set(scenarios), {"conservative", "base", "optimistic"})
        self.assertEqual(self.family["investment"]["choice"], "maintain")
        self.assertTrue(self.family["investment"]["gates"]["build"]["nonnegative_base_net"])
        self.assertFalse(self.family["investment"]["gates"]["build"]["downside_within_budget"])
        self.assertEqual(self.institutional["investment"]["choice"], "build")
        self.assertEqual(self.family["decision"]["action"], "stop")

    def test_extreme_inputs(self):
        for profile in (self.family, self.institutional):
            with self.subTest(profile=profile["profile"]["buyer"]):
                extremes = profile["extremes"]
                self.assertEqual(extremes["zero_adoption"]["hours_released"], 0)
                self.assertEqual(extremes["zero_adoption"]["roi"], -1)
                self.assertIsNone(extremes["high_cost"]["payback_months"])
                self.assertLess(extremes["high_cost"]["net_brl"], 0)
                negative = extremes["negative_gain"]
                self.assertLess(negative["hours_released"], 0)
                self.assertEqual(negative["capacity_brl"], negative["realizable_brl"])
                self.assertIsNone(negative["payback_months"])
                self.assertIsNone(extremes["zero_cost"]["roi"])
                self.assertEqual(extremes["zero_cost"]["payback_months"], 0)
                self.assertGreater(extremes["zero_conversion"]["capacity_brl"], 0)
                self.assertEqual(extremes["zero_conversion"]["realizable_brl"], 0)

    def test_role_activation_repeat_denominators_and_gate_counterexamples(self):
        adoption = self.institutional["adoption"]
        self.assertEqual((adoption["invited"], adoption["trained"], adoption["declined"]), (6, 5, 1))
        self.assertEqual((adoption["activated"], adoption["repeated"]), (5, 4))
        self.assertEqual(adoption["activation_rate"], 5 / 6)
        self.assertEqual(adoption["repeat_rate_among_activated"], 4 / 5)
        for instructions in self.report["first_use"].values():
            self.assertEqual(set(instructions), {"en", "pt-BR"})
        self.assertEqual(self.institutional["decision"]["action"], "expand")
        for scenario, action, failed_gate in (
            ("evidence_loss", "stop", "quality"),
            ("unrestored_batch", "stop", "recovery_rehearsed"),
            ("delayed_support", "correct", "activation"),
        ):
            with self.subTest(scenario=scenario):
                decision = self.institutional["counterexamples"][scenario]
                self.assertFalse(decision["gates"][failed_gate])
                self.assertEqual(decision["action"], action)
                self.assertTrue(decision["fallback"])
                self.assertTrue(decision["retest"])

    def test_maintenance_queue_changes_after_evidence_is_restored(self):
        maintenance = self.report["maintenance"]
        self.assertEqual([issue["priority"] for issue in maintenance["multiple_signals"]["queue"]], [0, 2, 3])
        self.assertEqual([issue["priority"] for issue in maintenance["evidence_restored"]["queue"]], [2, 3])
        self.assertEqual(maintenance["multiple_signals"]["queue"][0]["id"], "source_missing")
        self.assertEqual(maintenance["evidence_restored"]["queue"][0]["owner"], "Operations lead")

    def test_missing_or_incomplete_pairs_block_expansion(self):
        missing_workflow = paired_lots("institutional")
        del missing_workflow[1]["observations"]["manual"]
        missing_result = paired_lots("institutional")
        del missing_result[1]["observations"]["assisted"]["result"]
        for records in ([], missing_workflow, missing_result, missing_workflow[:1], missing_workflow[:1]*2):
            with self.subTest(records=records):
                decision = _decision(self.institutional["investment"], records,
                                     self.institutional["adoption"], recoverable=True)
                self.assertFalse(decision["gates"]["quality"])
                self.assertEqual(decision["action"], "stop")

    def test_recovery_evidence_is_required(self):
        with self.assertRaises(TypeError):
            _decision(self.institutional["investment"], paired_lots("institutional"),
                      self.institutional["adoption"])


if __name__ == "__main__":
    unittest.main()
