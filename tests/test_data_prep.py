"""Unit tests for the offline data-preparation core.

These exercise the logic on tiny SYNTHETIC fixtures (made-up hosts/labels). They
do NOT use any real dataset and produce no experimental results. Standard
library only; run with:  python -m unittest

The PSL fixture below is a minimal hand-written snapshot used only to test the
matching rules (normal, multi-part, wildcard, exception).
"""

import unittest

from src.psl import PublicSuffixList, PSLSnapshotMissing, is_ip_literal
from src import load_data
from src.load_data import UrlRecord
from src import split

PSL_FIXTURE = """\
// test snapshot
com
co.uk
uk
*.ck
!www.ck
"""


class TestPSL(unittest.TestCase):
    def setUp(self):
        self.psl = PublicSuffixList.from_text(PSL_FIXTURE)

    def test_simple(self):
        self.assertEqual(self.psl.registered_domain("example.com"), "example.com")
        self.assertEqual(self.psl.registered_domain("a.b.example.com"), "example.com")

    def test_multipart_tld(self):
        self.assertEqual(self.psl.registered_domain("shop.co.uk"), "shop.co.uk")
        self.assertEqual(self.psl.registered_domain("a.b.shop.co.uk"), "shop.co.uk")

    def test_wildcard_and_exception(self):
        # "*.ck" => "foo.ck" is itself a public suffix (no registrable domain)
        self.assertIsNone(self.psl.registered_domain("foo.ck"))
        self.assertEqual(self.psl.registered_domain("bar.foo.ck"), "bar.foo.ck")
        # "!www.ck" exception => public suffix is "ck", so www.ck is registrable
        self.assertEqual(self.psl.registered_domain("www.ck"), "www.ck")

    def test_ip_and_single_label(self):
        self.assertTrue(is_ip_literal("192.168.0.1"))
        self.assertIsNone(self.psl.registered_domain("192.168.0.1"))
        self.assertIsNone(self.psl.registered_domain("localhost"))

    def test_missing_snapshot_fails_clearly(self):
        with self.assertRaises(PSLSnapshotMissing):
            PublicSuffixList.load("/nonexistent/psl/snapshot.dat")


class TestIngest(unittest.TestCase):
    def test_validation_label_map_and_dedup(self):
        rows = [
            {"url": "http://good.example.com/a", "label": "1"},   # raw 1 -> benign 0
            {"url": "HTTP://Good.Example.com/a", "label": "1"},   # dup after normalize
            {"url": "https://bad.example.org/pay", "label": "0"}, # raw 0 -> phishing 1
            {"url": "not a url", "label": "0"},                   # malformed (no scheme)
            {"url": "ftp://host.example.net/x", "label": "9"},    # unmapped label -> drop
        ]
        mapping = {"0": 1, "1": 0}
        records, report = load_data.prepare_records(
            rows, "url", "label", mapping, on_unmapped="drop",
        )
        self.assertEqual(report.total_rows, 5)
        self.assertEqual(report.dropped_malformed, 1)
        self.assertEqual(report.dropped_unmapped_label, 1)
        self.assertEqual(report.duplicates_removed, 1)
        self.assertEqual(report.unique_rows, 2)
        # raw strings are preserved verbatim
        self.assertEqual(records[0].raw_url, "http://good.example.com/a")
        self.assertEqual(report.class_counts, {0: 1, 1: 1})

    def test_on_unmapped_error(self):
        with self.assertRaises(load_data.SchemaError):
            load_data.prepare_records(
                [{"url": "http://a.com/", "label": "7"}],
                "url", "label", {"0": 1, "1": 0}, on_unmapped="error",
            )


def _mk(host, label, path="/"):
    url = f"http://{host}{path}"
    return UrlRecord(raw_url=url, normalized_url=url, host=host, label=label)


class TestSplit(unittest.TestCase):
    def setUp(self):
        self.psl = PublicSuffixList.from_text(PSL_FIXTURE)
        recs = []
        # 12 domains, several URLs each, mixed labels.
        for i in range(12):
            host_base = f"site{i}.example.com"
            for j in range(3):
                recs.append(_mk(f"a{j}.{host_base}", label=(i % 2), path=f"/p{j}"))
        self.records = recs
        self.cfg = {"ratios": {"train": 0.7, "validation": 0.15, "test": 0.15},
                    "seed": 42, "size_tolerance": 0.05}
        self.leak = {"assert_domain_disjoint": True,
                     "assert_no_exact_url_overlap": True, "report_host_overlap": True}

    def test_domain_disjoint_and_checks_pass(self):
        rep = split.prepare_splits(self.records, self.psl, self.cfg, self.leak)
        self.assertTrue(rep.checks["domain_disjoint"])
        self.assertTrue(rep.checks["no_exact_url_overlap"])
        # Every registered domain lands in exactly one split.
        by_split = {}
        for key, s in rep.assignment.items():
            by_split.setdefault(key, set()).add(s)
        self.assertTrue(all(len(v) == 1 for v in by_split.values()))
        # All records accounted for.
        self.assertEqual(sum(rep.sizes.values()), len(self.records))

    def test_deterministic(self):
        a = split.prepare_splits(self.records, self.psl, self.cfg, self.leak).assignment
        b = split.prepare_splits(self.records, self.psl, self.cfg, self.leak).assignment
        self.assertEqual(a, b)

    def test_reports_targets_and_deviation(self):
        rep = split.prepare_splits(self.records, self.psl, self.cfg, self.leak)
        # Targets exist for each split and deviations are computed (not asserted 0).
        for s in ("train", "validation", "test"):
            self.assertIn(s, rep.target_sizes)
            self.assertIn(s, rep.size_deviation)


if __name__ == "__main__":
    unittest.main()
