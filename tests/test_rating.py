
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import database
from modules import directories, gradebook, rating


class RatingTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "rating_test.db"

        self.patch_db = patch.object(
            database, "DB_PATH", self.db_path
        )
        self.patch_db.start()

        database.initialize_database()

        directories.add_group("ИС-21")
        group_id = directories.list_groups()[0]["id"]

        directories.add_student(
            "Иванов Иван Иванович", group_id
        )
        directories.add_student(
            "Петров Пётр Петрович", group_id
        )

        directories.add_discipline("Информатика")

        students = directories.list_students()

        self.student_id = students[0]["id"]
        self.discipline_id = directories.list_disciplines()[0]["id"]

    def tearDown(self):
        self.patch_db.stop()
        self.temp_dir.cleanup()

    def test_rating_is_average_of_all_grades(self):
        gradebook.add_grade(
            self.student_id, self.discipline_id, 5, "2026-11-20"
        )
        gradebook.add_grade(
            self.student_id, self.discipline_id, 3, "2026-11-21"
        )

        rows = rating.list_student_ratings()

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["average_grade"], 4.0)
        self.assertEqual(rows[0]["grades_count"], 2)

    def test_latest_grade_two_creates_debt(self):
        gradebook.add_grade(
            self.student_id, self.discipline_id, 4, "2026-11-20"
        )
        gradebook.add_grade(
            self.student_id, self.discipline_id, 2, "2026-11-21"
        )

        debts = rating.list_academic_debts()

        self.assertEqual(len(debts), 1)
        self.assertEqual(debts[0]["last_grade"], 2)

    def test_improved_latest_grade_removes_debt(self):
        gradebook.add_grade(
            self.student_id, self.discipline_id, 2, "2026-11-20"
        )
        gradebook.add_grade(
            self.student_id, self.discipline_id, 3, "2026-11-21"
        )

        self.assertEqual(
            rating.list_academic_debts(), []
        )

    def test_student_without_grades_is_not_in_rating(self):
        self.assertEqual(
            rating.list_student_ratings(), []
        )


if __name__ == "__main__":
    unittest.main()
