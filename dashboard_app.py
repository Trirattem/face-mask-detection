import streamlit as st
import sqlite3
import pandas as pd
import os
import altair as alt
from datetime import datetime, timedelta
from PIL import Image
from streamlit_autorefresh import st_autorefresh

# -----------------------------------------------------------
# CONFIG
# -----------------------------------------------------------
st.set_page_config(
    page_title="🛡️ Smart Safety Dashboard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

DB_PATH = "safety_events.db"
DATA_RETENTION_DAYS = 7  # ลบข้อมูลเก่ากว่า 7 วัน

# -----------------------------------------------------------
# CSS STYLING
# -----------------------------------------------------------
def load_css():
    st.markdown("""
        <style>
            [data-testid="stMetric"] {
                background-color: #FFFFFF;
                border: 1px solid #E0E0E0;
                border-radius: 10px;
                padding: 15px;
                box-shadow: 0 4px 12px rgba(0,0,0,0.05);
                transition: transform 0.2s ease-in-out;
            }
            [data-testid="stMetric"]:hover { transform: scale(1.03); }
            [data-testid="stMetric"][aria-label*="ไม่ใส่หน้ากาก"] [data-testid="stMetricValue"] { color: #D32F2F; }
            [data-testid="stMetric"][aria-label*="ใส่หน้ากาก"] [data-testid="stMetricValue"] { color: #388E3C; }
            [data-testid="stMetric"][aria-label*="Compliance"] [data-testid="stMetricValue"] { color: #1976D2; }
            [data-testid="stExpander"] {
                background-color: #FAFAFA;
                border-radius: 8px;
                border: 1px solid #EEEEEE;
                box-shadow: 0 2px 4px rgba(0,0,0,0.03);
                margin-bottom: 10px;
            }
            [data-testid="stExpander"] summary {
                font-weight: 600;
                font-size: 1.05rem;
            }
        </style>
    """, unsafe_allow_html=True)

# -----------------------------------------------------------
# DB CLEANUP (ลบข้อมูลเก่ากว่า 7 วัน)
# -----------------------------------------------------------
def cleanup_old_data():
    try:
        cutoff_time = (datetime.utcnow() - timedelta(days=DATA_RETENTION_DAYS)).isoformat()
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("DELETE FROM events WHERE ts < ?", (cutoff_time,))
            conn.commit()
        print(f"🧹 ลบข้อมูลเก่ากว่า {DATA_RETENTION_DAYS} วันเรียบร้อยแล้ว ({cutoff_time})")
    except Exception as e:
        print("⚠️ Error during cleanup:", e)


# -----------------------------------------------------------
# DB ADMIN (ลบข้อมูลทั้งหมด) 
# -----------------------------------------------------------
def clear_all_events():
    """🚨 (Admin) ลบข้อมูลทั้งหมดออกจากตาราง events"""
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("DELETE FROM events") # ลบทุกแถว
            conn.commit()
        print("🚨 ADMIN ACTION: Cleared all events from database.")
        # สำคัญมาก: ล้าง cache ของ streamlit เพื่อให้ load_events() ดึงข้อมูลใหม่ (ที่ว่างเปล่า)
        st.cache_data.clear()
        st.success("✅ ล้างข้อมูลเหตุการณ์ทั้งหมดเรียบร้อยแล้ว")
    except Exception as e:
        st.error(f"เกิดข้อผิดพลาดในการล้างข้อมูล: {e}")
        print(f"⚠️ Error clearing all events: {e}")

# -----------------------------------------------------------
# LOAD DATA
# -----------------------------------------------------------
@st.cache_data(ttl=30)
def load_events(limit=2000):
    """โหลดข้อมูลล่าสุดจากฐานข้อมูล"""
    try:
        with sqlite3.connect(DB_PATH) as conn:
            df = pd.read_sql_query("""
                SELECT ts, device_id, zone, cls, conf, snapshot_path
                FROM events ORDER BY ts DESC LIMIT ?
            """, conn, params=(limit,))
        df["ts"] = pd.to_datetime(df["ts"])
        return df
    except Exception as e:
        st.error(f"เกิดข้อผิดพลาดในการโหลดข้อมูล: {e}")
        return pd.DataFrame()

# -----------------------------------------------------------
# MAIN SCRIPT
# -----------------------------------------------------------
load_css()

# 🔁 ตั้งค่า Auto Refresh ทุก 30 วินาที
REFRESH_INTERVAL = 30  # วินาที
st_autorefresh(interval=REFRESH_INTERVAL * 1000, limit=None, key="refresh")

# -----------------------------------------------------------
# CLEANUP ทุกครั้งก่อนโหลดข้อมูล
# -----------------------------------------------------------
cleanup_old_data()

# -----------------------------------------------------------
# โหลดข้อมูล
# -----------------------------------------------------------
st.title("🟢 Smart Safety Monitoring Dashboard")
st.caption(f"อัปเดตอัตโนมัติทุก {REFRESH_INTERVAL} วินาที | ⏱️ เวลา: {datetime.now().strftime('%H:%M:%S')}")

df = load_events(2000)
if df.empty:
    st.warning("⚠️ ยังไม่มีข้อมูลจากระบบตรวจจับ กรุณารอสักครู่...")
    st.stop()

# -----------------------------------------------------------
# FILTERS
# -----------------------------------------------------------
st.sidebar.title("🛡️ Smart Safety")
st.sidebar.caption("ระบบติดตามความปลอดภัยแบบอัตโนมัติ")

st.sidebar.header("🧩 ตัวกรองข้อมูล")
min_date, max_date = df["ts"].min().date(), df["ts"].max().date()

# ถ้า df ไม่ว่างเปล่า, ให้แสดงตัวกรอง
if not df.empty:
    min_date, max_date = df["ts"].min().date(), df["ts"].max().date()
    selected_date = st.sidebar.date_input(
        "📅 เลือกวันที่",
        value=max_date,
        min_value=min_date,
        max_value=max_date
    )

    zones = ["ทั้งหมด"] + sorted(df["zone"].dropna().unique().tolist())
    cams = ["ทั้งหมด"] + sorted(df["device_id"].dropna().unique().tolist())
    selected_zone = st.sidebar.selectbox("📍 เลือกโซน", zones)
    selected_cam = st.sidebar.selectbox("🎥 เลือกกล้อง", cams)
else:
    # ถ้า df ว่างเปล่า, ให้แสดงตัวกรองแบบ disabled
    st.sidebar.date_input("📅 เลือกวันที่", value=datetime.now().date(), disabled=True)
    st.sidebar.selectbox("📍 เลือกโซน", ["ทั้งหมด"], disabled=True)
    st.sidebar.selectbox("🎥 เลือกกล้อง", ["ทั้งหมด"], disabled=True)
    selected_date = datetime.now().date()
    selected_zone = "ทั้งหมด"
    selected_cam = "ทั้งหมด"

# กรองข้อมูลตามตัวเลือก
df_filtered = df[df["ts"].dt.date == selected_date]
if selected_zone != "ทั้งหมด":
    df_filtered = df_filtered[df_filtered["zone"] == selected_zone]
if selected_cam != "ทั้งหมด":
    df_filtered = df_filtered[df_filtered["device_id"] == selected_cam]

# -----------------------------------------------------------
# EXPORT
# -----------------------------------------------------------
st.sidebar.header("📤 ส่งออกข้อมูล")
if not df_filtered.empty:
    csv = df_filtered.to_csv(index=False).encode("utf-8")
    st.sidebar.download_button(
        label="📥 ดาวน์โหลดข้อมูล CSV",
        data=csv,
        file_name=f"safety_events_{selected_date}_{selected_zone}.csv",
        mime="text/csv",
        use_container_width=True
    )
else:
    st.sidebar.info("ไม่มีข้อมูลให้ดาวน์โหลด")

# -----------------------------------------------------------
# 🌟 NEW: ADMIN ZONE (ปุ่มล้างข้อมูล)
# -----------------------------------------------------------
st.sidebar.header("⚠️ โซนผู้ดูแล (Admin)")
with st.sidebar.expander("ล้างข้อมูลเหตุการณ์ทั้งหมด", expanded=False):
    st.warning("การกระทำนี้จะลบข้อมูลเหตุการณ์ทั้งหมดออกจากฐานข้อมูลอย่างถาวร ไม่สามารถกู้คืนได้")
    
    # ปุ่มยืนยันการลบ
    if st.button("🔴 ยืนยันการล้างข้อมูลทั้งหมด", use_container_width=True):
        clear_all_events()
        # Rerun สคริปต์ทันทีเพื่อให้หน้าจออัปเดตเป็นสถานะว่างเปล่า
        st.rerun() 

# -----------------------------------------------------------
# MAIN PAGE CONTENT (ต่อ)
# -----------------------------------------------------------

# ถ้าข้อมูล (หลังโหลด) ว่างเปล่า, ให้หยุดทำงานที่นี่
if df.empty:
    st.stop() # หยุดการทำงานของสคริปต์ส่วนที่เหลือ (ส่วนแสดงผล)

# ถ้าข้อมูล (หลังกรอง) ว่างเปล่า, ให้แจ้งเตือน แต่ยังทำงานต่อ
if df_filtered.empty:
    st.info("ไม่พบข้อมูลตามตัวกรองที่เลือก")
    st.stop()

# -----------------------------------------------------------
# KPI SUMMARY
# -----------------------------------------------------------
mask_count = (df_filtered["cls"] == "mask").sum()
no_mask_count = (df_filtered["cls"] == "no_mask").sum()
total = mask_count + no_mask_count
compliance = (mask_count / total * 100) if total > 0 else 100

col1, col2, col3, col4 = st.columns(4)
col1.metric("😷 ใส่หน้ากาก", f"{mask_count:,}")
col2.metric("❌ ไม่ใส่หน้ากาก", f"{no_mask_count:,}")
col3.metric("📊 Compliance", f"{compliance:.1f}%")
col4.metric("🕒 อัปเดตล่าสุด", datetime.now().strftime("%H:%M:%S"))

if compliance < 60:
    st.error(f"🚨 ความปลอดภัยต่ำมาก! Compliance เพียง {compliance:.1f}%")
elif compliance < 80:
    st.warning(f"⚠️ Compliance ลดลง ({compliance:.1f}%) – โปรดตรวจสอบโซนนี้")
else:
    st.success(f"✅ ระบบอยู่ในระดับปลอดภัย (Compliance {compliance:.1f}%)")

# -----------------------------------------------------------
# TABS (เหตุการณ์ / การวิเคราะห์)
# -----------------------------------------------------------
tab1, tab2 = st.tabs(["📷 เหตุการณ์ล่าสุด", "📈 การวิเคราะห์ข้อมูล"])

# --- TAB 1 ---
with tab1:
    st.subheader("📷 เหตุการณ์ล่าสุด")
    show_limit = st.slider("จำนวนเหตุการณ์ที่ต้องการแสดง", 5, 50, 10)
    recent = df_filtered.head(show_limit)

    for _, row in recent.iterrows():
        icon = "😷" if row["cls"] == "mask" else "❌"
        label = f"{icon} {row['cls']} | Zone: {row['zone']} | Time: {row['ts'].strftime('%H:%M:%S')}"
        with st.expander(label):
            col_img, col_info = st.columns([1, 2])
            with col_img:
                if pd.notna(row["snapshot_path"]) and os.path.exists(row["snapshot_path"]):
                    st.image(
                        Image.open(row["snapshot_path"]),
                        caption=f"{row['cls']} ({row['conf']:.2f})",
                        use_container_width=True
                    )
                else:
                    st.text("❌ ไม่พบไฟล์ภาพ")
            with col_info:
                st.markdown(f"""
                - **Class:** `{row['cls']}`
                - **Confidence:** `{row['conf']:.2f}`
                - **Zone:** `{row['zone']}`
                - **Camera:** `{row['device_id']}`
                - **Time:** `{row['ts'].strftime('%Y-%m-%d %H:%M:%S')}`
                """)

# --- TAB 2 ---
with tab2:
    st.subheader("📊 การวิเคราะห์เหตุการณ์")

    by_cls = df_filtered.groupby("cls").size().reset_index(name="count")
    color_scale = alt.Scale(domain=["mask", "no_mask"], range=["#388E3C", "#D32F2F"])
    chart_cls = alt.Chart(by_cls).mark_bar().encode(
        x=alt.X("cls", title="ประเภท"),
        y=alt.Y("count", title="จำนวนเหตุการณ์"),
        color=alt.Color("cls", scale=color_scale, legend=None),
        tooltip=["cls", "count"]
    )
    st.altair_chart(chart_cls, use_container_width=True)

    by_zone = df_filtered.groupby("zone").size().reset_index(name="events")
    chart_zone = alt.Chart(by_zone).mark_bar().encode(
        x=alt.X("events", title="จำนวนเหตุการณ์"),
        y=alt.Y("zone", title="โซน", sort="-x"),
        tooltip=["zone", "events"]
    )
    st.altair_chart(chart_zone, use_container_width=True)

    st.subheader("⏰ แนวโน้มรายชั่วโมง (Hourly Trend)")
    df_filtered["hour"] = df_filtered["ts"].dt.hour
    trend = df_filtered.groupby(["hour", "cls"]).size().unstack(fill_value=0)
    for col in ["mask", "no_mask"]:
        if col not in trend.columns:
            trend[col] = 0
    trend_for_chart = trend[["mask", "no_mask"]]
    st.line_chart(trend_for_chart, color=["#388E3C", "#D32F2F"])

# -----------------------------------------------------------
# FOOTER
# -----------------------------------------------------------
st.markdown("---")
st.caption(f"📅 ข้อมูลล่าสุดเมื่อ: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | ระบบแสดงผลอัตโนมัติทุก {REFRESH_INTERVAL} วินาที © Smart Safety 2025")
