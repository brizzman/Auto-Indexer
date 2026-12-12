"""Tkinter-based graphical interface for Auto Indexer."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from pathlib import Path

from .analyzer import IndexAnalyzer
from .executor import ExecutorError, SQLiteExecutor
from .parser import SQLParseError, parse_queries


class Application(tk.Tk):
    """Main application window."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Auto Indexer")
        self.geometry("900x640")
        self._executor: SQLiteExecutor | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        top = tk.Frame(self)
        top.pack(fill=tk.X, padx=8, pady=8)

        tk.Label(top, text="Database:").pack(side=tk.LEFT)
        self._db_var = tk.StringVar()
        tk.Entry(top, textvariable=self._db_var, width=60).pack(
            side=tk.LEFT, padx=4
        )
        tk.Button(top, text="Browse…", command=self._browse_db).pack(side=tk.LEFT)
        tk.Button(top, text="Init sample", command=self._init_sample).pack(
            side=tk.LEFT, padx=4
        )

        middle = tk.PanedWindow(self, orient=tk.HORIZONTAL)
        middle.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)

        left = tk.Frame(middle)
        tk.Label(left, text="SQL workload (one query per statement):").pack(
            anchor=tk.W
        )
        self._sql_box = scrolledtext.ScrolledText(left, width=50, height=20)
        self._sql_box.pack(fill=tk.BOTH, expand=True, pady=4)
        tk.Button(left, text="Load from file…", command=self._load_queries).pack(
            anchor=tk.W
        )

        right = tk.Frame(middle)
        tk.Label(right, text="Recommendations:").pack(anchor=tk.W)
        self._result_box = scrolledtext.ScrolledText(right, width=50, height=20)
        self._result_box.pack(fill=tk.BOTH, expand=True, pady=4)

        middle.add(left)
        middle.add(right)

        bottom = tk.Frame(self)
        bottom.pack(fill=tk.X, padx=8, pady=8)
        tk.Button(bottom, text="Analyze", command=self._analyze).pack(
            side=tk.LEFT, padx=4
        )
        tk.Button(bottom, text="Apply indexes", command=self._apply).pack(
            side=tk.LEFT, padx=4
        )
        tk.Button(bottom, text="Refresh existing", command=self._refresh).pack(
            side=tk.LEFT, padx=4
        )

    def _browse_db(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension=".db",
            filetypes=[("SQLite database", "*.db"), ("All files", "*.*")],
        )
        if path:
            self._db_var.set(path)

    def _load_queries(self) -> None:
        path = filedialog.askopenfilename(
            filetypes=[("SQL files", "*.sql"), ("Text files", "*.txt"), ("All", "*.*")]
        )
        if not path:
            return
        text = Path(path).read_text(encoding="utf-8")
        self._sql_box.delete("1.0", tk.END)
        self._sql_box.insert(tk.END, text)

    def _get_executor(self) -> SQLiteExecutor | None:
        if not self._db_var.get():
            messagebox.showwarning("Warning", "Select a database first.")
            return None
        if self._executor is None or str(self._executor.db_path) != self._db_var.get():
            self._executor = SQLiteExecutor(self._db_var.get())
        return self._executor

    def _init_sample(self) -> None:
        executor = self._get_executor()
        if executor is None:
            return
        try:
            executor.initialize_sample()
            messagebox.showinfo("Info", "Sample schema created.")
        except ExecutorError as exc:
            messagebox.showerror("Error", str(exc))

    def _analyze(self) -> None:
        executor = self._get_executor()
        if executor is None:
            return
        sql_text = self._sql_box.get("1.0", tk.END)
        try:
            parsed = parse_queries(sql_text)
        except SQLParseError as exc:
            messagebox.showerror("Parse error", str(exc))
            return

        analyzer = IndexAnalyzer()
        analyzer.feed_many(parsed)
        recommendations = analyzer.recommendations()

        self._result_box.delete("1.0", tk.END)
        if not recommendations:
            self._result_box.insert(tk.END, "No recommendations.\n")
            return
        for rec in recommendations:
            reasons = ", ".join(rec.reasons)
            self._result_box.insert(
                tk.END, f"[score={rec.score}] {rec.ddl}  # {reasons}\n"
            )
        self._last_recommendations = recommendations

    def _apply(self) -> None:
        executor = self._get_executor()
        if executor is None:
            return
        if not getattr(self, "_last_recommendations", None):
            messagebox.showinfo("Info", "Run analysis first.")
            return
        try:
            executed = executor.apply(self._last_recommendations)
            messagebox.showinfo("Info", f"Applied {len(executed)} index(es).")
        except ExecutorError as exc:
            messagebox.showerror("Error", str(exc))

    def _refresh(self) -> None:
        executor = self._get_executor()
        if executor is None:
            return
        try:
            indexes = executor.existing_indexes()
        except ExecutorError as exc:
            messagebox.showerror("Error", str(exc))
            return
        self._result_box.delete("1.0", tk.END)
        if not indexes:
            self._result_box.insert(tk.END, "No indexes defined.\n")
            return
        for idx in indexes:
            self._result_box.insert(
                tk.END, f"{idx['name']} on {idx['table']}: {idx['sql']}\n"
            )


def main() -> None:
    Application().mainloop()


if __name__ == "__main__":
    main()
