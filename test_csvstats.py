import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from csvstats import main, summarize_column, summarize_csv, to_number

SAMPLE = Path(__file__).with_name("sample.csv")


class ToNumberTests(unittest.TestCase):
    def test_plain_and_formatted(self):
        self.assertEqual(to_number("42"), 42.0)
        self.assertEqual(to_number(" 1,250.5 "), 1250.5)
        self.assertEqual(to_number("15%"), 15.0)

    def test_rejects_text_and_nan(self):
        self.assertIsNone(to_number("abc"))
        self.assertIsNone(to_number("nan"))


class SummarizeColumnTests(unittest.TestCase):
    def test_numeric_column(self):
        s = summarize_column("n", ["1", "2", "3", "4", ""])
        self.assertEqual(s["type"], "numeric")
        self.assertEqual(s["missing"], 1)
        self.assertEqual(s["mean"], 2.5)
        self.assertEqual(s["median"], 2.5)
        self.assertEqual(s["sum"], 10)

    def test_text_column_top_values(self):
        s = summarize_column("city", ["Pune", "Mysuru", "Pune", "NA"])
        self.assertEqual(s["type"], "text")
        self.assertEqual(s["top"][0], ("Pune", 2))
        self.assertEqual(s["missing"], 1)

    def test_mixed_column_is_text(self):
        self.assertEqual(summarize_column("x", ["1", "two"])["type"], "text")

    def test_empty_column(self):
        self.assertEqual(summarize_column("x", ["", "n/a"])["type"], "empty")


class SummarizeCsvTests(unittest.TestCase):
    def test_semicolon_detected(self):
        out = summarize_csv("a;b\n1;x\n3;y\n")
        self.assertEqual([s["column"] for s in out], ["a", "b"])
        self.assertEqual(out[0]["mean"], 2)

    def test_column_selection_and_unknown(self):
        out = summarize_csv("a,b\n1,2\n", columns=["b"])
        self.assertEqual(len(out), 1)
        with self.assertRaises(ValueError):
            summarize_csv("a,b\n1,2\n", columns=["zzz"])

    def test_short_rows_count_as_missing(self):
        out = summarize_csv("a,b\n1,2\n3\n")
        self.assertEqual(out[1]["missing"], 1)

    def test_empty_input(self):
        with self.assertRaises(ValueError):
            summarize_csv("   ")


class CliTests(unittest.TestCase):
    def test_json_output_on_sample(self):
        buf = StringIO()
        with redirect_stdout(buf):
            code = main([str(SAMPLE), "--json", "-c", "price,city"])
        self.assertEqual(code, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data[0]["type"], "numeric")
        self.assertEqual(data[1]["type"], "text")

    def test_missing_file(self):
        self.assertEqual(main(["does-not-exist.csv"]), 1)


if __name__ == "__main__":
    unittest.main()
