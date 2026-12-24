
import streamlit as st
import duckdb
import plotly.express as px

st.set_page_config(page_title="VUVL Docket Dashboard", layout="wide")
con = duckdb.connect("data/vuvl.duckdb", read_only=True)

def options(col):
    return [r[0] for r in con.execute(
        f"SELECT {col} FROM fact_dockets WHERE {col} IS NOT NULL GROUP BY {col} ORDER BY COUNT(*) DESC"
    ).fetchall()]

st.sidebar.title("Filters")
sel_nature = st.sidebar.selectbox("Complaint Category", ["All"] + options("nature"))
sel_sub = st.sidebar.selectbox("Subdivision", ["All"] + options("subdivision"))
sel_cons = st.sidebar.selectbox("Consumer Category", ["All"] + options("cons_cat"))
sel_area = st.sidebar.selectbox("Area Type", ["All"] + options("area_type"))

conds = []
if sel_nature != "All":
    conds.append(f"nature = '{sel_nature}'")
if sel_sub != "All":
    conds.append(f"subdivision = '{sel_sub}'")
if sel_cons != "All":
    conds.append(f"cons_cat = '{sel_cons}'")
if sel_area != "All":
    conds.append(f"area_type = '{sel_area}'")
where = ("WHERE " + " AND ".join(conds)) if conds else ""
and_where = ("AND " + " AND ".join(conds)) if conds else ""

total = con.execute(f"SELECT COUNT(*) FROM fact_dockets {where}").fetchone()[0]
closed = con.execute(f"SELECT COUNT(*) FROM fact_dockets WHERE closed_at IS NOT NULL {and_where}").fetchone()[0]
kpi = con.execute(f"""
SELECT MEDIAN(restore_hours) AS median_hrs,
QUANTILE_CONT(restore_hours, 0.9) AS p90_hrs,
AVG(within_standard) * 100 AS pct_within
FROM fact_dockets {where}
""").fetchdf().iloc[0]

st.title("VUVL Docket Dashboard")
st.caption("Nov 2025 - Oct 2026 | Source: fact_dockets")
st.divider()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Dockets Logged", f"{total:,}")
c2.metric("Closed", f"{closed:,}")
c3.metric("Open / Pending", f"{total - closed:,}")
c4.metric("Within SoP", f"{kpi.pct_within:.1f}%")
c5, c6 = st.columns(2)
c5.metric("Median Resolution", f"{kpi.median_hrs:.1f} hrs")
c6.metric("90th Percentile", f"{kpi.p90_hrs:.1f} hrs")
st.divider()

by_cat = con.execute(f"""
SELECT nature AS complaint_category, COUNT(*) AS logged,
COUNT(*) - COUNT(closed_at) AS pending,
ROUND(AVG(within_standard) * 100, 1) AS within_pct
FROM fact_dockets {where}
GROUP BY nature ORDER BY logged DESC
""").fetchdf()

left, right = st.columns(2)
with left:
    st.subheader("Dockets by Complaint Category")
    st.plotly_chart(px.bar(by_cat, x="complaint_category", y="logged", text="logged"), use_container_width=True)
with right:
    st.subheader("Within SoP % by Complaint Category")
    st.plotly_chart(px.bar(by_cat, x="complaint_category", y="within_pct", text="within_pct"), use_container_width=True)
st.dataframe(by_cat, use_container_width=True, hide_index=True)

by_cons = con.execute(f"""
SELECT cons_cat AS consumer_category, COUNT(*) AS logged,
COUNT(*) - COUNT(closed_at) AS pending,
ROUND(AVG(within_standard) * 100, 1) AS within_pct
FROM fact_dockets {where}
GROUP BY cons_cat ORDER BY logged DESC
""").fetchdf()
st.subheader("Dockets by Consumer Category")
st.plotly_chart(px.bar(by_cons, x="consumer_category", y="logged", text="logged"), use_container_width=True)

st.subheader("Subdivision Performance")
by_sub = con.execute(f"""
SELECT subdivision, COUNT(*) AS logged,
COUNT(closed_at) AS closed,
COUNT(*) - COUNT(closed_at) AS pending,
ROUND(AVG(within_standard) * 100, 1) AS within_pct,
ROUND(MEDIAN(restore_hours), 1) AS median_hrs
FROM fact_dockets {where}
GROUP BY subdivision ORDER BY logged DESC
""").fetchdf()
st.dataframe(by_sub, use_container_width=True, hide_index=True)

st.subheader("Pending Dockets by Subdivision")
st.plotly_chart(px.bar(by_sub, x="subdivision", y="pending", text="pending"), use_container_width=True)
con.close()
