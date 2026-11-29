import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import database
from modules import directories, gradebook, reports


class ReportsTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "reports_test.db"
        self.patch_db = patch.object(database, "DB_PATH", self.db_path)
        self.patch_db.start()
        database.initialize_database()

        directories.add_group("ИС-21")
        directories.add_group("ИС-22")
        groups = {row["name"]: row["id"] for row in directories.list_groups()}
        directories.add_student("Иванов Иван Иванович", groups["ИС-21"])
        directories.add_student("Петров Пётр Петрович", groups["ИС-22"])
        self.student_id = directories.list_students()[0]["id"]
        directories.add_discipline("Информатика")
        self.discipline_id = directories.list_disciplines()[0]["id"]

    def tearDown(self):
        self.patch_db.stop()
        self.temp_dir.cleanup()

    def test_discipline_report_contains_all_students(self):
        gradebook.add_grade(self.student_id, self.discipline_id, 5, "2026-11-20")
        rows = reports.list_discipline_gradebook(self.discipline_id)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["grade"], 5)
        self.assertIsNone(rows[1]["grade"])

    def test_group_statistics(self):
        gradebook.add_grade(self.student_id, self.discipline_id, 5, "2026-11-20")
        gradebook.add_grade(self.student_id, self.discipline_id, 3, "2026-11-21")
        rows = reports.list_group_statistics()
        group_21 = next(row for row in rows if row["group_name"] == "ИС-21")
        self.assertEqual(group_21["students_count"], 1)
        self.assertEqual(group_21["grades_count"], 2)
        self.assertEqual(group_21["average_grade"], 4.0)
        self.assertEqual(group_21["satisfactory_percent"], 100.0)

    def test_group_without_grades_is_included(self):
        rows = reports.list_group_statistics()
        group_22 = next(row for row in rows if row["group_name"] == "ИС-22")
        self.assertEqual(group_22["students_count"], 1)
        self.assertEqual(group_22["grades_count"], 0)
        self.assertIsNone(group_22["average_grade"])

    def test_csv_export(self):
        file_path = Path(self.temp_dir.name) / "report.csv"
        reports.export_to_csv(file_path, ["Студент", "Оценка"], [["Иванов", 5]])
        with file_path.open("r", encoding="utf-8-sig", newline="") as file:
            rows = list(csv.reader(file, delimiter=";"))
        self.assertEqual(rows, [["Студент", "Оценка"], ["Иванов", "5"]])

    def test_empty_discipline_is_rejected(self):
        with self.assertRaises(ValueError):
            reports.list_discipline_gradebook(None)


if __name__ == "__main__":
    unittest.main()
