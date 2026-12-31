"""Contract tests for vectorport (ADR-0101)."""

from __future__ import annotations

import hashlib
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import vectorport  # noqa: E402

DIG = hashlib.sha256(b"fixture").hexdigest()
VEC8 = [0.412, -0.221, 0.638, 0.105, -0.553, 0.287, 0.190, -0.074]
VEC8B = [0.377, -0.264, 0.601, 0.142, -0.498, 0.311, 0.228, -0.091]


def _index(**kw):
    return vectorport.make_index("test-index", 8, **kw)


class TestAdapterDeclaration(unittest.TestCase):
    """Exact scan is the whole engine; refused dependencies are data."""

    def test_adapter_pinned(self):
        self.assertEqual(vectorport.ADAPTER, "stdlib-exact")
        self.assertEqual(vectorport.__version__, "1.0.0")

    def test_refused_dependencies_are_data(self):
        names = [d["name"] for d in vectorport.REFUSED_DEPENDENCIES]
        self.assertEqual(names, ["hnswlib", "faiss"])
        for dep in vectorport.REFUSED_DEPENDENCIES:
            self.assertIn("dependency-purity", dep["reason"])
            self.assertIn("not licence", dep["reason"])
            self.assertIn(dep["licence"], ("Apache-2.0", "MIT"))

    def test_posture_false_pins(self):
        self.assertFalse(vectorport.APPROXIMATE_NN)
        self.assertFalse(vectorport.EXTRACTS_MEDIA)
        self.assertFalse(vectorport.PERSISTS_VECTORS)

    def test_refusal_texts_name_reasons(self):
        self.assertIn("APPROXIMATE_NN=False", vectorport.ANN_REFUSAL)
        self.assertIn("no seed", vectorport.ANN_REFUSAL)
        self.assertIn("EXTRACTS_MEDIA=False", vectorport.MEDIA_REFUSAL)
        self.assertIn("biometric PHI", vectorport.MEDIA_REFUSAL)
        self.assertIn("PERSISTS_VECTORS=False",
                      vectorport.PERSIST_REFUSAL)


class TestRegistryHygiene(unittest.TestCase):
    """The index registry is closed data: declared dims, known metrics,
    stated status."""

    def test_registry_shape(self):
        self.assertEqual(len(vectorport.REGISTRY), 3)
        for name, entry in vectorport.REGISTRY.items():
            self.assertIn(entry["metric"], vectorport.METRICS)
            self.assertGreater(entry["dims"], 0)
            self.assertIn(entry["status"], ("adopted", "candidate"))
            self.assertTrue(entry["owner"])
            self.assertTrue(entry["note"])

    def test_adopted_from_birth(self):
        adopted = [n for n, e in vectorport.REGISTRY.items()
                   if e["status"] == "adopted"]
        self.assertEqual(adopted, ["ministry-av-embeddings"])
        self.assertEqual(vectorport.ADOPTERS, ("packages/mjepa",))

    def test_unknown_index_refused_names_candidates(self):
        with self.assertRaises(vectorport.VectorRefusal) as ctx:
            vectorport.make_from_registry("not-an-index")
        self.assertIn("not-an-index", str(ctx.exception))
        self.assertIn("ministry-av-embeddings", str(ctx.exception))

    def test_from_registry_uses_declared_dims(self):
        index = vectorport.make_from_registry("ministry-av-embeddings")
        self.assertEqual(index["dims"], 8)
        self.assertEqual(index["metric"], "cosine")
        self.assertEqual(index["owner"], "mjepa:ministry-av-retrieval")


class TestGates(unittest.TestCase):
    """Every gate refuses with a named reason."""

    def test_metric_gate(self):
        with self.assertRaises(vectorport.VectorRefusal) as ctx:
            vectorport.make_index("x", 8, metric="manhattan")
        msg = str(ctx.exception)
        self.assertIn("manhattan", msg)
        self.assertIn("cosine", msg)

    def test_dims_gate(self):
        for bad in (0, -1, "8", 8.5, True, None):
            with self.assertRaises(vectorport.VectorRefusal):
                vectorport.make_index("x", bad)

    def test_vector_length_refused_names_declared_observed(self):
        index = _index()
        with self.assertRaises(vectorport.VectorRefusal) as ctx:
            vectorport.add(index, "a", [0.1] * 7, DIG)
        self.assertIn("declared 8, observed 7", str(ctx.exception))

    def test_nan_inf_refused(self):
        index = _index()
        for bad in (float("nan"), float("inf"), float("-inf")):
            with self.assertRaises(vectorport.VectorRefusal) as ctx:
                vectorport.add(index, "a", [0.1, bad] + [0.1] * 6, DIG)
            self.assertIn("NaN/Inf is not a vector", str(ctx.exception))

    def test_bool_component_refused(self):
        index = _index()
        with self.assertRaises(vectorport.VectorRefusal) as ctx:
            vectorport.add(index, "a", [0.1, True] + [0.1] * 6, DIG)
        self.assertIn("bools are not numbers", str(ctx.exception))

    def test_zero_norm_cosine_refused(self):
        index = _index()
        with self.assertRaises(vectorport.VectorRefusal) as ctx:
            vectorport.add(index, "a", [0.0] * 8, DIG)
        self.assertIn("absence is not a direction", str(ctx.exception))

    def test_zero_norm_allowed_under_dot(self):
        index = _index(metric="dot")
        vectorport.add(index, "a", [0.0] * 8, DIG)
        self.assertEqual(len(index["vectors"]), 1)

    def test_k_gate(self):
        index = _index()
        vectorport.add(index, "a", VEC8, DIG)
        for bad in (0, -3, "3", 1.5, True, None):
            with self.assertRaises(vectorport.VectorRefusal):
                vectorport.query(index, VEC8, k=bad)

    def test_id_gate(self):
        index = _index()
        for bad in ("", None, 7):
            with self.assertRaises(vectorport.VectorRefusal):
                vectorport.add(index, bad, VEC8, DIG)

    def test_digest_gate(self):
        index = _index()
        for bad in ("abc", "Z" * 64, DIG.upper(), DIG[:-1], None):
            with self.assertRaises(vectorport.VectorRefusal) as ctx:
                vectorport.add(index, "a", VEC8, bad)
            self.assertIn("checksum is the contract", str(ctx.exception))


class TestAbsenceIsNotAValue(unittest.TestCase):
    def test_empty_index_states_empty(self):
        index = _index()
        result = vectorport.query(index, VEC8, k=3)
        self.assertTrue(result["empty"])
        self.assertEqual(result["matches"], [])
        self.assertEqual(result["returned"], 0)
        self.assertIn("absence stated", result["stated"])

    def test_delete_absent_refused(self):
        index = _index()
        with self.assertRaises(vectorport.VectorRefusal) as ctx:
            vectorport.delete(index, "not-there")
        self.assertIn("absence is not a value", str(ctx.exception))

    def test_truncation_stated(self):
        index = _index()
        vectorport.add(index, "a", VEC8, DIG)
        vectorport.add(index, "b", VEC8B, DIG)
        result = vectorport.query(index, VEC8, k=99)
        self.assertTrue(result["truncated"])
        self.assertEqual(result["returned"], 2)
        self.assertEqual(result["population"], 2)

    def test_duplicate_refused_unless_upsert_declared(self):
        index = _index()
        vectorport.add(index, "a", VEC8, DIG)
        with self.assertRaises(vectorport.VectorRefusal) as ctx:
            vectorport.add(index, "a", VEC8B, DIG)
        self.assertIn("upsert must be declared", str(ctx.exception))
        upserting = _index(upsert=True)
        vectorport.add(upserting, "a", VEC8, DIG)
        replaced = vectorport.add(upserting, "a", VEC8B, DIG)
        self.assertTrue(replaced["upserted"])
        self.assertEqual(len(upserting["vectors"]), 1)
        self.assertEqual(upserting["vectors"][0]["vector"][0], VEC8B[0])

    def test_delete_present_works(self):
        index = _index()
        vectorport.add(index, "a", VEC8, DIG)
        self.assertTrue(vectorport.delete(index, "a")["deleted"])
        self.assertEqual(index["vectors"], [])


class TestStatedRefusals(unittest.TestCase):
    def test_media_refused(self):
        index = _index()
        with self.assertRaises(vectorport.VectorRefusal) as ctx:
            vectorport.add_media(index, b"\x00raw", DIG)
        self.assertIn("EXTRACTS_MEDIA=False", str(ctx.exception))

    def test_persist_refused(self):
        index = _index()
        with self.assertRaises(vectorport.VectorRefusal) as ctx:
            vectorport.persist(index)
        self.assertIn("PERSISTS_VECTORS=False", str(ctx.exception))
        self.assertIn("insertion log", str(ctx.exception))


class TestQuerySemantics(unittest.TestCase):
    def _populated(self):
        index = _index()
        vectorport.add(index, "a", VEC8, DIG)
        vectorport.add(index, "b", VEC8B, DIG)
        vectorport.add(index, "c", [-0.5, 0.4, -0.1, 0.6, 0.2, -0.3,
                                    0.1, 0.25], DIG)
        return index

    def test_self_is_top_hit(self):
        result = vectorport.query(self._populated(), VEC8, k=3)
        self.assertEqual(result["matches"][0]["id"], "a")
        self.assertAlmostEqual(result["matches"][0]["score"], 1.0,
                               places=9)
        self.assertEqual([m["rank"] for m in result["matches"]],
                         [1, 2, 3])

    def test_tie_break_by_id_ascending(self):
        index = _index()
        vectorport.add(index, "zeta", VEC8, DIG)
        vectorport.add(index, "alpha", VEC8, DIG)
        result = vectorport.query(index, VEC8, k=2)
        self.assertEqual([m["id"] for m in result["matches"]],
                         ["alpha", "zeta"])

    def test_l2_negative_distance(self):
        index = vectorport.make_index("l2x", 2, metric="l2")
        vectorport.add(index, "near", [0.0, 1.0], DIG)
        vectorport.add(index, "far", [0.0, 5.0], DIG)
        result = vectorport.query(index, [0.0, 0.0], k=2)
        self.assertEqual(result["matches"][0]["id"], "near")
        self.assertAlmostEqual(result["matches"][0]["score"], -1.0)

    def test_dot_metric(self):
        index = vectorport.make_index("dx", 2, metric="dot")
        vectorport.add(index, "a", [1.0, 0.0], DIG)
        vectorport.add(index, "b", [0.0, 1.0], DIG)
        result = vectorport.query(index, [1.0, 0.0], k=2)
        self.assertEqual(result["matches"][0]["id"], "a")

    def test_matches_carry_digest(self):
        result = vectorport.query(self._populated(), VEC8, k=1)
        self.assertEqual(result["matches"][0]["digest"], DIG)

    def test_rebuild_digest_deterministic(self):
        a = self._populated()
        b = self._populated()
        self.assertEqual(vectorport.rebuild_digest(a),
                         vectorport.rebuild_digest(b))
        vectorport.add(b, "extra", [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7,
                                    0.8], DIG)
        self.assertNotEqual(vectorport.rebuild_digest(a),
                            vectorport.rebuild_digest(b))

    def test_query_deterministic_across_runs(self):
        first = vectorport.query(self._populated(), VEC8, k=3)
        second = vectorport.query(self._populated(), VEC8, k=3)
        self.assertEqual(first, second)


class TestCensus(unittest.TestCase):
    def test_census_shape(self):
        c = vectorport.census()
        self.assertEqual(c["adapter"], "stdlib-exact")
        self.assertEqual(c["posture"],
                         {"approximate_nn": False,
                          "extracts_media": False,
                          "persists_vectors": False})
        self.assertEqual(c["metric_count"], 3)
        self.assertEqual(c["entry_count"], 3)
        self.assertEqual(c["adopted"], ["ministry-av-embeddings"])
        self.assertEqual(c["adopter_count"], 1)
        self.assertTrue(c["adopted_from_birth"])
        self.assertEqual(c["remainder_count"], 2)
        self.assertEqual(c["remainder_severity"], "amber")
        self.assertIn("scope", c)
        self.assertEqual(c["refused_dependencies"], ["hnswlib", "faiss"])


if __name__ == "__main__":
    unittest.main()


class TestBenchReport(unittest.TestCase):
    def test_engine_and_budget(self):
        import vectorport  # noqa: E402
        rep = vectorport.bench_report()
        self.assertTrue(rep["engine"].startswith(
            "benchgate:benchgate@"))
        self.assertEqual(rep["result"]["operation"],
                         "vector-scan-1k")
        self.assertTrue(rep["result"]["within_budget"])
        self.assertEqual(len(rep["result"]["samples"]), 5)

    def test_adopted_from_birth(self):
        import vectorport  # noqa: E402
        self.assertIn("wave 72",
                      vectorport.bench_report()[
                          "adopted_from_birth"])
