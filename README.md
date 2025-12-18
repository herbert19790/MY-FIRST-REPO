# Personal Consumption Records Tool

A command-line utility for storing, filtering, and reporting on personal consumption records.

## Features
- Store a large number of purchase records in a JSON file.
- Add records with item name, category, amount, date, payment method, and optional notes.
- Filter by category, item, payment method, date range, or amount range.
- Generate analysis reports summarizing spending by category and month.

## Installation
The tool only depends on the Python standard library. Ensure you have Python 3.9+ installed.

## Usage
```bash
# Add records (data is stored in data/consumption_records.json by default)
python consumption.py add "Coffee" beverages 18.5 --payment-method card --note "Latte with oat milk"
python consumption.py add "Groceries" food 320.75 --date 2024-02-02 --payment-method wallet

# List all records
python consumption.py list

# Filter by category and date range
python consumption.py filter --category food --start 2024-01-01 --end 2024-12-31

# Generate an analysis report (supports the same filters as `filter`)
python consumption.py report --category food

# Use a custom data path (e.g., to separate work/personal datasets)
python consumption.py --path /tmp/other_records.json list
```

The `report` command summarizes total spend, spending by category, spending by month, and highlights the largest purchase in the filtered dataset.
