"""Business intelligence aggregations over the same read-only synthetic SQLite dataset."""
from datetime import date, timedelta
from collections import defaultdict
from contextlib import closing
from engine import demo_db, REGIONS, CATEGORIES, QueryError

BEGIN=date(2025,1,1)
END=date(2025,12,31)
VALID_STATUS=("completed","pending","cancelled")

def filters(data):
    try:
        start=date.fromisoformat(data.get("start","2025-01-01"))
        end=date.fromisoformat(data.get("end","2025-12-31"))
    except (TypeError,ValueError):
        raise QueryError("Use valid YYYY-MM-DD dates.")
    if not BEGIN<=start<=end<=END: raise QueryError("Choose a date range in 2025.")
    region=data.get("region") or None
    category=data.get("category") or None
    if region not in (None,*REGIONS) or category not in (None,*CATEGORIES):
        raise QueryError("Unknown filter.")
    return start,end,region,category

def load_rows(start,end,region,category):
    sql="SELECT id,order_date,region,category,status,gross,discount,returns,cost,units FROM orders WHERE order_date>=? AND order_date<=?"
    params=[start.isoformat(),end.isoformat()]
    if region: sql+=" AND region=?"; params.append(region)
    if category: sql+=" AND category=?";params.append(category)
    sql+=" ORDER BY order_date DESC,id DESC"
    with closing(demo_db()) as db:
        fields=("id","date","region","category","status","gross","discount","returns","cost","units")
        rows=[dict(zip(fields,row)) for row in db.execute(sql,params)]
    for row in rows:
        row["revenue"]=row["gross"]-row["discount"]-row["returns"] if row["status"]=="completed" else 0
        row["profit"]=row["revenue"]-row["cost"] if row["status"]=="completed" else 0
    return rows

def summary(rows):
    complete=[r for r in rows if r["status"]=="completed"]
    revenue=sum(r["revenue"] for r in complete)
    profit=sum(r["profit"] for r in complete)
    n=len(complete)
    return {"revenue":revenue,"profit":profit,"orders":n,"units":sum(r["units"] for r in complete),
      "margin":round(100*profit/revenue,2) if revenue else None,
      "aov":round(revenue/n,2) if n else None,
      "gross":sum(r["gross"] for r in complete),
      "discount":sum(r["discount"] for r in complete),
      "returns":sum(r["returns"] for r in complete),
      "cost":sum(r["cost"] for r in complete)}

def grouped(rows,key,values):
    return [{"label":value,**summary([r for r in rows if key(r)==value])} for value in values]

def month_range(start,end):
    # Calendar months including months with no records.
    m=date(start.year,start.month,1)
    out=[]
    while m<=end:
        out.append(m.strftime("%Y-%m"))
        m=date(m.year+(m.month==12),m.month%12+1,1)
    return out

def overview(data):
    start,end,region,category=filters(data)
    rows=load_rows(start,end,region,category)
    current=summary(rows)
    # Compare against the immediately preceding equal-length calendar-day window.
    duration=(end-start).days+1
    p_end=start-timedelta(days=1);p_start=p_end-timedelta(days=duration-1)
    prev=summary(load_rows(p_start,p_end,region,category)) if p_start>=BEGIN else None
    cards=[]
    for k,title,kind in [("revenue","Net revenue","money"),("profit","Gross profit","money"),("orders","Completed orders","number"),("units","Units sold","number"),("margin","Gross margin","percent"),("aov","Average order value","money")]:
        v=current[k];old=prev[k] if prev else None
        delta=(round(v-old,2) if k=="margin" else round((v-old)/abs(old)*100,2)) if old is not None and v is not None and (old!=0 or k=="margin") else None
        cards.append({"id":k,"label":title,"value":v,"kind":kind,"previous":old,"change":delta,"change_type":"percentage points" if k=="margin" else "percent"})
    months=grouped(rows,lambda r:r["date"][:7],month_range(start,end))
    by_region=grouped(rows,lambda r:r["region"],[region] if region else REGIONS)
    by_category=grouped(rows,lambda r:r["category"],[category] if category else CATEGORIES)
    matrix=[{"region":r,"category":c,**summary([x for x in rows if x["region"]==r and x["category"]==c])} for r in ([region] if region else REGIONS) for c in ([category] if category else CATEGORIES)]
    states={s:sum(r["status"]==s for r in rows) for s in VALID_STATUS}
    sorted_regions=sorted(by_region,key=lambda r:r["revenue"],reverse=True)
    sorted_categories=sorted(by_category,key=lambda r:r["revenue"],reverse=True)
    insights=[]
    if current["revenue"]>0:
        top=sorted_categories[0];insights.append({"type":"category","title":"Largest revenue contributor","text":f"{top['label']} accounted for {100*top['revenue']/current['revenue']:.1f}% of completed-order revenue.","source":"Completed orders: category net revenue / total net revenue"})
        top=sorted_regions[0];insights.append({"type":"region","title":"Leading region","text":f"{top['label']} contributed INR {top['revenue']:,.0f} in net revenue.","source":"Completed orders grouped by region"})
        if len(months)>1:
            peak=max(months,key=lambda m:m["revenue"])
            insights.append({"type":"trend","title":"Peak month in selection","text":f"{peak['label']} generated INR {peak['revenue']:,.0f} in revenue.","source":"Monthly completed-order net revenue"})
    if prev is not None and prev["revenue"]:
        change=100*(current["revenue"]-prev["revenue"])/prev["revenue"]
        insights.append({"type":"variance","title":"Period change","text":f"Revenue {'increased' if change>=0 else 'decreased'} {abs(change):.1f}% versus the preceding equal-length window.","source":f"Comparison: {p_start} to {p_end}"})
    if not insights: insights.append({"type":"empty","title":"No completed orders","text":"No sales performance conclusion can be drawn for this selection.","source":"Completed orders only"})
    ids=[r["id"] for r in rows]
    return {"cards":cards,"totals":current,"filters":{"start":str(start),"end":str(end),"region":region,"category":category},"previous_range":[str(p_start),str(p_end)] if prev is not None else None,"monthly":months,"region":sorted_regions,"category":sorted_categories,"matrix":matrix,"status":states,"quality":{"rows":len(rows),"duplicates":len(ids)-len(set(ids)),"missing":sum(any(v is None for v in r.values()) for r in rows),"completed_ratio":round(100*states["completed"]/len(rows),1) if rows else None},"insights":insights,"source":"Synthetic 2025 demo; completed orders only for financial KPIs. Definitions in metrics.md."}

def records(data):
    start,end,region,category=filters(data)
    status=data.get("status") or None
    if status not in (None,*VALID_STATUS): raise QueryError("Invalid order status.")
    try:
        page=int(data.get("page",1));size=int(data.get("size",20))
    except (ValueError,TypeError): raise QueryError("Invalid page.")
    if not 1<=page<=1000 or not 1<=size<=1000: raise QueryError("Invalid pagination.")
    rows=load_rows(start,end,region,category)
    if status: rows=[r for r in rows if r["status"]==status]
    return {"rows":rows[(page-1)*size:page*size],"total":len(rows),"page":page,"size":size}
