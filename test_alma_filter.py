from io import StringIO
from pathlib import Path
import csv
import subprocess
import sys
import unittest
from alma_filter import classify_variant, parse_bands, url_passes_filters, screen

EX = Path(__file__).parent / "examples"


class ScreenTests(unittest.TestCase):
    def test_bands(self):
        self.assertEqual(parse_bands("Band 6, 3 6.0 10 7.5"), [3, 6, 10])

    def test_missing(self):
        self.assertEqual(parse_bands(None), [])

    def test_path(self):
        self.assertFalse(url_passes_filters("/_sci.cont.pbcor/a.fits"))

    def test_encoded(self):
        self.assertTrue(url_passes_filters("/A%5Fsci.CONT.pbcor.FITS.GZ?q=1"))

    def test_custom(self):
        self.assertTrue(url_passes_filters("cube.fits", ["cube"]))

    def test_columns(self):
        with self.assertRaisesRegex(ValueError, "access_url"):
            screen(StringIO("band_list\n"), StringIO(), [3])

    def test_output(self):
        output = StringIO()
        with (EX / "synthetic.csv").open() as stream:
            screen(stream, output, [3, 6, 7])
        self.assertEqual(output.getvalue(), (EX / "expected.csv").read_text())

    def test_strict_bands(self):
        self.assertEqual(parse_bands("Band 10, 3.00 6, band 6", strict=True), [3, 6, 10])
        for bad in (None, "", "3-7", "-6", "6 GHz", "6e3", "6.0000000000000001",
                    "0", "11", "6,11", "6,,7", "6 7.5"):
            with self.subTest(value=bad):
                self.assertEqual(parse_bands(bad, strict=True), [])
        self.assertEqual(parse_bands("3-7"), [3, 7])

    def test_direct_only(self):
        root = "https://example.invalid/"
        name = "demo_sci.cont.pbcor.fits"
        for path in ("DataLink/", "%64atalink/", "demo%2F", "demo%5C"):
            with self.subTest(path=path):
                self.assertTrue(url_passes_filters(root + path + name))
                self.assertFalse(url_passes_filters(root + path + name, direct_only=True))
        for path in ("/datalink/" + name, root + name + "%2Egz?q=1#demo"):
            self.assertTrue(url_passes_filters(path, direct_only=True))
        self.assertFalse(url_passes_filters(root + name + ".txt?demo=" + name))

    def test_variants(self):
        cases = {
            "cont": "plain_continuum", "cont-TT0": "mtmfs_tt0",
            "cont_tt1": "mtmfs_tt1", "cont.alpha": "spectral_index_alpha",
            "contsub": "continuum_subtracted", "cont.tt0.alpha": "ambiguous",
            "cont.tt1.tt0": "ambiguous", "cont.tt10": "unknown",
            "cont.alpha2": "unknown", "cube": "unknown", "contact": "unknown",
        }
        for label, expected in cases.items():
            with self.subTest(label=label):
                self.assertEqual(classify_variant(f"demo_sci.{label}.pbcor.fits.gz"), expected)

    def test_selection_and_order(self):
        name = "demo_sci.cont.pbcor.fits"
        url = "https://example.invalid/" + name
        header = "member_ous_uid,band_list,access_url,extra"
        row = f' demo-X ,"7,3,7",{url},demo'
        data = "\n".join([header, row, f" ,3,{url},", f"demo-Y,3,{url},", row,
                          f"demo-Z,3-7,{url},", f"demo-W,3,{url.replace('cont', 'contsub')},"])
        out = StringIO()
        screen(StringIO(data), out, [3, 7], strict_bands=True, variants=["plain_continuum"])
        self.assertEqual(list(csv.reader(StringIO(out.getvalue())))[1:],
                         [["demo-X", "3 7", name], ["demo-Y", "3", name], ["demo-X", "3 7", name]])

    def test_cli(self):
        def run(*options):
            return subprocess.run([sys.executable, "-B", str(EX.parent / "alma_filter.py"),
                                   str(EX / "synthetic.csv"), *options], capture_output=True, text=True)

        result = run("--strict-bands", "--direct-only", "--classify", "--variants",
                     "plain_continuum")
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = (EX / "expected.csv").read_text().splitlines()
        self.assertEqual(result.stdout.splitlines(), [expected[0] + ",variant"] +
                         [line + ",plain_continuum" for line in expected[1:]])
        empty = run("--variants", "mtmfs_tt1")
        self.assertEqual(empty.returncode, 0)
        self.assertEqual(empty.stdout, expected[0] + "\n")
        self.assertEqual(run("--variants", "invalid").returncode, 2)
