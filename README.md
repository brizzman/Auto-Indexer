# Auto Indexer

A system for automatic database index recommendation and creation. The tool
analyzes SQL queries, identifies columns that are frequently used in filtering,
joining, sorting and grouping, and proposes appropriate indexes.

## Features

- SQL query parsing (SELECT / WHERE / JOIN / ORDER BY / GROUP BY)
- Automatic index recommendation based on query workload analysis
- Support for SQLite as a demonstration backend
- Tkinter-based graphical interface
- Command-line interface
- Unit tests covering parser, analyzer and executor

## Requirements

- Python 3.9 or newer
- Dependencies listed in `requirements.txt`

## Installation

```bash
python -m venv .venv
source .venv/bin/activate      # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Usage
GUI:

```bash
python -m auto_indexer.gui
```

CLI:

```bash
python -m auto_indexer.cli --db sample.db --queries examples/sample_queries.sql
python -m auto_indexer.cli --db sample.db --query "SELECT * FROM users WHERE email = 'a@b.c'"
```

## Testing

```bash
pytest -v
```

## Project structure

- auto_indexer/parser.py - extracts tables, filtered columns, join keys,
- order/group columns from SQL queries.
- auto_indexer/analyzer.py - aggregates query statistics and produces index
recommendations.
- auto_indexer/executor.py - applies recommended indexes to a SQLite database.
- auto_indexer/storage.py - persistence layer for recommendations.
- auto_indexer/gui.py - Tkinter interface.
-- auto_indexer/cli.py - command-line interface.

## License

This project is licensed under the MIT License.