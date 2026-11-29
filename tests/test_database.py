import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import database
from modules import directories


class DirectoryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"
        self.patch_db = patch.object(database, "DB_PATH", self.db_path)
        self.patch_db.start()
        database.initialize_database()

    def tearDown(self):
        self.patch_db.stop()
        self.temp_dir.cleanup()

    def test_tables_are_created(self):
        with database.get_connection() as connection:
            rows = connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        names = {row["name"] for row in rows}
        self.assertTrue({"groups", "students", "disciplines", "grades"} <= names)

    def test_add_group_student_and_discipline(self):
        directories.add_group("ИС-21")
        group_id = directories.list_groups()[0]["id"]
        directories.add_student("Иванов Иван Иванович", group_id)
        directories.add_discipline("Информатика")
        self.assertEqual(len(directories.list_students()), 1)
        self.assertEqual(len(directories.list_disciplines()), 1)

    def test_empty_values_are_rejected(self):
        with self.assertRaises(ValueError):
            directories.add_group("   ")
        with self.assertRaises(ValueError):
            directories.add_discipline("")
        with self.assertRaises(ValueError):
            directories.add_student("", 1)

    def test_duplicate_group_is_rejected_by_database(self):
        directories.add_group("ИС-21")
        with self.assertRaises(Exception):
            directories.add_group("ИС-21")

    def test_group_in_use_cannot_be_deleted(self):
        directories.add_group("ИС-21")
        group_id = directories.list_groups()[0]["id"]
        directories.add_student("Иванов Иван Иванович", group_id)
        with self.assertRaises(Exception):
            directories.delete_record("groups", group_id)


if __name__ == "__main__":
    unittest.main()
