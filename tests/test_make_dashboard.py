import sqlite3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from make_dashboard import guided_data, render_dashboard


class GuidedDashboardTest(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.executescript((ROOT / "sql" / "schema.sql").read_text(encoding="utf-8"))

    def test_guided_results_distinguish_installed_stations(self):
        self.conn.executemany(
            """INSERT INTO velib_stations
               (stationcode, name, is_installed, is_renting, is_returning,
                numbikesavailable, nom_arrondissement_communes)
               VALUES (?, 'Station', ?, 1, 1, ?, ?)""",
            [("1", 1, 0, "L'Haÿ <test>"), ("2", 1, 5, "L'Haÿ <test>"),
             ("3", 0, 7, "L'Haÿ <test>"), ("4", 1, None, "Autre")],
        )
        data = {row["commune"]: row["results"] for row in guided_data(self.conn)}
        self.assertEqual(data["L'Haÿ <test>"], {"stations": 3, "vides": 1, "velos": 5})
        self.assertIsNone(data["Autre"]["velos"])
        html = render_dashboard(self.conn)
        self.assertIn("L&#x27;Haÿ &lt;test&gt;", html)
        self.assertNotIn("L'Haÿ <test>", html)
        self.assertIn("L'Ha\\u00ff \\u003ctest\\u003e", html)

    def test_empty_database_disables_form(self):
        html = render_dashboard(self.conn)
        self.assertIn("Aucune commune renseignée dans la base.", html)
        self.assertIn('<button type="submit" disabled>', html)

    def test_map_preview_is_embedded_with_source_warning(self):
        html = render_dashboard(self.conn)
        self.assertIn('src="velib_map.html"', html)
        self.assertIn("une connexion Internet", html)
        self.assertIn("peuvent donc différer", html)


if __name__ == "__main__":
    unittest.main()
