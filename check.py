"""Reconcile the embedded Power Query snapshot and the expected DAX totals in SQLite."""
from pathlib import Path
import json, csv, sqlite3, base64, zlib
root=Path(__file__).resolve().parent
model=json.loads((root/'Catalog/Catalog.SemanticModel/model.bim').read_text(encoding='utf8'))
table=model['model']['tables'][0]
source=table['partitions'][0]['source']['expression'][1].split('"')[1]
records=json.loads(zlib.decompress(base64.b64decode(source),-15))
with (root/'review.csv').open(encoding='utf8',newline='') as f:
    header,*data=csv.reader(f)
assert [r['name'] for r in table['columns']]==header+['Priority']
assert data==[[str(v) for v in r[:-1]] for r in records]
with sqlite3.connect(':memory:') as db:
    db.execute('CREATE TABLE audit(code TEXT PRIMARY KEY, name TEXT, labels INTEGER, lines INTEGER, variants INTEGER, status TEXT, alt TEXT, priority INTEGER UNIQUE)')
    db.executemany('INSERT INTO audit VALUES (?,?,?,?,?,?,?,?)',records)
    check=db.execute('''SELECT COUNT(*),SUM(labels>1),SUM(lines),SUM(variants),
                 SUM(CASE WHEN priority<=10 THEN variants ELSE 0 END) FROM audit''').fetchone()
    assert check==(3922,212,530104,6604,2845), check
    assert db.execute('SELECT SUM(variants) FROM (SELECT variants FROM audit ORDER BY variants DESC LIMIT 10)').fetchone()[0]==check[4]
    assert not db.execute("SELECT * FROM audit WHERE (labels>1)<>(status='Review') OR (labels=1 AND variants>0)").fetchall()
known={c['name'] for c in table['columns']+table['measures']}
files=list((root/'Catalog/Catalog.Report').rglob('visual.json'))
assert len(files)==7
for f in files:
    query=json.loads(f.read_text(encoding='utf8'))['visual']['query']
    for role in query['queryState'].values():
        for ref in role['projections']:
            field=next(iter(ref['field'].values()))
            assert field['Property'] in known
            assert field['Expression']['SourceRef']['Entity']=='Catalog'
print('Verified',check,'Top ten share',f'{check[4]/check[3]:.1%}')
