"""Create a self-contained Power BI Desktop project from the review queue."""
import base64, csv, json, zlib
from pathlib import Path

root=Path(__file__).resolve().parent
target=root/'Catalog'
report=target/'Catalog.Report'
model=target/'Catalog.SemanticModel'
prefix='https://developer.microsoft.com/json-schemas/fabric/'
def save(path, item, schema=None):
    if schema:
        item={'$schema':prefix+schema+'/schema.json', **item}
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(item,indent=2,ensure_ascii=False)+'\n',encoding='utf8')

save(target/'Catalog.pbip',{'version':'1.0','artifacts':[{'report':{'path':report.name}}],
    'settings':{'enableAutoRecovery':True}},'pbip/pbipProperties/1.0.0')
save(report/'definition.pbir',{'version':'4.0','datasetReference':{'byPath':{'path':'../'+model.name}}},
     'item/report/definitionProperties/2.0.0')
save(model/'definition.pbism',{'version':'1.0','settings':{}},'item/semanticModel/definitionProperties/1.0.0')
with (root/'review.csv').open(encoding='utf8',newline='') as f:
    columns,*rows=csv.reader(f)
numeric={2,3,4,7}
columns.append('Priority')
for rank,row in enumerate(rows,1):
    row.append(rank)
    for j in numeric: row[j]=int(row[j])
payload=base64.b64encode(zlib.compress(json.dumps(rows,separators=(',',':')).encode(),9)[2:-4]).decode()
assert json.loads(zlib.decompress(base64.b64decode(payload),-15))==rows
types=', '.join('{"'+c+'", '+('Int64.Type' if i in numeric else 'type text')+'}' for i,c in enumerate(columns))
m=['let','    Payload = "'+payload+'",',
   '    Rows = Json.Document(Binary.Decompress(Binary.FromText(Payload, BinaryEncoding.Base64), Compression.Deflate)),',
   '    Data = Table.FromRows(Rows, '+json.dumps(columns)+'),',
   '    Typed = Table.TransformColumnTypes(Data, {'+types+'})','in','    Typed']
measures=[
    ('Stock codes','COUNTROWS(Catalog)'),
    ('Codes to review','CALCULATE(COUNTROWS(Catalog), KEEPFILTERS(Catalog[Labels] > 1)) + 0'),
    ('Sales rows','SUM(Catalog[Sales lines])'),
    ('Other label rows','SUM(Catalog[Variant lines])'),
    ('Top ten share','DIVIDE(CALCULATE([Other label rows], KEEPFILTERS(Catalog[Priority] <= 10)), [Other label rows])'),
    ('Top ten rows','CALCULATE([Other label rows], KEEPFILTERS(Catalog[Priority] <= 10))')]
table={'name':'Catalog','columns':[{'name':c,'dataType':'int64' if i in numeric else 'string',
       'sourceColumn':c,'summarizeBy':'none'} for i,c in enumerate(columns)],
       'measures':[{'name':n,'expression':x,'formatString':'0.0%' if n=='Top ten share' else '#,0'} for n,x in measures],
       'partitions':[{'name':'Catalog','mode':'import','source':{'type':'m','expression':m}}]}
save(model/'model.bim',{'name':'Catalog','compatibilityLevel':1567,
     'model':{'culture':'en-GB','defaultPowerBIDataSourceVersion':'powerBI_V3','tables':[table]}})
definition=report/'definition'
pageid='e86f7a5657e6c7e9d232'
page=definition/'pages'/pageid
def meta(file,kind,content,version='2.0.0'):
    save(file,content,'item/report/definition/'+kind+'/'+version)
meta(definition/'version.json','versionMetadata',{'version':'2.0.0'},'1.0.0')
meta(definition/'report.json','report',{'themeCollection':{}},'2.1.0')
meta(definition/'pages/pages.json','pagesMetadata',{'pageOrder':[pageid],'activePageName':pageid},'1.0.0')
meta(page/'page.json','page',{'name':pageid,'displayName':'Product description audit','displayOption':'FitToPage',
     'height':720,'width':1280})
def field(name):
    return {('Column' if name in columns else 'Measure'):{'Expression':{'SourceRef':{'Entity':'Catalog'}},'Property':name}}
def literal(value): return {'expr':{'Literal':{'Value':value}}}
def visual(i,kind,roles,box,title=None,sort=None):
    vid=f'{i:020x}'
    x,y,w,h=box
    q={'queryState':{k:{'projections':[{'field':field(v),'queryRef':'Catalog.'+v,'nativeQueryRef':v} for v in vals]}
                      for k,vals in roles.items()}}
    if sort:
        q['sortDefinition']={'sort':[{'field':field(sort),'direction':'Descending'}]}
    cfg={'visualType':kind,'query':q}
    if title:
        cfg['visualContainerObjects']={'title':[{'properties':{'show':literal('true'),'text':literal("'"+title+"'")}}]}
    meta(page/'visuals'/vid/'visual.json','visualContainer',{'name':vid,'position':{
        'x':x,'y':y,'width':w,'height':h,'z':i,'tabOrder':i},'visual':cfg},'2.1.0')
for i,name in enumerate(['Sales rows','Stock codes','Codes to review','Other label rows','Top ten share']):
    visual(i+1,'card',{'Values':[name]},[16+i*250,12,244,120])
visual(6,'clusteredBarChart',{'Category':['Stock code'],'Y':['Top ten rows']},[15,150,615,545],
       'Top 10 stock codes by rows with alternative labels','Top ten rows')
visual(7,'tableEx',{'Values':['Stock code','Most common label','Example alternative','Other label rows']},
       [650,150,615,545],'Review queue by number of rows with alternative labels','Other label rows')
print(len(rows),'rows encoded. Model and report written to',target)
