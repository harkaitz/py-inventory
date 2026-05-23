"""
Usage: inventory OPS...

Command line tool for managing your inventory in ".csv" files.

Save your CSV files in ~/Documents/Catalog or set the $CATALOG_DIR
environment variable, the CSVs should have "Location", "Code", "Quantity",
"Available" (yes/no) and "Description".

  -l          : List the inventory.
  -L          : List available inventory.
  -c          : List inventory codes missing in catalog.
  -B FILE     : Print elements to buy from BOM (need - have).
  -D FILE     : Remove BOM quantities from inventory.
  -A          : Show all columns (link).
  -C          : Output as CSV (implies -A).
  -a          : Interactively add an element.

Copyright (c) 2026 Harkaitz Agirre Ezama, all rights reserved.
"""
import os
import sys
import csv
import math
import getopt
from tabulate import tabulate
from iterfzf import iterfzf
from inventory.record import RecRecord, CsvRecord

CATALOG_DIR = os.getenv('CATALOG_DIR', 'catalog')
INVENTORY_DIR = os.getenv('INVENTORY_DIR', 'inventory')


def _load_catalog_map(catalog_dir):
    """Load catalog and return a dict mapping every code alias to its record."""
    catalog_map = {}
    for r in RecRecord.find(catalog_dir):
        codes = r.data.get('Code', '')
        if isinstance(codes, list):
            for c in codes:
                catalog_map[c] = r
        else:
            catalog_map[codes] = r
    return catalog_map


def _available_totals(inventory_dir):
    """Return {code: total_qty} for available inventory."""
    have = {}
    for r in CsvRecord.find(inventory_dir):
        if r.data.get('Available', '').lower() != 'yes':
            continue
        code = r.data.get('Code', '')
        qty = int(r.data.get('Quantity', '0') or '0')
        have[code] = have.get(code, 0) + qty
    return have


def _catalog_available(cat, have):
    """Sum available qty across all aliases of a catalog record."""
    if not cat:
        return 0
    codes = cat.data.get('Code', '')
    if isinstance(codes, list):
        return sum(have.get(c, 0) for c in codes)
    return have.get(codes, 0)


def _catalog_first_code(cat):
    """Return the first code of a catalog record."""
    codes = cat.data.get('Code', '')
    return codes[0] if isinstance(codes, list) else codes


def inventory_exec(args):
    opts, args = getopt.getopt(args, "hlLcB:D:aAC")
    opt_dir = INVENTORY_DIR
    opt_list = False
    opt_list_available = False
    opt_check = False
    opt_bom = None
    opt_deplete = None
    opt_add = False
    opt_all = False
    opt_csv = False

    for optopt, optarg in opts:
        if optopt == "-h":
            sys.stdout.write(__doc__[1:])
            sys.exit(0)
        elif optopt == "-l":
            opt_list = True
        elif optopt == "-L":
            opt_list_available = True
        elif optopt == "-c":
            opt_check = True
        elif optopt == "-B":
            opt_bom = optarg
        elif optopt == "-D":
            opt_deplete = optarg
        elif optopt == "-a":
            opt_add = True
        elif optopt == "-A":
            opt_all = True
        elif optopt == "-C":
            opt_csv = True
            opt_all = True

    if opt_list:
        records = CsvRecord.find(opt_dir)
        table = [[
            r.data.get('Code', ''),
            r.data.get('Quantity', ''),
            r.data.get('Location', ''),
            r.data.get('Available', ''),
            r.data.get('Description', ''),
            r.source_file,
        ] for r in records]
        print(tabulate(table, headers=['Code', 'Qty', 'Location', 'Available', 'Description', 'File'], tablefmt='simple'))

    elif opt_list_available:
        have = _available_totals(opt_dir)
        table = [[code, qty] for code, qty in sorted(have.items())]
        print(tabulate(table, headers=['Code', 'Qty'], tablefmt='simple'))

    elif opt_check:
        catalog_map = _load_catalog_map(CATALOG_DIR)
        inv_records = CsvRecord.find(opt_dir)
        missing = sorted(set(
            r.data.get('Code', '') for r in inv_records
            if r.data.get('Code', '') and r.data.get('Code', '') not in catalog_map
        ))
        if missing:
            print(tabulate([[c] for c in missing], headers=['Code'], tablefmt='simple'))
        else:
            print("All inventory codes found in catalog.")

    elif opt_bom:
        catalog_map = _load_catalog_map(CATALOG_DIR)
        have = _available_totals(opt_dir)
        bom_records = CsvRecord.load_file(opt_bom)
        table = []
        for r in bom_records:
            code = r.data.get('Code', '')
            needed = int(r.data.get('Quantity', '0') or '0')
            cat = catalog_map.get(code)
            available = _catalog_available(cat, have)
            to_buy = needed - available
            if to_buy <= 0:
                continue
            desc = cat.data.get('Description', '') if cat else ''
            link = cat.data.get('Link', '') if cat else ''
            if isinstance(link, list):
                link = link[0]
            display_code = _catalog_first_code(cat) if cat else code
            units = float(cat.data.get('Units', '') or '1') if cat else 1
            price = float(cat.data.get('Price', '') or '0') if cat else 0
            if units > 0:
                real_price = (to_buy / units) * price
                packs = math.ceil(to_buy / units)
                pay_price = packs * price
            else:
                real_price = 0
                pay_price = 0
            table.append([display_code, to_buy, f"{real_price:.2f}", f"{pay_price:.2f}", desc] + ([link] if opt_all else []))
        if table:
            total_real = sum(float(row[2]) for row in table)
            total_pay = sum(float(row[3]) for row in table)
            headers = ['Code', 'Buy', 'Price', 'Pay', 'Description'] + (['Link'] if opt_all else [])
            if opt_csv:
                w = csv.writer(sys.stdout)
                w.writerow(headers)
                w.writerows(table)
            else:
                print(tabulate(table, headers=headers, tablefmt='simple'))
                print(f"\nTotal: {total_real:.2f} € (real) / {total_pay:.2f} € (pay)")
        else:
            print("Nothing to buy.")

    elif opt_deplete:
        catalog_map = _load_catalog_map(CATALOG_DIR)
        bom_records = CsvRecord.load_file(opt_deplete)
        # Build depletion map using all aliases
        to_remove = {}
        for r in bom_records:
            code = r.data.get('Code', '')
            qty = int(r.data.get('Quantity', '0') or '0')
            cat = catalog_map.get(code)
            if cat:
                codes = cat.data.get('Code', '')
                if isinstance(codes, list):
                    for c in codes:
                        to_remove[c] = to_remove.get(c, 0) + qty
                else:
                    to_remove[codes] = to_remove.get(codes, 0) + qty
            else:
                to_remove[code] = to_remove.get(code, 0) + qty
        # Process and rewrite inventory files
        by_file = {}
        for r in CsvRecord.find(opt_dir):
            by_file.setdefault(r.source_file, []).append(r)
        for filepath, records in by_file.items():
            modified = False
            new_records = []
            for r in records:
                code = r.data.get('Code', '')
                if code in to_remove and to_remove[code] > 0:
                    current_qty = int(r.data.get('Quantity', '0') or '0')
                    subtract = min(current_qty, to_remove[code])
                    to_remove[code] -= subtract
                    remaining = current_qty - subtract
                    if remaining > 0:
                        r.data['Quantity'] = str(remaining)
                        new_records.append(r)
                    modified = True
                else:
                    new_records.append(r)
            if modified:
                if new_records:
                    fieldnames = list(new_records[0].data.keys())
                    with open(filepath, 'w', newline='') as f:
                        writer = csv.DictWriter(f, fieldnames=fieldnames)
                        writer.writeheader()
                        for rec in new_records:
                            writer.writerow(rec.data)
                else:
                    open(filepath, 'w').close()
                print(f"Updated {filepath}")

    elif opt_add:
        catalog_map = _load_catalog_map(CATALOG_DIR)
        choices = []
        seen = set()
        for r in RecRecord.find(CATALOG_DIR):
            codes = r.data.get('Code', '')
            if isinstance(codes, list):
                label = ', '.join(codes)
            else:
                label = codes
            if label in seen:
                continue
            seen.add(label)
            desc = r.data.get('Description', '')
            choices.append(f'{label} -- {desc}')
        selected = iterfzf(choices, prompt='Select code: ')
        if not selected:
            raise Exception("no code selected")
        code = selected.split(' -- ')[0].split(', ')[0]
        desc = selected.split(' -- ')[1] if ' -- ' in selected else ''
        qty = iterfzf(['1', '2', '3', '5', '10'], prompt='Quantity: ', print_query=True)
        if not qty:
            raise Exception("no quantity selected")
        inv_records = CsvRecord.find(opt_dir)
        locations = sorted(set(r.data.get('Location', '') for r in inv_records if r.data.get('Location', '')))
        loc = iterfzf(locations, prompt='Location: ', print_query=True)
        if not loc:
            raise Exception("no location selected")
        avl = input("Available (yes/no): ")
        path = os.path.join(opt_dir, 'inventory.csv')
        record = CsvRecord(
            data={'Location': loc, 'Code': code, 'Quantity': qty, 'Available': avl, 'Description': desc},
            source_file=path
        )
        record.save()
        print(f"Added {code} to {path}")


def inventory_main():
    if len(sys.argv) <= 1:
        inventory_exec(["-h"])
    elif os.getenv("DEBUG") is None:
        try:
            inventory_exec(sys.argv[1:])
        except Exception as err:
            sys.stderr.write("inventory: error: " + str(err) + ".\n")
            sys.exit(2)
    else:
        inventory_exec(sys.argv[1:])
