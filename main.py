import tkinter as tk
from tkinter import ttk, messagebox

from database import initialize_database
from modules.directories import DirectoriesFrame
from modules.gradebook import GradebookFrame
from modules.rating import RatingFrame
from modules.reports import ReportsFrame


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ИС учёта успеваемости студентов")
        self.geometry("1000x650")
        self.minsize(820, 540)

        try:
            initialize_database()
        except Exception as error:
            messagebox.showerror("Ошибка базы данных", str(error))
            self.destroy()
            return

        ttk.Label(
            self,
            text="Информационная система учёта успеваемости студентов",
            font=("Arial", 16, "bold"),
        ).pack(pady=(18, 8))
        
        tabs = ttk.Notebook(self)
        tabs.pack(fill="both", expand=True, padx=16, pady=12)

        directories = DirectoriesFrame(tabs)
        tabs.add(directories, text="Справочники")

        gradebook = GradebookFrame(tabs)
        tabs.add(gradebook, text="Ведомости")

        rating = RatingFrame(tabs)
        tabs.add(rating, text="Рейтинг")

        reports_page = ReportsFrame(tabs)
        tabs.add(reports_page, text="Отчётность")

        # Обновляем данные при переходе на соответствующую вкладку.
        # Так новые оценки и записи справочников сразу попадают в отчёты.
        def refresh_tabs(event=None):
            selected_tab = tabs.select()

            if selected_tab == str(gradebook):
                gradebook.refresh_all()
            elif selected_tab == str(rating):
                rating.refresh_all()
            elif selected_tab == str(reports_page):
                reports_page.refresh_all()

        tabs.bind("<<NotebookTabChanged>>", refresh_tabs)

        ttk.Label(
            self,
            text="Модуль справочников доступен. Шкала оценок: 2–5.",
            anchor="w",
        ).pack(fill="x", padx=16, pady=(0, 10))


if __name__ == "__main__":
    App().mainloop()
