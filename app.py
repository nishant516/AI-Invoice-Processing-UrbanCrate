import json
import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import create_engine, text

TABLE = "public.invoices"
st.set_page_config(page_title="UrbanCrate Analytics", layout="wide")

NEED = ["invoice_number", "vendor_name", "invoice_date", "warehouse", "line_items"]


def to_obj(x):
    if isinstance(x, str):
        try:
            x = json.loads(x)
        except Exception:
            return None
    if isinstance(x, dict):
        return x["output"] if isinstance(x.get("output"), dict) else x
    return None


@st.cache_data(ttl=300)
def load():
    eng = create_engine(st.secrets["DB_URL"])
    raw = pd.read_sql(text(f"SELECT * FROM {TABLE}"), eng)
    raw.columns = [c.strip().lower().replace(" ", "_") for c in raw.columns]

    if not all(c in raw.columns for c in NEED):
        for c in raw.columns:
            objs = raw[c].map(to_obj)
            if objs.notna().any():
                flat = pd.DataFrame([o or {} for o in objs])
                flat.columns = [k.strip().lower().replace(" ", "_") for k in flat.columns]
                if any(n in flat.columns for n in NEED):
                    raw = pd.concat([raw.drop(columns=[c]), flat], axis=1)
                    break
    for c in NEED:
        if c not in raw.columns:
            raw[c] = None
    raw["invoice_date"] = pd.to_datetime(raw["invoice_date"], errors="coerce")

    rows = []
    for _, r in raw.iterrows():
        items = r.line_items
        if isinstance(items, str):
            try:
                items = json.loads(items)
            except Exception:
                items = []
        for i in (items or []):
            rows.append({
                "invoice_number": r.invoice_number,
                "vendor_name": r.vendor_name,
                "invoice_date": r.invoice_date,
                "warehouse": r.warehouse,
                "description": i.get("description"),
                "hsn": i.get("hsn"),
                "quantity": i.get("quantity") or 0,
                "unit": i.get("unit"),
                "unit_rate": i.get("unit_rate") or 0,
                "amount": i.get("amount") or 0,
            })
    lines = pd.DataFrame(rows)
    inv = (lines.groupby(["invoice_number", "vendor_name", "invoice_date", "warehouse"],
                         dropna=False, as_index=False).amount.sum()
                .rename(columns={"amount": "total"}))
    return raw, inv, lines


raw, inv, lines = load()
st.title("UrbanCrate Invoice Analytics")
if st.button("Refresh data"):
    st.cache_data.clear()
    st.rerun()

with st.sidebar:
    st.header("Filters")
    dmin, dmax = inv.invoice_date.min(), inv.invoice_date.max()
    dr = st.date_input("Date range", (dmin, dmax)) if pd.notna(dmin) else None
    wh = st.multiselect("Warehouse", sorted(inv.warehouse.dropna().unique()))
    vn = st.multiselect("Vendor", sorted(inv.vendor_name.dropna().unique()))


def f(df):
    if dr and len(dr) == 2:
        df = df[(df.invoice_date >= pd.Timestamp(dr[0])) & (df.invoice_date <= pd.Timestamp(dr[1]))]
    if wh:
        df = df[df.warehouse.isin(wh)]
    if vn:
        df = df[df.vendor_name.isin(vn)]
    return df


I, L = f(inv), f(lines)

k = st.columns(5)
k[0].metric("Invoices", f"{len(I):,}")
k[1].metric("Total spend", f"₹{I.total.sum():,.0f}")
k[2].metric("Avg invoice", f"₹{I.total.mean():,.0f}" if len(I) else "–")
k[3].metric("Vendors", I.vendor_name.nunique())
k[4].metric("Line items", f"{len(L):,}")

t1, t2, t3, t4 = st.tabs(["Overview", "Vendors", "Items", "Data quality"])

with t1:
    a, b = st.columns(2)
    w = I.groupby("warehouse", dropna=False, as_index=False).total.sum()
    a.plotly_chart(px.pie(w, names="warehouse", values="total", hole=.5,
                          title="Spend share by warehouse"), use_container_width=True)
    m = I.dropna(subset=["invoice_date"]).copy()
    m["month"] = m.invoice_date.dt.to_period("M").astype(str)
    mt = m.groupby(["month", "warehouse"], as_index=False).total.sum()
    b.plotly_chart(px.bar(mt, x="month", y="total", color="warehouse",
                          title="Monthly spend by warehouse"), use_container_width=True)

with t2:
    v = (I.groupby("vendor_name", as_index=False)
           .agg(spend=("total", "sum"), invoices=("invoice_number", "count"))
           .sort_values("spend", ascending=False))
    v["share_%"] = (v.spend / v.spend.sum() * 100).round(1)
    st.plotly_chart(px.bar(v.head(10).sort_values("spend"), x="spend", y="vendor_name",
                           orientation="h", title="Top 10 vendors by spend"),
                    use_container_width=True)
    st.dataframe(v, use_container_width=True)

with t3:
    it = (L.groupby("description", as_index=False)
            .agg(spend=("amount", "sum"), qty=("quantity", "sum"), avg_rate=("unit_rate", "mean"))
            .sort_values("spend", ascending=False))
    st.plotly_chart(px.bar(it.head(10).sort_values("spend"), x="spend", y="description",
                           orientation="h", title="Top 10 items by spend"),
                    use_container_width=True)
    st.dataframe(it, use_container_width=True)
    pv = L.groupby(["description", "vendor_name"], as_index=False).unit_rate.mean()
    multi = pv.groupby("description").filter(lambda g: len(g) > 1)
    if not multi.empty:
        st.subheader("Same item, different vendor rates")
        st.dataframe(multi.sort_values(["description", "unit_rate"]), use_container_width=True)

with t4:
    cols = ["invoice_number", "vendor_name", "invoice_date", "warehouse"]
    miss = raw[cols].isna().sum().rename("missing").to_frame()
    miss["% missing"] = (miss.missing / len(raw) * 100).round(1)
    st.dataframe(miss)
    dup = raw[raw.duplicated(["vendor_name", "invoice_number"], keep=False)]
    st.write(f"Possible duplicate invoices: {len(dup)}")
    st.dataframe(dup)
    st.download_button("Download invoices (CSV)", I.to_csv(index=False), "invoices.csv")
