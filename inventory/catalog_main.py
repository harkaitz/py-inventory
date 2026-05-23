"""
Usage: catalog OPS...

Command line tool for managing your inventory in ".csv" and ".rec" files.

Save the files in ~/Documents/Catalog or set the $INVENTORY_DIR environment
variable. The required fields are "Description" and multiple "Code"s. 

  -l          : List catalog elements.
  -a          : Show all columns (including filename).
  -C          : Output as CSV.
  -B FILE     : Check BOM csv for missing codes in catalog.

Copyright (c) 2026 Harkaitz Agirre Ezama, all rights reserved.
"""
import os
import sys
import csv
import getopt
from tabulate import tabulate
from inventory.record import RecRecord, CsvRecord

CATALOG_DIR = os.getenv('CATALOG_DIR', 'catalog')


def _print_table(table, headers, opt_csv):
    if opt_csv:
        w = csv.writer(sys.stdout)
        w.writerow(headers)
        w.writerows(table)
    else:
        print(tabulate(table, headers=headers, tablefmt='simple'))


def catalog_exec(args):
    opts, args = getopt.getopt(args, "haB:C")
    opt_dir = CATALOG_DIR
    opt_list = False
    opt_all = False
    opt_csv = False
    opt_bom = None

    for optopt, optarg in opts:
        if optopt == "-h":
            sys.stdout.write(__doc__[1:])
            sys.exit(0)
        elif optopt == "-l":
            opt_list = True
        elif optopt == "-a":
            opt_all = True
        elif optopt == "-C":
            opt_csv = True
            opt_all = True
        elif optopt == "-B":
            opt_bom = optarg

    if opt_list:
        records = RecRecord.find(opt_dir)
        table = []
        for r in records:
            codes = r.data.get('Code', '')
            if isinstance(codes, list):
                codes = codes[0]
            link = r.data.get('Link', '')
            if isinstance(link, list):
                link = link[0]
            row = [
                codes,
                r.data.get('Description', ''),
                r.data.get('Units', ''),
                r.data.get('Price', ''),
            ]
            if opt_all:
                row.append(link)
                row.append(r.source_file)
            table.append(row)
        headers = ['Code', 'Description', 'Units', 'Price']
        if opt_all:
            headers += ['Link', 'File']
        _print_table(table, headers, opt_csv)

    elif opt_bom:
        catalog_records = RecRecord.find(opt_dir)
        known_codes = set()
        for r in catalog_records:
            codes = r.data.get('Code', '')
            if isinstance(codes, list):
                for c in codes:
                    known_codes.add(c)
            else:
                known_codes.add(codes)
        bom_records = CsvRecord.load_file(opt_bom)
        missing = []
        for r in bom_records:
            code = r.data.get('Code', '')
            if code and code not in known_codes:
                missing.append([code, r.data.get('Quantity', '')])
        if missing:
            _print_table(missing, ['Code', 'Quantity'], opt_csv)
        else:
            print("All BOM codes found in catalog.")


def catalog_main():
    if len(sys.argv) <= 1:
        catalog_exec(["-h"])
    elif os.getenv("DEBUG") is None:
        try:
            catalog_exec(sys.argv[1:])
        except Exception as err:
            sys.stderr.write("catalog: error: " + str(err) + ".\n")
            sys.exit(2)
    else:
        catalog_exec(sys.argv[1:])
