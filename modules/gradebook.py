"""Модуль 2: ввод оценок и просмотр ведомости."""
import sqlite3
from datetime import date
import tkinter as tk
from tkinter import ttk, messagebox

from database import get_connection
from modules.directories import list_groups, list_students, list_disciplines


def add_grade(student_id, discipline_id, grade, grade_date=None):
    """Добавляет оценку. Допустимы оценки от 2 до 5 включительно."""
    if not student_id:
        raise ValueError("Выберите студента.")
    if not discipline_id:
        raise ValueError("Выберите дисциплину.")
    try:
        grade = int(grade)
    except (TypeError, ValueError):
        raise ValueError("Оценка должна быть целым числом от 2 до 5.")
    if grade not in (2, 3, 4, 5):
        raise ValueError("Допустимы только оценки от 2 до 5.")

    grade_date = (grade_date or date.today().isoformat()).strip()
    try:
        date.fromisoformat(grade_date)
    except (TypeError, ValueError):
        raise ValueError("Дата должна быть в формате ГГГГ-ММ-ДД.")

    with get_connection() as connection:
        connection.execute(
            """INSERT INTO grades (student_id, discipline_id, grade, grade_date)
               VALUES (?, ?, ?, ?)""",
            (int(student_id), int(discipline_id), grade, grade_date),
        )


def list_grades():
    """Возвращает все оценки с ФИО, группой и названием дисциплины."""
    with get_connection() as connection:
        return connection.execute("""
            SELECT grades.id, students.full_name, groups.name AS group_name,
                   disciplines.name AS discipline_name, grades.grade, grades.grade_date
            FROM grades
            JOIN students ON students.id = grades.student_id
            JOIN groups ON groups.id = students.group_id
            JOIN disciplines ON disciplines.id = grades.discipline_id
            ORDER BY grades.grade_date DESC, groups.name, students.full_name,
                     disciplines.name
        """).fetchall()


def delete_grade(grade_id):
    with get_connection() as connection:
        cursor = connection.execute("DELETE FROM grades WHERE id = ?", (int(grade_id),))
        if cursor.rowcount == 0:
            raise ValueError("Запись об оценке уже отсутствует.")


class GradebookFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=12)
        self.student_map = {}
        self.discipline_map = {}
        self._build_interface()
        self.refresh_all()

    def _build_interface(self):
        form = ttk.LabelFrame(self, text="Ввод новой оценки", padding=10)
        form.pack(fill="x", pady=(0, 12))

        ttk.Label(form, text="Студент:").grid(row=0, column=0, sticky="w", padx=4, pady=4)
        self.student_combo = ttk.Combobox(form, state="readonly", width=35)
        self.student_combo.grid(row=0, column=1, sticky="ew", padx=4, pady=4)

        ttk.Label(form, text="Дисциплина:").grid(row=0, column=2, sticky="w", padx=4, pady=4)
        self.discipline_combo = ttk.Combobox(form, state="readonly", width=25)
        self.discipline_combo.grid(row=0, column=3, sticky="ew", padx=4, pady=4)

        ttk.Label(form, text="Оценка:").grid(row=1, column=0, sticky="w", padx=4, pady=4)
        self.grade_combo = ttk.Combobox(form, state="readonly", values=(2, 3, 4, 5), width=8)
        self.grade_combo.grid(row=1, column=1, sticky="w", padx=4, pady=4)
        self.grade_combo.set("5")

        ttk.Label(form, text="Дата (ГГГГ-ММ-ДД):").grid(row=1, column=2, sticky="w", padx=4, pady=4)
        self.date_entry = ttk.Entry(form, width=15)
        self.date_entry.grid(row=1, column=3, sticky="w", padx=4, pady=4)
        self.date_entry.insert(0, date.today().isoformat())

        ttk.Button(form, text="Добавить оценку", command=self._add_grade).grid(
            row=2, column=0, columnspan=4, sticky="w", padx=4, pady=(8, 2)
        )
        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

        ttk.Label(self, text="Ведомость всех введённых оценок:",
                  font=("Arial", 11, "bold")).pack(anchor="w", pady=(0, 6))
        columns = ("id", "full_name", "group_name", "discipline_name", "grade", "grade_date")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=13)
        headings = {
            "id": "ID", "full_name": "Студент", "group_name": "Группа",
            "discipline_name": "Дисциплина", "grade": "Оценка", "grade_date": "Дата",
        }
        widths = {"id": 45, "full_name": 240, "group_name": 100,
                  "discipline_name": 180, "grade": 65, "grade_date": 110}
        for column in columns:
            self.tree.heading(column, text=headings[column])
            self.tree.column(column, width=widths[column], anchor="center" if column in ("id", "grade", "grade_date") else "w")
        self.tree.pack(fill="both", expand=True)

        actions = ttk.Frame(self)
        actions.pack(fill="x", pady=(8, 0))
        ttk.Button(actions, text="Обновить ведомость", command=self.refresh_all).pack(side="left")
        ttk.Button(actions, text="Удалить выбранную оценку", command=self._delete_selected).pack(side="left", padx=8)

    def refresh_all(self):
        students = list_students()
        disciplines = list_disciplines()
        self.student_map = {
            f"{row['full_name']} — {row['group_name']}": row["id"] for row in students
        }
        self.discipline_map = {row["name"]: row["id"] for row in disciplines}
        self.student_combo["values"] = list(self.student_map)
        self.discipline_combo["values"] = list(self.discipline_map)
        if self.student_map and self.student_combo.current() < 0:
            self.student_combo.current(0)
        if self.discipline_map and self.discipline_combo.current() < 0:
            self.discipline_combo.current(0)

        self.tree.delete(*self.tree.get_children())
        for row in list_grades():
            self.tree.insert("", "end", values=tuple(row))

    def _add_grade(self):
        try:
            student_label = self.student_combo.get()
            discipline_label = self.discipline_combo.get()
            if student_label not in self.student_map:
                raise ValueError("Сначала добавьте студента и выберите его.")
            if discipline_label not in self.discipline_map:
                raise ValueError("Сначала добавьте дисциплину и выберите её.")
            add_grade(
                self.student_map[student_label],
                self.discipline_map[discipline_label],
                self.grade_combo.get(),
                self.date_entry.get(),
            )
            self.refresh_all()
            messagebox.showinfo("Готово", "Оценка добавлена в ведомость.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Ошибка данных", "Не удалось сохранить оценку: проверьте выбранного студента и дисциплину.")
        except (ValueError, TypeError) as error:
            messagebox.showwarning("Проверьте данные", str(error))
        except Exception as error:
            messagebox.showerror("Ошибка", f"Не удалось добавить оценку: {error}")

    def _delete_selected(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Нет выбора", "Выделите оценку, которую нужно удалить.")
            return
        grade_id = self.tree.item(selection[0], "values")[0]
        if not messagebox.askyesno("Подтверждение", "Удалить выбранную оценку?"):
            return
        try:
            delete_grade(grade_id)
            self.refresh_all()
        except Exception as error:
            messagebox.showerror("Ошибка", f"Не удалось удалить оценку: {error}")
