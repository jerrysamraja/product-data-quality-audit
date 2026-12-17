"""Rebuild the UCI product description audit. Python 3.10+, openpyxl 3.1."""
from collections import Counter, defaultdict
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
from urllib.request import urlretrieve
import csv
import json
import openpyxl

root = Path(__file__).resolve().parent
archive = root/'retail.zip'
if not archive.exists():
    urlretrieve('https://archive.ics.uci.edu/static/public/352/online+retail.zip', archive)
with ZipFile(archive) as z:
    book = openpyxl.load_workbook(BytesIO(z.read('Online Retail.xlsx')), read_only=True, data_only=True)
names = defaultdict(Counter)
stats = Counter()
monthly = defaultdict(Counter)
rows = book.active.iter_rows(values_only=True)
assert list(next(rows))[:6] == ['InvoiceNo','StockCode','Description','Quantity','InvoiceDate','UnitPrice']
for invoice, code, label, qty, issued, price, *_ in rows:
    stats['source_rows'] += 1
    month = issued.strftime('%Y-%m')
    monthly[month]['rows'] += 1
    key = str(code).strip()
    text = ' '.join(str(label or '').upper().split())
    if not text:
        stats['blank_labels'] += 1
        monthly[month]['blanks'] += 1
    # Compare labels only on priced sales. Stock adjustments often use notes as descriptions.
    if not text or not code or str(invoice).upper().startswith('C') or qty <= 0 or price <= 0:
        continue
    stats['sale_rows'] += 1
    names[key][text] += 1
book.close()
output = []
for code, counts in names.items():
    ordered = sorted(counts.items(), key=lambda pair: (-pair[1],pair[0]))
    total = sum(counts.values())
    output.append([code, ordered[0][0], len(counts), total, total-ordered[0][1],
                   'Review' if len(counts)>1 else 'Single label', ordered[1][0] if len(counts)>1 else ''])
output.sort(key=lambda x: (-x[4],x[0]))
stats['codes'] = len(output)
stats['flagged_codes'] = sum(x[2]>1 for x in output)
stats['variant_rows'] = sum(x[4] for x in output)
stats['top10_rows'] = sum(x[4] for x in output[:10])
assert stats['source_rows'] == sum(x['rows'] for x in monthly.values()) == 541909
assert stats['blank_labels'] == sum(x['blanks'] for x in monthly.values())
assert stats['sale_rows'] == sum(x[3] for x in output)
assert stats['variant_rows'] == stats['sale_rows'] - sum(max(c.values()) for c in names.values())
assert stats['flagged_codes'] == len([c for c in names.values() if len(c)>1])
assert len(set(x[0] for x in output)) == len(output)
with (root/'review.csv').open('w',encoding='utf8',newline='') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['Stock code','Most common label','Labels','Sales lines','Variant lines','Status','Example alternative'])
    w.writerows(output)
(root/'summary.json').write_text(json.dumps(dict(stats),indent=2)+'\n', encoding='utf8')
print(stats)
for r in output[:10]:
    print(r)
