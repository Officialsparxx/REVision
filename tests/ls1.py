"""Check the isolated LS1 reference, with no car, model pack or browser dependency."""

import math
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engines" / "ls1"))
from cad import export_references, load_step, mechanism, verify_solids
from study import master, parameters


class Reference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = master()

    def test_nominals(self):
        data = self.data
        d = data["dimensions"]
        self.assertIsNone(data["hostTransform"])
        self.assertIsNone(d["pinOffset"])
        self.assertIsNone(d["rearFace"])
        self.assertEqual(round(data["displacementCC"]), 5665)  # MY02 p. 45
        self.assertTrue(234.57 <= d["deck"] <= 234.82)
        # Check against GM's earlier AAMA sheets 3A / 4A in their printed units.
        self.assertEqual([round(d[k], 1) for k in ("pitch", "deck", "rod")], [111.8, 234.7, 154.9])
        self.assertEqual([round(d[k], 4) for k in ("journal", "wrist")], [53.328, 23.9985])
        self.assertEqual(tuple(data["firingOrder"]), (1, 8, 7, 2, 6, 5, 4, 3))

    def test_banks(self):
        rows = self.data["cylinders"]
        for bank, side in enumerate(("Left", "Right")):
            group = [c for c in rows if c["bank"] == side]
            self.assertEqual([c["number"] for c in group], list(range(1 + bank, 9, 2)))
            first = group[0]["station"]
            # Rottler EM69ATC p. 5-28. A different front dowel for each bank.
            for c, inch in zip(group, [2.2, 6.6, 11, 15.4], strict=True):
                self.assertAlmostEqual((c["station"] - first) / 25.4 + 2.2, inch)
                x, y, z = c["deckCenter"]
                self.assertEqual(y, c["station"])
                self.assertAlmostEqual(x, z if side == "Left" else -z)
                self.assertAlmostEqual(math.hypot(x, z), 234.696)
                self.assertAlmostEqual(math.dist(c["deckCenter"], c["strokeBase"]), 92)
        self.assertEqual(rows[0]["station"], 0)
        for odd, even in zip(rows[::2], rows[1::2], strict=True):
            self.assertAlmostEqual(even["station"] - odd["station"], 24.09952)
            self.assertAlmostEqual(math.dist(odd["normal"], even["normal"]), math.sqrt(2))

    def test_mechanism(self):
        lines, circles = mechanism(self.data)
        self.assertEqual((len(lines), len(circles)), (25, 16))
        # Paired cylinders share a throw. Check all four vectors at #1 TDC.
        u = 46 / math.sqrt(2)
        for i, (x, z) in enumerate(((u, u), (u, -u), (-u, u), (-u, -u))):
            for n in (2 * i, 2 * i + 1):
                big, pin = lines[2 + 3 * n]
                self.assertAlmostEqual(big[0], x)
                self.assertAlmostEqual(big[2], z)
                self.assertEqual(pin[1], self.data["cylinders"][n]["station"])
                self.assertAlmostEqual(math.dist(big, pin), 154.8892)

    def test_applications(self):
        stock = self.data["stock"]
        self.assertEqual((stock["market"], stock["engine"]), ("US", "LS1"))
        combinations = set()
        for row in stock["applications"]:
            self.assertEqual(set(row), {"make", "model", "generation", "years", "trim", "body",
                                        "transmissions", "notes", "sources"})
            for key in row["sources"]:
                ref = stock["sources"][key]
                self.assertTrue(ref["locator"] and ref["url"].startswith("https://"))
            for year in range(row["years"][0], row["years"][1] + 1):
                self.assertIn(f"gm{year}", row["sources"])
                for trans in row["transmissions"]:
                    key = (row["make"], row["model"], row["trim"], row["body"], year, trans)
                    self.assertNotIn(key, combinations)
                    combinations.add(key)
        expected = set()
        for make, model, trim, body, lo, hi in (
            ("Chevrolet", "Corvette", "Base", "Coupe", 1997, 2004),
            ("Chevrolet", "Corvette", "Base", "Convertible", 1998, 2004),
            ("Chevrolet", "Corvette", "Base", "Hardtop", 1999, 2000),
            ("Chevrolet", "Camaro", "Z28", "Coupe", 1998, 2002),
            ("Chevrolet", "Camaro", "Z28", "Convertible", 1998, 2002),
            ("Pontiac", "Firebird", "Formula", "Coupe", 1998, 2002),
            ("Pontiac", "Firebird", "Trans Am", "Coupe", 1998, 2002),
            ("Pontiac", "Firebird", "Trans Am", "Convertible", 1998, 2002),
            ("Pontiac", "GTO", "Base", "Coupe", 2004, 2004),
        ):
            for year in range(lo, hi + 1):
                expected.add((make, model, trim, body, year, "6-speed manual"))
                if body != "Hardtop":
                    expected.add((make, model, trim, body, year, "4-speed automatic"))
        self.assertEqual(combinations, expected)

    def test_unknown_not_zero(self):
        record = deepcopy(self.data["record"])
        next(d for d in record["dimensions"] if d["id"] == "rearFace")["value"] = 0
        with self.assertRaises(ValueError):
            parameters(record)

    def test_step(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)
            report = export_references(self.data, path)
            self.assertEqual(len(report), 5)
            key = "LS1-displacement-reference.step"
            self.assertEqual(report[key]["reopened"]["solids"], 8)
            self.assertEqual(round(report[key]["reopened"]["volumeMM3"] / 1000), 5665)
            # Test a plausible but incorrect mirrored bank registration.
            wrong = [(c["strokeBase"], c["deckCenter"], [99]) for c in self.data["cylinders"]]
            start, end, diameters = wrong[1]
            wrong[1] = ([start[0], -start[1], start[2]], [end[0], -end[1], end[2]], diameters)
            with self.assertRaises(ValueError):
                verify_solids(load_step(path / key), wrong)
            for part, od, bore, thickness in (
                ("front-seal", 71.7, 54.1, 8.46),
                ("rear-seal", 115, 98, 11),
                ("clutch-facing", 280, 180, 3.3),
            ):
                item = load_step(path / f"LS1-{part}-envelope.step")
                size = verify_solids(item, [((0, 0, 0), (0, thickness, 0), [bore, od])])
                self.assertIsNone(self.data["independentParts"][part]["mm"]["axialPosition"])
                if part == "clutch-facing":
                    # Hold out GM sheet 8A's effective area (cm²).
                    self.assertEqual(round(size["volumeMM3"] / thickness / 100, 1), 361.3)


if __name__ == "__main__":
    unittest.main()
