"""Generate a tiny synthetic workbook for local testing; no personal data."""
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from xml.sax.saxutils import escape
from pathlib import Path

def fixture():
    ns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    pkg="http://schemas.openxmlformats.org/package/2006/relationships"
    sales=[["Date","Region","Revenue","Cost","Profit"],["2025-01-15","Bengaluru",1000,1200,-200],["2025-01-22","Mumbai",2000,1200,800],["2025-02-10","Bengaluru",900,1250,-350],["2025-02-17","Delhi",3000,1300,1700],["2025-03-11","Mumbai",2500,1900,600],["2025-03-25","Delhi",2600,2100,500],["2025-04-03","Bengaluru",1200,1100,100],["2025-04-20","Mumbai",1800,2200,-400]]
    inventory=[["SKU","Category","Stock"],["S01","Home",12],["S02","Beauty",44],["S03","Home",8]]
    def worksheet(rows):
        output=[]
        for n,row in enumerate(rows,1):
            cells=[]
            for i,v in enumerate(row):
                location=chr(65+i)+str(n)
                if isinstance(v,str):cells.append(f'<c r="{location}" t="inlineStr"><is><t>{escape(v)}</t></is></c>')
                else:cells.append(f'<c r="{location}"><v>{v}</v></c>')
            output.append(f'<row r="{n}">'+''.join(cells)+'</row>')
        return f'<worksheet xmlns="{ns}"><sheetData>'+''.join(output)+'</sheetData></worksheet>'
    b=BytesIO()
    with ZipFile(b,"w",ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        z.writestr("_rels/.rels",f'<Relationships xmlns="{pkg}"><Relationship Id="rId1" Type="{rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml",f'<workbook xmlns="{ns}" xmlns:r="{rel}"><sheets><sheet name="Retail Sales" sheetId="1" r:id="rId1"/><sheet name="Inventory" sheetId="2" r:id="rId2"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",f'<Relationships xmlns="{pkg}"><Relationship Id="rId1" Type="{rel}/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="{rel}/worksheet" Target="worksheets/sheet2.xml"/></Relationships>')
        z.writestr("xl/worksheets/sheet1.xml",worksheet(sales));z.writestr("xl/worksheets/sheet2.xml",worksheet(inventory))
    return b.getvalue()

if __name__=="__main__":
    dest=Path(__file__).resolve().parent/"fixtures"/"sample-workbook.xlsx"
    dest.parent.mkdir(exist_ok=True)
    dest.write_bytes(fixture())
    print(dest)

