import csv
from pathlib import Path


class CsvHandler:
    """Utility class for reading and writing tabular records to .csv files."""

    def __init__(self, file_path, headers):
        """Initialize handler with target CSV path and ordered column headers."""
        self.file_path = Path(file_path)
        self.headers = list(headers)
        self.ensure_file_exists()

    def ensure_file_exists(self):
        """Create the CSV file with headers if it does not already exist."""
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.file_path.exists():
            self.write_rows([])

    def read_rows(self):
        """Read all data rows from the CSV file as a list of dictionaries."""
        self.ensure_file_exists()
        with self.file_path.open("r", newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames:
                return []
            records = []
            for row in reader:
                if not row or all(
                    val is None or str(val).strip() == "" for val in row.values()
                ):
                    continue
                records.append({k.strip(): v for k, v in row.items() if k})
            return records

    def write_rows(self, records):
        """Overwrite the CSV file with headers followed by all given dictionary records."""
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        with self.file_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self.headers)
            writer.writeheader()
            for record in records:
                writer.writerow(
                    {
                        header: ("" if record.get(header) is None else record.get(header))
                        for header in self.headers
                    }
                )
