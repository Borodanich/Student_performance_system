"""Модуль 1: справочник групп, студентов и дисциплин."""
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

from database import get_connection


# Функции работы с данными отделены от интерфейса: их удобно проверять тестами.
def add_group(name):
    name = name.strip()
    if not name:
        raise ValueError("Введите название группы.")
    with get_connection() as connection:
        connection.execute("INSERT INTO groups (name) VALUES (?)", (name,))


def add_student(full_name, group_id):
    full_name = full_name.strip()
    if not full_name:
        raise ValueError("Введите ФИО студента.")
    if not group_id:
        raise ValueError("Выберите группу.")
    with get_connection() as connection:
        connection.execute(
            "INSERT INTO students (full_name, group_id) VALUES (?, ?)",
            (full_name, int(group_id)),
        )


def add_discipline(name):
    name = name.strip()
    if not name:
        raise ValueError("Введите название дисциплины.")
    with get_connection() as connection:
        connection.execute("INSERT INTO disciplines (name) VALUES (?)", (name,))


def list_groups():
    with get_connection() as connection:
        return connection.execute("SELECT id, name FROM groups ORDER BY name").fetchall()


def list_students():
    with get_connection() as connection:
        return connection.execute("""
            SELECT students.id, students.full_name, groups.name AS group_name
            FROM students JOIN groups ON groups.id = students.group_id
            ORDER BY groups.name, students.full_name
        """).fetchall()


def list_disciplines():
    with get_connection() as connection:
        return connection.execute("SELECT id, name FROM disciplines ORDER BY name").fetchall()


def delete_record(table, record_id):
    # Имя таблицы выбирается только из белого списка, а не из пользовательского ввода.
    allowed = {"groups", "students", "disciplines"}
    if table not in allowed:
        raise ValueError("Недопустимый тип записи.")
    with get_connection() as connection:
        cursor = connection.execute(f"DELETE FROM {table} WHERE id = ?", (int(record_id),))
        if cursor.rowcount == 0:
            raise ValueError("Запись уже отсутствует.")


class DirectoriesFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=12)
        self._build_interface()
        self.refresh_all()

    def _build_interface(self):
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)
        self.groups_tab = ttk.Frame(notebook, padding=10)
        self.students_tab = ttk.Frame(notebook, padding=10)
        self.disciplines_tab = ttk.Frame(notebook, padding=10)
        notebook.add(self.groups_tab, text="Группы")
        notebook.add(self.students_tab, text="Студенты")
        notebook.add(self.disciplines_tab, text="Дисциплины")

        self.group_tree = self._make_table(self.groups_tab, ("id", "name"), ("ID", "Название группы"))
        self.student_tree = self._make_table(self.students_tab, ("id", "full_name", "group_name"), ("ID", "ФИО студента", "Группа"))
        self.discipline_tree = self._make_table(self.disciplines_tab, ("id", "name"), ("ID", "Название дисциплины"))

        self._make_add_row(self.groups_tab, "Название группы", self._add_group)
        self._make_add_row(self.disciplines_tab, "Название дисциплины", self._add_discipline)

        form = ttk.Frame(self.students_tab)
        form.pack(fill="x", pady=(10, 0))
        ttk.Label(form, text="ФИО студента:").pack(side="left")
        self.student_name = ttk.Entry(form, width=32)
        self.student_name.pack(side="left", padx=6)
        ttk.Label(form, text="Группа:").pack(side="left", padx=(8, 0))
        self.student_group = ttk.Combobox(form, state="readonly", width=18)
        self.student_group.pack(side="left", padx=6)
        ttk.Button(form, text="Добавить", command=self._add_student).pack(side="left")

        ttk.Label(self, text="Для удаления выделите запись в таблице и нажмите «Удалить». ").pack(anchor="w", pady=(10, 2))
        buttons = ttk.Frame(self)
        buttons.pack(anchor="w")
        ttk.Button(buttons, text="Удалить выбранную группу", command=lambda: self._delete(self.group_tree, "groups")).pack(side="left", padx=(0, 6))
        ttk.Button(buttons, text="Удалить выбранного студента", command=lambda: self._delete(self.student_tree, "students")).pack(side="left", padx=6)
        ttk.Button(buttons, text="Удалить выбранную дисциплину", command=lambda: self._delete(self.discipline_tree, "disciplines")).pack(side="left", padx=6)

    def _make_table(self, parent, columns, headings):
        tree = ttk.Treeview(parent, columns=columns, show="headings", height=10)
        for column, heading in zip(columns, headings):
            tree.heading(column, text=heading)
            tree.column(column, width=100 if column == "id" else 260, anchor="w")
        tree.pack(fill="both", expand=True)
        return tree

    def _make_add_row(self, parent, label, callback):
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=(10, 0))
        ttk.Label(row, text=label + ":").pack(side="left")
        entry = ttk.Entry(row, width=35)
        entry.pack(side="left", padx=6)
        ttk.Button(row, text="Добавить", command=lambda: callback(entry)).pack(side="left")
        if "группы" in label.lower():
            self.group_entry = entry
        else:
            self.discipline_entry = entry

    def _show_error(self, error):
        if isinstance(error, sqlite3.IntegrityError):
            messagebox.showerror("Невозможно выполнить операцию", "Такая запись уже существует или используется в других данных.")
        elif isinstance(error, (ValueError, TypeError)):
            messagebox.showwarning("Проверьте данные", str(error))
        else:
            messagebox.showerror("Ошибка", f"Не удалось выполнить операцию: {error}")

    def _add_group(self, entry):
        try:
            add_group(entry.get())
            entry.delete(0, tk.END)
            self.refresh_all()
        except Exception as error:
            self._show_error(error)

    def _add_discipline(self, entry):
        try:
            add_discipline(entry.get())
            entry.delete(0, tk.END)
            self.refresh_all()
        except Exception as error:
            self._show_error(error)

    def _add_student(self):
        try:
            selected = self.student_group.current()
            groups = list_groups()
            if selected < 0 or selected >= len(groups):
                raise ValueError("Сначала выберите группу.")
            add_student(self.student_name.get(), groups[selected]["id"])
            self.student_name.delete(0, tk.END)
            self.refresh_all()
        except Exception as error:
            self._show_error(error)

    def _delete(self, tree, table):
        selection = tree.selection()
        if not selection:
            messagebox.showwarning("Нет выбора", "Сначала выделите запись в таблице.")
            return
        record_id = tree.item(selection[0], "values")[0]
        if not messagebox.askyesno("Подтверждение", "Удалить выбранную запись?"):
            return
        try:
            delete_record(table, record_id)
            self.refresh_all()
        except Exception as error:
            self._show_error(error)

    @staticmethod
    def _fill(tree, rows):
        tree.delete(*tree.get_children())
        for row in rows:
            tree.insert("", "end", values=tuple(row))

    def refresh_all(self):
        groups = list_groups()
        self._fill(self.group_tree, groups)
        self._fill(self.student_tree, list_students())
        self._fill(self.discipline_tree, list_disciplines())
        self.student_group["values"] = [row["name"] for row in groups]
        if groups and self.student_group.current() < 0:
            self.student_group.current(0)
        elif not groups:
            self.student_group.set("")
