import streamlit as st
import redis
import pandas as pd
import time
import plotly.express as px

st.set_page_config(page_title="Enterprise Intelligence System", layout="wide")
st.sidebar.markdown("## ⚙️ Settings")
theme = st.sidebar.toggle("🌙 Dark Mode", True)

bg = "#0f172a" if theme else "#f8fafc"
card = "#1e293b" if theme else "#ffffff"
text = "#e2e8f0" if theme else "#020617"

st.markdown(f"""
<style>
.main {{
    background-color: {bg};
    color: {text};
}}

.metric-card {{
    background: {card};
    padding: 18px;
    border-radius: 14px;
    box-shadow: 0 6px 20px rgba(0,0,0,0.3);
    text-align: center;
}}

h1,h2,h3 {{
    color: {text};
}}

section[data-testid="stSidebar"] {{
    background-color: {card};
}}
</style>
""", unsafe_allow_html=True)

# -------------------------
# REDIS
# -------------------------
r = redis.Redis(host='localhost', port=6379, decode_responses=True)

# -------------------------
# LOGIN + ROLES
# -------------------------
users = {
    "admin": {"password": "admin123", "role": "admin"},
    "viewer": {"password": "viewer123", "role": "viewer"}
}

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.role = None

if not st.session_state.logged_in:
    st.title("🔐 Login")

    user = st.text_input("Username")
    pwd = st.text_input("Password", type="password")

    if st.button("Login"):
        if user in users and pwd == users[user]["password"]:
            st.session_state.logged_in = True
            st.session_state.role = users[user]["role"]
            r.set(f"session:{user}", "active", ex=300)
            st.rerun()
        else:
            st.error("Invalid credentials")

    st.stop()

# -------------------------
# HEADER
# -------------------------
st.markdown("""
# 🚀 CompanyOS Intelligence Platform
### Real-time Workforce Analytics & AI Insights
""")

# -------------------------
# SIDEBAR
# -------------------------
page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Employees", "Upload CSV", "Analytics", "Logs"]
)

# -------------------------
# FUNCTIONS
# -------------------------
def log_action(msg):
    r.lpush("logs", f"{time.strftime('%Y-%m-%d %H:%M:%S')} - {msg}")

def calculate_score(tasks, projects, history):
    consistency = sum(history)/len(history) if history else 0
    return round(tasks * 2 + projects * 3 + consistency, 2)

def detect_risk(tasks):
    if tasks == 0:
        return "🔴 Critical"
    elif tasks < 2:
        return "🟠 Warning"
    elif tasks < 4:
        return "🟡 Low"
    else:
        return "🟢 Good"

def predict_trend(history):
    if len(history) < 2:
        return "➖ Stable"
    return "📈 Improving" if history[-1] > history[0] else "📉 Declining"

# -------------------------
# LOAD DATA
# -------------------------
def load_data():
    
    keys = r.keys("employee:*")
    data = []

    for key in keys:
        emp_id = key.split(":")[1]
        emp = r.hgetall(key)

        tasks = int(r.get(f"tasks:emp:{emp_id}") or 0)
        projects = int(emp.get("projects", 0))
        raw = r.lrange(f"history:{emp_id}", 0, 10)
        history = list(map(int, raw[::-1]))
        salary = int(emp.get("salary", 0))
        bonus = int(emp.get("bonus", 0))
        commission = int(emp.get("commission", 0)) 

        emp.update({
    "id": emp_id,
    "name": emp.get("name", ""),
    "department": emp.get("department", ""),   # ✅ ADD THIS
    "role": emp.get("role", ""),
    "tasks": tasks,
    "projects": projects,
    "score": calculate_score(tasks, projects, history),
    "trend": predict_trend(history),
    "risk": detect_risk(tasks),
    "salary": int(emp.get("salary", 0)),
    "bonus": int(emp.get("bonus", 0)),
    "commission": int(emp.get("commission", 0))
})

        data.append(emp)

    return pd.DataFrame(data)

df = load_data()
df = load_data()
base_df = df.copy()

# 🚨 STOP GLOBAL EXECUTION
if page == "Dashboard":
    pass
elif page == "Employees":
    pass
elif page == "Upload CSV":
    pass
elif page == "Analytics":
    pass
elif page == "Logs":
    pass
base_df = df.copy()
# ------------------------

# -------------------------
# 🚀 DASHBOARD (PRO UI)
# -------------------------
if page == "Dashboard": 

    st.markdown("## 📊 Smart Workforce Dashboard")
    st.divider()

    if df.empty:
        st.warning("No data available")
        st.stop()

    # -------------------------
    # 🔹 KPI CARDS
    # -------------------------
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("👥 Employees", len(df))
    col2.metric("📊 Avg Score", round(df["score"].mean(), 1))
    col3.metric("📈 Total Tasks", int(df["tasks"].sum()))
    col4.metric("💰 Avg Salary", int(df["salary"].mean()))

    st.divider()

    # -------------------------
    # 🏆 TOP PERFORMER
    # -------------------------
    top = df.sort_values("score", ascending=False).iloc[0]

    st.success(f"🏆 Top Performer: {top['name']} | Score: {top['score']}")

    st.divider()

    # -------------------------
    # ⚠️ TOP 3 AT RISK
    # -------------------------
    risk_df = df.sort_values("tasks").head(3)

    st.error("⚠️ High Risk Employees (Low Tasks)")

    st.dataframe(
        risk_df[["name", "department", "tasks", "score"]],
        use_container_width=True
    )

    st.divider()

    # -------------------------
    # 📊 PERFORMANCE BAR CHART
    # -------------------------
    st.markdown("### 📊 Employee Performance Ranking")

    fig_bar = px.bar(
        df.sort_values("score", ascending=False),
        x="name",
        y="score",
        color="score",
        text="score",
        title="Score Ranking"
    )

    st.plotly_chart(fig_bar, use_container_width=True)

    st.divider()

    # -------------------------
    # 🥧 DEPARTMENT DISTRIBUTION
    # -------------------------
    st.markdown("### 🥧 Department Distribution")

    fig_pie = px.pie(
        df,
        names="department",
        title="Employees by Department"
    )

    st.plotly_chart(fig_pie, use_container_width=True)

    st.divider()

    # -------------------------
    # 📈 TASKS VS SCORE
    # -------------------------
    st.markdown("### 📊 Tasks vs Score")

    fig_group = px.bar(
        df,
        x="name",
        y=["tasks", "score"],
        barmode="group"
    )

    st.plotly_chart(fig_group, use_container_width=True)

    st.divider()

    # -------------------------
    # 🎨 RISK HIGHLIGHT TABLE
    # -------------------------
    st.markdown("### 📋 Employee Overview")

    def highlight_risk(val):
        if val == "🔴 Critical":
            return "background-color: red; color:white"
        elif val == "🟠 Warning":
            return "background-color: orange"
        elif val == "🟡 Low":
            return "background-color: yellow"
        else:
            return ""

    styled_df = df.style.map(highlight_risk, subset=["risk"])

    st.dataframe(styled_df, use_container_width=True)
           
# 👥 EMPLOYEES (STABLE VERSION)
# -------------------------
elif page == "Employees":

    st.markdown("## 👥 Employee Management")
    st.divider()

    if df.empty:
        st.warning("No employee data available")
        st.stop()

    # -------------------------
    # 📋 TABLE
    # -------------------------
    st.markdown("### 📋 Employee Table")
    st.dataframe(df, use_container_width=True)

    st.divider()

    # -------------------------
    # ➕ ADD EMPLOYEE
    # -------------------------
    st.markdown("### ➕ Add Employee")

    new_id = st.text_input("ID", key="add_id")
    new_name = st.text_input("Name", key="add_name")
    new_dept = st.text_input("Department", key="add_dept")

    new_projects = st.number_input("Projects", 0, 20, 1, key="add_proj")
    new_salary = st.number_input("Salary", 0, key="add_salary")

    if st.button("Add Employee"):

        if not new_id or not new_name:
            st.error("Fill required fields")
        else:
            r.hset(f"employee:{new_id}", mapping={
                "name": new_name,
                "department": new_dept,
                "projects": new_projects,
                "salary": new_salary,
                "bonus": 0,
                "commission": 0
            })

            r.set(f"tasks:emp:{new_id}", new_projects)
            r.lpush(f"history:{new_id}", new_projects)

            st.success("Employee added")
            st.rerun()

    st.divider()

    # -------------------------
    # ✏️ UPDATE EMPLOYEE
    # -------------------------
    st.markdown("### ✏️ Update Employee")

    update_id = st.selectbox("Select Employee", df["id"], key="upd_select")

    current = r.hgetall(f"employee:{update_id}")

    if not current:
        st.error("Employee data not found")
        st.stop()

    upd_name = st.text_input("Name", current.get("name",""), key="upd_name")
    upd_dept = st.text_input("Department", current.get("department",""), key="upd_dept")

    upd_projects = st.number_input(
        "Projects", 0, 20,
        int(current.get("projects",0)),
        key="upd_proj"
    )

    upd_salary = st.number_input(
        "Salary", 0,
        int(current.get("salary",0)),
        key="upd_salary"
    )

    if st.button("Update Employee"):

        old_salary = int(current.get("salary", 0))
        old_projects = int(current.get("projects", 0))

        old_score = calculate_score(
            int(r.get(f"tasks:emp:{update_id}") or 0),
            old_projects,
            []
        )

        new_score = calculate_score(upd_projects, upd_projects, [])

        # 🔥 audit
        r.lpush(f"audit:{update_id}", str({
            "time": time.strftime('%Y-%m-%d %H:%M:%S'),
            "old_score": old_score,
            "new_score": new_score,
            "old_salary": old_salary,
            "new_salary": upd_salary
        }))

        r.hset(f"employee:{update_id}", mapping={
            "name": upd_name,
            "department": upd_dept,
            "projects": upd_projects,
            "salary": upd_salary
        })

        r.set(f"tasks:emp:{update_id}", upd_projects)

        st.success("Updated successfully")
        st.rerun()

    st.divider()

    # -------------------------
    # ❌ DELETE
    # -------------------------
    st.markdown("### ❌ Delete Employee")

    del_id = st.selectbox("Select Employee", df["id"], key="del_select")

    if st.button("Delete Employee"):
        r.delete(f"employee:{del_id}")
        r.delete(f"tasks:emp:{del_id}")
        r.delete(f"history:{del_id}")
        r.delete(f"audit:{del_id}")

        st.warning("Employee deleted")
        st.rerun()

    st.divider()

    # -------------------------
    # 📊 TOP / LOW
    # -------------------------
    st.markdown("### 📊 Performance Summary")

    df["perf"] = df["score"] + df["tasks"]

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 🏆 Top 5")
        st.dataframe(df.sort_values("perf", ascending=False).head(5))

    with col2:
        st.markdown("#### ⚠️ Bottom 3")
        st.dataframe(df.sort_values("perf").head(3))
    # 📈 EMPLOYEE HISTORY GRAPH
    # -------------------------
    st.markdown("### 📈 Employee Performance Trend")

    selected = st.selectbox("Select Employee for Graph", df["id"], key="graph_emp")

    raw = r.lrange(f"history:{selected}", 0, 10)
    history = list(map(int, raw[::-1]))

    if history:
        chart = pd.DataFrame({
            "Step": range(len(history)),
            "Tasks": history
        })

        st.line_chart(chart.set_index("Step"))
# -------------------------
# CSV UPLOAD
# -------------------------
elif page == "Upload CSV":


    st.markdown("## 📂 Data Upload Center")
    st.caption("Upload employee dataset → auto clean → auto sync → auto logs")
    st.divider()

    uploaded_file = st.file_uploader("📁 Upload CSV File", type=["csv"])

    if uploaded_file:

        df_upload = pd.read_csv(uploaded_file)

        st.markdown("### 👀 Preview Data")
        st.dataframe(df_upload.head(), use_container_width=True)

        st.divider()

        # -------------------------
        # ✅ VALIDATION
        # -------------------------
        required_cols = [
            "id","name","department",
            "projects","salary","bonus","commission"
        ]

        missing_cols = [c for c in required_cols if c not in df_upload.columns]

        if missing_cols:
            st.error(f"❌ Missing columns: {missing_cols}")
            st.stop()

        st.success("✅ File format looks correct")

        st.divider()

        # -------------------------
        # 🧹 CLEANING
        # -------------------------
        # fill missing
        df_upload["name"] = df_upload["name"].fillna("Unknown")
        df_upload["department"] = df_upload["department"].fillna("General")

        # numeric conversions (safe)
        for col in ["projects","salary","bonus","commission"]:
            df_upload[col] = pd.to_numeric(df_upload[col], errors="coerce").fillna(0).astype(int)

        # remove duplicates by id (keep last)
        before = len(df_upload)
        df_upload = df_upload.drop_duplicates(subset=["id"], keep="last")
        after = len(df_upload)

        if before != after:
            st.warning(f"⚠️ Removed {before - after} duplicate rows (same id)")

        st.divider()

        # -------------------------
        # 📊 SUMMARY
        # -------------------------
        col1, col2, col3 = st.columns(3)
        col1.metric("Rows", len(df_upload))
        col2.metric("Departments", df_upload["department"].nunique())
        col3.metric("Avg Salary", int(df_upload["salary"].mean()))

        st.divider()

        # -------------------------
        # 🚀 UPLOAD
        # -------------------------
        if st.button("🚀 Upload to System"):

            progress = st.progress(0.0)

            for i, (_, row) in enumerate(df_upload.iterrows()):

                emp_id = str(row["id"])

                # UPSERT employee
                r.hset(f"employee:{emp_id}", mapping={
                    "name": row["name"],
                    "department": row["department"],
                    "projects": int(row["projects"]),
                    "salary": int(row["salary"]),
                    "bonus": int(row["bonus"]),
                    "commission": int(row["commission"])
                })

                # tasks + history
                r.set(f"tasks:emp:{emp_id}", int(row["projects"]))
                r.lpush(f"history:{emp_id}", int(row["projects"]))

                progress.progress((i+1)/len(df_upload))

            # -------------------------
            # 🧾 LOG ENTRY (IMPORTANT)
            # -------------------------
            r.lpush("logs", f"{time.strftime('%Y-%m-%d %H:%M:%S')} - CSV Uploaded ({len(df_upload)} rows)")

            st.success("🎉 Data uploaded, cleaned & synced successfully!")
            st.balloons()

            # 🔁 AUTO REFRESH → Dashboard/Analytics will reflect new data
            st.rerun()

    else:
        st.info("📌 Upload a CSV to begin")

# -------------------------
# -------------------------
# 📊 ANALYTICS (FINAL FIXED)
# -------------------------
elif page == "Analytics":
    # -------------------------


    st.markdown("## 📊 Advanced Analytics Dashboard")
    st.caption("AI-powered employee performance insights")
    st.divider()

    if df.empty:
        st.warning("No data available")
        st.stop()

    # -------------------------
    # 🎛 FILTERS
    # -------------------------
    col1, col2 = st.columns(2)

    with col1:
        dept_filter = st.selectbox(
            "🏢 Department",
            ["All"] + sorted(df["department"].unique())
        )

    with col2:
        min_tasks = st.slider(
            "📈 Minimum Tasks",
            0,
            int(df["tasks"].max()),
            0
        )

    filtered_df = df.copy()

    if dept_filter != "All":
        filtered_df = filtered_df[
            filtered_df["department"] == dept_filter
        ]

    filtered_df = filtered_df[
        filtered_df["tasks"] >= min_tasks
    ]

    st.divider()

    # -------------------------
    # 📊 KPI CARDS
    # -------------------------
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("👥 Employees", len(filtered_df))
    col2.metric("📊 Avg Score", round(filtered_df["score"].mean(), 1))
    col3.metric("📈 Total Tasks", int(filtered_df["tasks"].sum()))
    col4.metric("💰 Avg Salary", int(filtered_df["salary"].mean()))

    st.divider()

    # -------------------------
    # 🏆 TOP 5 PERFORMERS
    # -------------------------
    st.markdown("### 🏆 Top 5 Performers")

    filtered_df["performance"] = (
        filtered_df["score"] + filtered_df["tasks"]
    )

    top5 = filtered_df.sort_values(
        "performance", ascending=False
    ).head(5)

    st.dataframe(
        top5[["name","department","score","tasks","salary"]],
        use_container_width=True
    )

    st.divider()

    # -------------------------
    # ⚠️ BOTTOM 3 (RISK)
    # -------------------------
    st.markdown("### ⚠️ Bottom 3 Employees")

    low3 = filtered_df.sort_values("performance").head(3)

    st.dataframe(
        low3[["name","department","score","tasks","salary"]],
        use_container_width=True
    )

    st.divider()

    # -------------------------
    # 📊 PERFORMANCE CHART
    # -------------------------
    st.markdown("### 📊 Employee Performance Ranking")

    fig1 = px.bar(
        filtered_df.sort_values("score", ascending=False),
        x="name",
        y="score",
        color="score",
        text="score"
    )

    st.plotly_chart(fig1, use_container_width=True)

    st.divider()

    # -------------------------
    # 🥧 DEPARTMENT DISTRIBUTION
    # -------------------------
    st.markdown("### 🥧 Department Distribution")

    fig2 = px.pie(
        filtered_df,
        names="department"
    )

    st.plotly_chart(fig2, use_container_width=True)

    st.divider()

    # -------------------------
    # 📊 TASK VS SCORE
    # -------------------------
    st.markdown("### 📊 Tasks vs Score Comparison")

    fig3 = px.bar(
        filtered_df,
        x="name",
        y=["tasks","score"],
        barmode="group"
    )

    st.plotly_chart(fig3, use_container_width=True)

    st.divider()

    # -------------------------
    # 🤖 AI RECOMMENDATIONS
    # -------------------------
    st.markdown("### 🤖 AI Recommendations")

    def recommend(row):
        if row["score"] >= 15 and row["tasks"] >= 5:
            return "🟢 Promote"
        elif row["score"] >= 8:
            return "🟡 Train"
        else:
            return "🔴 Monitor"

    filtered_df["AI_Action"] = filtered_df.apply(recommend, axis=1)

    st.dataframe(
        filtered_df[["name","score","tasks","AI_Action"]],
        use_container_width=True
    )

    st.divider()

    # -------------------------
    # 📈 TREND INSIGHT
    # -------------------------
    st.markdown("### 📈 Performance Trend Insight")

    avg_score = filtered_df["score"].mean()

    if avg_score > 15:
        st.success("📈 Overall performance is strong")
    elif avg_score > 8:
        st.warning("⚠️ Performance is moderate")
    else:
        st.error("🚨 Performance needs improvement")

# -------------------------
# LOGS (FINAL POLISH)
# -------------------------
elif page == "Logs":

    st.subheader("📊 Employee Change History")

    emp_ids = [key.split(":")[1] for key in r.keys("employee:*")]

    selected_emp = st.selectbox("Select Employee", emp_ids)

    logs = r.lrange(f"audit:{selected_emp}", 0, 20)

    if logs:

        data = []

        for log in logs:
            record = eval(log)

            change_score = record["new_score"] - record["old_score"]
            change_salary = record["new_salary"] - record["old_salary"]

            data.append({
                "Time": record["time"],
                "Old Score": record["old_score"],
                "New Score": record["new_score"],
                "Score Change": change_score,
                "Old Salary": record["old_salary"],
                "New Salary": record["new_salary"],
                "Salary Change": change_salary
            })

        df_logs = pd.DataFrame(data)

        st.markdown("### 📋 Change History Table")
        st.dataframe(df_logs, use_container_width=True)

        st.divider()

        # 📈 GRAPH
        st.markdown("### 📈 Score & Salary Trend")

        df_logs = df_logs[::-1]

        st.line_chart(
            df_logs[["Old Score","New Score","Old Salary","New Salary"]]
        )

        # 🔥 ALERT
        if (df_logs["Score Change"] < 0).any():
            st.error("⚠️ Some employees performance decreased")

    else:
        st.info("No history available for this employee")