import csv
import os
import glob


class RecRecord:
    """A record parsed from a GNU recutils .rec file."""

    def __init__(self, data=None, source_file=None):
        self.data = data or {}
        self.source_file = source_file

    @classmethod
    def load_file(cls, path):
        """Load all records from a .rec file."""
        records = []
        current = {}
        with open(path, 'r') as f:
            for line in f:
                line = line.rstrip('\n')
                if line == '':
                    if current:
                        records.append(cls(data=current, source_file=path))
                        current = {}
                elif line.startswith('#') or line.startswith('%'):
                    continue
                elif ':' in line:
                    key, _, value = line.partition(':')
                    value = value.strip()
                    if key in current:
                        existing = current[key]
                        if isinstance(existing, list):
                            existing.append(value)
                        else:
                            current[key] = [existing, value]
                    else:
                        current[key] = value
                elif line.startswith('+'):
                    # Continuation line
                    if current:
                        last_key = list(current.keys())[-1]
                        current[last_key] += '\n' + line[2:]
        if current:
            records.append(cls(data=current, source_file=path))
        return records

    @classmethod
    def find(cls, directory, pattern='**/*.rec'):
        """Recursively find and load all .rec files under a directory."""
        records = []
        for path in glob.glob(os.path.join(directory, pattern), recursive=True):
            records.extend(cls.load_file(path))
        return records

    def save(self, path=None):
        """Save this record back to its source file (appends)."""
        path = path or self.source_file
        if not path:
            raise ValueError("No target path specified")
        with open(path, 'a') as f:
            for key, value in self.data.items():
                if isinstance(value, list):
                    for v in value:
                        f.write(f'{key}: {v}\n')
                else:
                    f.write(f'{key}: {value}\n')
            f.write('\n')

    def __repr__(self):
        return f'RecRecord({self.data}, source={self.source_file})'

    def __getitem__(self, key):
        return self.data[key]

    def __setitem__(self, key, value):
        self.data[key] = value


class CsvRecord:
    """A record parsed from a CSV file."""

    def __init__(self, data=None, source_file=None):
        self.data = data or {}
        self.source_file = source_file

    @classmethod
    def load_file(cls, path):
        """Load all records from a CSV file."""
        records = []
        with open(path, 'r', newline='') as f:
            reader = csv.DictReader(f, skipinitialspace=True)
            for row in reader:
                data = {k.strip(): (v.strip() if v else '') for k, v in row.items()}
                records.append(cls(data=data, source_file=path))
        return records

    @classmethod
    def find(cls, directory, pattern='**/*.csv'):
        """Recursively find and load all .csv files under a directory."""
        records = []
        for path in glob.glob(os.path.join(directory, pattern), recursive=True):
            records.extend(cls.load_file(path))
        return records

    def save(self, path=None):
        """Save this record back to its source file (appends row)."""
        path = path or self.source_file
        if not path:
            raise ValueError("No target path specified")
        write_header = not os.path.exists(path) or os.path.getsize(path) == 0
        fieldnames = list(self.data.keys())
        with open(path, 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if write_header:
                writer.writeheader()
            writer.writerow(self.data)

    def __repr__(self):
        return f'CsvRecord({self.data}, source={self.source_file})'

    def __getitem__(self, key):
        return self.data[key]

    def __setitem__(self, key, value):
        self.data[key] = value
