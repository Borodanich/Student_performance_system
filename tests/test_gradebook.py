import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import database
from modules import directories, gradebook


class GradebookTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "gradebook_test.db"
        self.patch_db = patch.object(database, "DB_PATH", self.db_path)
        self.patch_db.start()
        database.initialize_database()
        directories.add_group("ИС-21")
        group_id = directories.list_groups()[0]["id"]
        directories.add_student("Иванов Иван Иванович", group_id)
        directories.add_discipline("Информатика")
        self.student_id = directories.list_students()[0]["id"]
        self.discipline_id = directories.list_disciplines()[0]["id"]

    def tearDown(self):
        self.patch_db.stop()
        self.temp_dir.cleanup()

    def test_add_and_list_grade(self):
        gradebook.add_grade(self.student_id, self.discipline_id, 5, "2026-11-27")
        rows = gradebook.list_grades()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["grade"], 5)
        self.assertEqual(rows[0]["full_name"], "Иванов Иван Иванович")

    def test_grade_outside_range_is_rejected(self):
        with self.assertRaises(ValueError):
            gradebook.add_grade(self.student_id, self.discipline_id, 6)

    def test_invalid_date_is_rejected(self):
        with self.assertRaises(ValueError):
            gradebook.add_grade(self.student_id, self.discipline_id, 4, "27.11.2026")

    def test_empty_student_is_rejected(self):
        with self.assertRaises(ValueError):
            gradebook.add_grade(None, self.discipline_id, 4)

    def test_delete_grade(self):
        gradebook.add_grade(self.student_id, self.discipline_id, 3, "2026-11-27")
        grade_id = gradebook.list_grades()[0]["id"]
        gradebook.delete_grade(grade_id)
        self.assertEqual(len(gradebook.list_grades()), 0)


if __name__ == "__main__":
    unittest.main()
