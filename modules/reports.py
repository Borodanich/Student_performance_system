"""Модуль 4: формирование и экспорт отчётов."""
import csv
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from database import get_connection
from modules.directories import list_disciplines
from modules.rating import list_student_ratings


def list_discipline_gradebook(discipline_id):
    """Возвращает ведомость выбранной дисциплины по всем студентам."""
    if not discipline_id:
        raise ValueError("Выберите дисциплину.")

    with get_connection() as connection:
        return connection.execute("""
            SELECT students.full_name,
                   groups.name AS group_name,
                   grades.grade,
                   grades.grade_date
            FROM students
            JOIN groups ON groups.id = students.group_id
            LEFT JOIN grades
                ON grades.student_id = students.id
               AND grades.discipline_id = ?
            ORDER BY groups.name, students.full_name,
                     grades.grade_date, grades.id
        """, (int(discipline_id),)).fetchall()


def list_group_statistics():
    """Возвращает сводную статистику успеваемости по каждой группе."""
    with get_connection() as connection:
        return connection.execute("""
            SELECT groups.name AS group_name,
                   COUNT(DISTINCT students.id) AS students_count,
                   COUNT(grades.id) AS grades_count,
                   ROUND(AVG(grades.grade), 2) AS average_grade,
                   CASE
                       WHEN COUNT(grades.id) = 0 THEN NULL
                       ELSE ROUND(
                           100.0 * SUM(
                               CASE WHEN grades.grade >= 3 THEN 1 ELSE 0 END
                           ) / COUNT(grades.id), 1
                       )
                   END AS satisfactory_percent
            FROM groups
            LEFT JOIN students ON students.group_id = groups.id
            LEFT JOIN grades ON grades.student_id = students.id
            GROUP BY groups.id, groups.name
            ORDER BY groups.name
        """).fetchall()


def export_to_csv(file_path, headers, rows):
    """Сохраняет строки отчёта в CSV, совместимый с Excel."""
    if not file_path:
        raise ValueError("Не указан путь для сохранения отчёта.")

    with open(file_path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file, delimiter=";")
        writer.writerow(headers)
        writer.writerows(rows)


class ReportsFrame(ttk.Frame):
    """Интерфейс трёх отчётов: ведомость, рейтинг и статистика групп."""

    def __init__(self, parent):
        super().__init__(parent, padding=12)
        self.discipline_map = {}
        self._build_interface()
        self.refresh_all()

    def _build_interface(self):
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)

        self.gradebook_tab = ttk.Frame(notebook, padding=10)
        self.rating_tab = ttk.Frame(notebook, padding=10)
        self.groups_tab = ttk.Frame(notebook, padding=10)

        notebook.add(self.gradebook_tab, text="Ведомости по дисциплинам")
        notebook.add(self.rating_tab, text="Рейтинг студентов")
        notebook.add(self.groups_tab, text="Статистика по группам")

        self._build_gradebook_report()
        self._build_rating_report()
        self._build_group_report()

    def _make_tree(self, parent, columns, headings, widths):
        tree = ttk.Treeview(parent, columns=columns, show="headings", height=16)
        for column, heading, width in zip(columns, headings, widths):
            tree.heading(column, text=heading)
            tree.column(column, width=width, anchor="center" if width < 150 else "w")
        tree.pack(fill="both", expand=True, pady=(8, 0))
        return tree

    def _build_gradebook_report(self):
        controls = ttk.Frame(self.gradebook_tab)
        controls.pack(fill="x")

        ttk.Label(controls, text="Дисциплина:").pack(side="left")
        self.discipline_combo = ttk.Combobox(
            controls, state="readonly", width=30
        )
        self.discipline_combo.pack(side="left", padx=6)
        ttk.Button(
            controls, text="Сформировать", command=self._show_discipline_report
        ).pack(side="left", padx=4)
        ttk.Button(
            controls, text="Экспорт CSV",
            command=lambda: self._export_tree(
                self.gradebook_tree, "vedomost.csv"
            )
        ).pack(side="left", padx=4)

        self.gradebook_tree = self._make_tree(
            self.gradebook_tab,
            ("full_name", "group_name", "grade", "grade_date"),
            ("Студент", "Группа", "Оценка", "Дата"),
            (280, 130, 100, 140),
        )

    def _build_rating_report(self):
        controls = ttk.Frame(self.rating_tab)
        controls.pack(fill="x")
        ttk.Button(
            controls, text="Обновить рейтинг", command=self._show_rating_report
        ).pack(side="left")
        ttk.Button(
            controls, text="Экспорт CSV",
            command=lambda: self._export_tree(
                self.rating_tree, "rating.csv"
            )
        ).pack(side="left", padx=8)

        self.rating_tree = self._make_tree(
            self.rating_tab,
            ("position", "full_name", "group_name", "average_grade", "grades_count"),
            ("Место", "Студент", "Группа", "Средний балл", "Количество оценок"),
            (70, 280, 130, 130, 160),
        )
    def _build_group_report(self):
        controls = ttk.Frame(self.groups_tab)
        controls.pack(fill="x")

        ttk.Button(
            controls, text="Сформировать статистику",
            command=self._show_group_report
        ).pack(side="left")

        ttk.Button(
            controls, text="Экспорт CSV",
            command=lambda: self._export_tree(
                self.group_tree, "group_statistics.csv"
            )
        ).pack(side="left", padx=8)

        ttk.Label(
            self.groups_tab,
            text="Средний балл и доля оценок 3–5 рассчитываются по всем оценкам группы.",
        ).pack(anchor="w", pady=(8, 0))

        self.group_tree = self._make_tree(
            self.groups_tab,
            ("group_name", "students_count", "grades_count", "average_grade", "satisfactory_percent"),
            ("Группа", "Студентов", "Оценок", "Средний балл", "Оценки 3–5, %"),
            (180, 110, 100, 130, 150),
        )

    def refresh_all(self):
        disciplines = list_disciplines()
        self.discipline_map = {
            row["name"]: row["id"] for row in disciplines
        }
        self.discipline_combo["values"] = list(self.discipline_map)
        if self.discipline_map and self.discipline_combo.current() < 0:
            self.discipline_combo.current(0)

        self._show_rating_report()
        self._show_group_report()
        if self.discipline_map:
            self._show_discipline_report()
        else:
            self.gradebook_tree.delete(*self.gradebook_tree.get_children())
    def _show_discipline_report(self):
        discipline_name = self.discipline_combo.get()
        if discipline_name not in self.discipline_map:
            messagebox.showwarning("Нет дисциплины", "Сначала добавьте дисциплину в справочник.")
            return

        rows = list_discipline_gradebook(self.discipline_map[discipline_name])
        self.gradebook_tree.delete(*self.gradebook_tree.get_children())
        for row in rows:
            self.gradebook_tree.insert("", "end", values=(
                row["full_name"], row["group_name"],
                row["grade"] if row["grade"] is not None else "Нет оценки",
                row["grade_date"] or "—",
            ))

    def _show_rating_report(self):
        self.rating_tree.delete(*self.rating_tree.get_children())
        for position, row in enumerate(list_student_ratings(), start=1):
            self.rating_tree.insert("", "end", values=(
                position, row["full_name"], row["group_name"],
                f'{row["average_grade"]:.2f}', row["grades_count"],
            ))

    def _show_group_report(self):
        self.group_tree.delete(*self.group_tree.get_children())
        for row in list_group_statistics():
            self.group_tree.insert("", "end", values=(
                row["group_name"], row["students_count"], row["grades_count"],
                f'{row["average_grade"]:.2f}' if row["average_grade"] is not None else "Нет оценок",
                f'{row["satisfactory_percent"]:.1f}' if row["satisfactory_percent"] is not None else "—",
            ))
    def _export_tree(self, tree, default_name):
        items = tree.get_children()
        if not items:
            messagebox.showwarning("Нет данных", "Сначала сформируйте отчёт.")
            return

        file_path = filedialog.asksaveasfilename(
            title="Сохранить отчёт",
            defaultextension=".csv",
            initialfile=default_name,
            filetypes=(("CSV-файл", "*.csv"), ("Все файлы", "*.*")),
        )
        if not file_path:
            return

        headers = [tree.heading(column, "text") for column in tree["columns"]]
        rows = [tree.item(item, "values") for item in items]
        try:
            export_to_csv(file_path, headers, rows)
            messagebox.showinfo("Экспорт завершён", f"Отчёт сохранён:\n{file_path}")
        except OSError as error:
            messagebox.showerror("Ошибка сохранения", str(error))
