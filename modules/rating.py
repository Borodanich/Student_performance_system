"""Модуль 3: расчёт рейтинга студентов и академических задолженностей."""
import tkinter as tk
from tkinter import ttk
from database import get_connection
def list_student_ratings():
    """Возвращает рейтинг студентов по среднему арифметическому оценок."""
    with get_connection() as connection:
        return connection.execute("""
            SELECT students.id AS student_id,
                   students.full_name,
                   groups.name AS group_name,
                   ROUND(AVG(grades.grade), 2) AS average_grade,
                   COUNT(grades.id) AS grades_count
            FROM students
            JOIN groups ON groups.id = students.group_id
            JOIN grades ON grades.student_id = students.id
            GROUP BY students.id, students.full_name, groups.name
            ORDER BY average_grade DESC, groups.name, students.full_name
        """).fetchall()
def list_academic_debts():
    """Возвращает дисциплины, по которым последняя оценка равна 2."""
    with get_connection() as connection:
        return connection.execute("""
            SELECT students.id AS student_id,
                   students.full_name,
                   groups.name AS group_name,
                   disciplines.name AS discipline_name,
                   latest.grade AS last_grade,
                   latest.grade_date
            FROM (
                SELECT g1.student_id, g1.discipline_id,
                       g1.grade, g1.grade_date, g1.id
                FROM grades AS g1
                WHERE g1.id = (
                    SELECT g2.id
                    FROM grades AS g2
                    WHERE g2.student_id = g1.student_id
                      AND g2.discipline_id = g1.discipline_id
                    ORDER BY g2.grade_date DESC, g2.id DESC
                    LIMIT 1
                )
            ) AS latest
            JOIN students ON students.id = latest.student_id
            JOIN groups ON groups.id = students.group_id
            JOIN disciplines ON disciplines.id = latest.discipline_id
            WHERE latest.grade = 2
            ORDER BY groups.name, students.full_name, disciplines.name
        """).fetchall()
class RatingFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=12)
        self._build_interface()
        self.refresh_all()
    def _build_interface(self):
        description = (
            "Рейтинг рассчитывается как среднее арифметическое "
            "всех оценок студента. Задолженность фиксируется, "
            "если последняя оценка по дисциплине — 2."
        )
        ttk.Label(
            self,
            text=description,
            wraplength=900
        ).pack(anchor="w", pady=(0, 10))
        # Таблица рейтинга студентов
        ttk.Label(
            self,
            text="Рейтинг студентов",
            font=("Arial", 11, "bold")
        ).pack(anchor="w", pady=(0, 5))
        rating_columns = (
            "position",
            "full_name",
            "group_name",
            "average_grade",
            "grades_count"
        )
        self.rating_tree = ttk.Treeview(
            self,
            columns=rating_columns,
            show="headings",
            height=8
        )
        rating_headings = {
            "position": "Место",
            "full_name": "Студент",
            "group_name": "Группа",
            "average_grade": "Средний балл",
            "grades_count": "Количество оценок"
        }
        rating_widths = {
            "position": 65,
            "full_name": 300,
            "group_name": 120,
            "average_grade": 130,
            "grades_count": 150
        }
        for column in rating_columns:
            self.rating_tree.heading(
                column,
                text=rating_headings[column]
            )
            self.rating_tree.column(
                column,
                width=rating_widths[column],
                anchor="center" if column != "full_name" else "w"
            )
        self.rating_tree.pack(
            fill="both",
            expand=True,
            pady=(0, 12)
        )
        # Таблица задолженностей
        ttk.Label(
            self,
            text="Академические задолженности",
            font=("Arial", 11, "bold")
        ).pack(anchor="w", pady=(0, 5))
        debt_columns = (
            "full_name",
            "group_name",
            "discipline_name",
            "last_grade",
            "grade_date"
        )
        self.debt_tree = ttk.Treeview(
            self,
            columns=debt_columns,
            show="headings",
            height=7
        )
        debt_headings = {
            "full_name": "Студент",
            "group_name": "Группа",
            "discipline_name": "Дисциплина",
            "last_grade": "Последняя оценка",
            "grade_date": "Дата"
        }
        debt_widths = {
            "full_name": 260,
            "group_name": 110,
            "discipline_name": 220,
            "last_grade": 130,
            "grade_date": 120
        }
        for column in debt_columns:
            self.debt_tree.heading(
                column,
                text=debt_headings[column]
            )
            self.debt_tree.column(
                column,
                width=debt_widths[column],
                anchor="center"
                if column in ("last_grade", "grade_date")
                else "w"
            )
        self.debt_tree.pack(fill="both", expand=True)
        ttk.Button(
            self,
            text="Обновить расчёты",
            command=self.refresh_all
        ).pack(anchor="w", pady=(10, 0))

    def refresh_all(self):

        self.rating_tree.delete(
            *self.rating_tree.get_children()
        )

        for position, row in enumerate(
            list_student_ratings(), start=1
        ):
            self.rating_tree.insert(
                "",
                "end",
                values=(
                    position,
                    row["full_name"],
                    row["group_name"],
                    f'{row["average_grade"]:.2f}',
                    row["grades_count"]
                )
            )
        self.debt_tree.delete(
            *self.debt_tree.get_children()
        )
        for row in list_academic_debts():
            self.debt_tree.insert(
                "",
                "end",
                values=(
                    row["full_name"],
                    row["group_name"],
                    row["discipline_name"],
                    row["last_grade"],
                    row["grade_date"]
                )
            )
