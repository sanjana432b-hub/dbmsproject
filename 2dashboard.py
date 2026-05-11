import streamlit as st
import redis
import pandas as pd
import time
import plotly.express as px
from datetime import datetime

st.set_page_config(page_title="Enterprise Intelligence System", layout="wide")
# -------------------------
# 🎨 MODERN ENTERPRISE UI
# -------------------------

st.markdown("""
<style>

/* MAIN BACKGROUND */
.stApp {

    background: #f5f7fb;
    color: #111827;
    font-family: 'Inter', sans-serif;
}

/* SIDEBAR */
section[data-testid="stSidebar"] {

    background: white;
    border-right: 1px solid #e5e7eb;
    padding-top: 20px;
}

/* SIDEBAR TEXT */
section[data-testid="stSidebar"] * {

    color: #111827 !important;
    font-weight: 500;
}

/* TITLES */
h1, h2, h3 {

    color: #111827 !important;
    font-weight: 700 !important;
}

/* METRIC CARDS */
div[data-testid="metric-container"] {

    background: white;
    border-radius: 18px;
    padding: 20px;

    border: 1px solid #e5e7eb;

    box-shadow:
        0 4px 12px rgba(0,0,0,0.04);

    transition: 0.3s;
}

div[data-testid="metric-container"]:hover {

    transform: translateY(-4px);

    box-shadow:
        0 8px 20px rgba(0,0,0,0.08);
}

/* BUTTONS */
.stButton > button {

    width: 100%;

    border-radius: 12px;

    background: linear-gradient(
        90deg,
        #2563eb,
        #1d4ed8
    );

    color: white;

    border: none;

    font-weight: 600;

    padding: 12px;

    transition: 0.3s;
}

.stButton > button:hover {

    transform: scale(1.02);

    background: linear-gradient(
        90deg,
        #1d4ed8,
        #1e40af
    );
}

/* INPUTS */
.stTextInput input,
.stNumberInput input,
.stSelectbox div {

    border-radius: 12px !important;

    border: 1px solid #d1d5db !important;

    padding: 10px !important;
}

/* TABLES */
.stDataFrame {

    background: white;

    border-radius: 18px;

    border: 1px solid #e5e7eb;

    overflow: hidden;

    box-shadow:
        0 4px 10px rgba(0,0,0,0.04);
}

/* ALERTS */
.stSuccess,
.stInfo,
.stWarning,
.stError {

    border-radius: 14px;
}

/* TABS */
.stTabs [data-baseweb="tab-list"] {

    gap: 20px;
}

.stTabs [data-baseweb="tab"] {

    background: transparent;

    border-radius: 10px;

    padding: 10px 18px;

    font-weight: 600;
}

.stTabs [aria-selected="true"] {

    color: #2563eb !important;

    border-bottom: 3px solid #2563eb;
}

/* DIVIDER */
hr {

    margin-top: 25px;
    margin-bottom: 25px;

    border: none;

    height: 1px;

    background: #e5e7eb;
}

/* CHART CONTAINER */
.plot-container {

    background: white;

    padding: 20px;

    border-radius: 18px;

    border: 1px solid #e5e7eb;

    box-shadow:
        0 4px 10px rgba(0,0,0,0.04);
}

/* CUSTOM CARD */
.custom-card {

    background: white;

    padding: 20px;

    border-radius: 18px;

    border: 1px solid #e5e7eb;

    box-shadow:
        0 4px 12px rgba(0,0,0,0.04);
}

</style>
""", unsafe_allow_html=True)
# -------------------------
# REDIS
# -------------------------
# -------------------------
r = redis.Redis(host='localhost', port=6379, decode_responses=True)
# DEPARTMENT MASTER DATA
# -------------------------

departments = {
    "D01": "IT",
    "D02": "HR",
    "D03": "Finance",
    "D04": "Marketing",
    "D05": "Sales"
}

for dept_id, dept_name in departments.items():

    r.hset(f"department:{dept_id}", mapping={
        "dept_id": dept_id,
        "dept_name": dept_name
    })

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
    [
    "Dashboard",
    "Employees",
    "Upload CSV",
    "Analytics",
    "Logs",
    "Join Operations"
]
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
# -------------------------
# ➕ ADD EMPLOYEE
# -------------------------

st.subheader("➕ Add Employee")

col1, col2 = st.columns(2)

with col1:

    new_employee_id = st.text_input("Employee ID")

    new_name = st.text_input("Employee Name")

    new_department_id = st.text_input("Department ID")

    new_department = st.selectbox(
        "Department",
        ["IT", "HR", "Finance", "Marketing", "Sales"]
    )

    new_role = st.text_input("Role")

    new_projects = st.number_input(
        "Projects",
        0,
        50,
        1
    )

    new_tasks = st.number_input(
        "Tasks",
        0,
        100,
        1
    )

with col2:

    new_salary = st.number_input(
        "Salary",
        0,
        1000000,
        50000
    )

    new_bonus = st.number_input(
        "Bonus",
        0,
        100000,
        5000
    )

    new_commission = st.number_input(
        "Commission",
        0,
        100000,
        2000
    )

    new_score = st.number_input(
        "Score",
        0,
        100,
        50
    )

# -------------------------
# SAVE EMPLOYEE
# -------------------------
if st.button("Add Employee"):

    # SAVE TO REDIS
    r.hset(
        f"employee:{new_employee_id}",
        mapping={

            "employee_id": new_employee_id,
            "name": new_name,
            "department_id": new_department_id,
            "department": new_department,
            "role": new_role,
            "projects": new_projects,
            "tasks": new_tasks,
            "score": new_score,
            "salary": new_salary,
            "bonus": new_bonus,
            "commission": new_commission
        }
    )

    # SAVE TASKS
    r.set(
        f"tasks:emp:{new_employee_id}",
        new_tasks
    )

    # SAVE HISTORY
    r.rpush(
        f"history:{new_employee_id}",
        new_tasks
    )

    # SUCCESS MESSAGE
    st.success(
        f"✅ Employee {new_name} Added Successfully"
    )

    # RELOAD TABLE
    st.rerun()

# -------------------------
# ✏️ UPDATE EMPLOYEE
# -------------------------
st.markdown("### ✏️ Update Employee")

update_id = st.text_input("Employee ID to Update")

if st.button("Load Employee"):

    current = r.hgetall(f"employee:{update_id}")

    if current:

        st.session_state["current_emp"] = current

    else:

        st.error("Employee not found")

# -------------------------
# SHOW UPDATE FORM
# -------------------------
if "current_emp" in st.session_state:

    current = st.session_state["current_emp"]

    employee_name = st.text_input(
        "Employee Name",
        current.get("name", "")
    )

    department_id = st.text_input(
        "Department ID",
        current.get("department_id", "")
    )

    department = st.text_input(
        "Department",
        current.get("department", "")
    )

    role = st.text_input(
        "Role",
        current.get("role", "")
    )

    projects = st.number_input(
        "Projects",
        value=int(current.get("projects", 0))
    )

    tasks = st.number_input(
        "Tasks",
        value=int(current.get("tasks", 0))
    )

    salary = st.number_input(
        "Salary",
        value=int(current.get("salary", 0))
    )

    bonus = st.number_input(
        "Bonus",
        value=int(current.get("bonus", 0))
    )

    commission = st.number_input(
        "Commission",
        value=int(current.get("commission", 0))
    )

    score = st.number_input(
        "Score",
        value=float(current.get("score", 0))
    )

    # -------------------------
    # UPDATE BUTTON
    # -------------------------
    if st.button("Update Employee"):

        old_salary = current.get("salary", 0)

        old_score = current.get("score", 0)

        # UPDATE REDIS
        r.hset(
            f"employee:{update_id}",
            mapping={

                "employee_id": update_id,
                "name": employee_name,
                "department_id": department_id,
                "department": department,
                "role": role,
                "projects": projects,
                "tasks": tasks,
                "salary": salary,
                "bonus": bonus,
                "commission": commission,
                "score": score
            }
        )

        # SAVE LOGS
        log = {

    "time": str(datetime.now()),

    "old_salary": old_salary,
    "new_salary": salary,

    "old_score": old_score,
    "new_score": score,

    "old_tasks": current.get("tasks", 0),
    "new_tasks": tasks
}

        r.lpush(
            f"audit:{update_id}",
            str(log)
        )

        st.success("✅ Employee Updated Successfully")

        del st.session_state["current_emp"]

        st.rerun()

    # -------------------------
# 🗑 DELETE EMPLOYEE
# -------------------------
st.markdown("### 🗑 Delete Employee")

delete_id = st.text_input(
    "Enter Employee ID to Delete"
)

if st.button("Delete Employee"):

    employee_key = f"employee:{delete_id}"

    # CHECK IF EMPLOYEE EXISTS
    if r.exists(employee_key):

        # DELETE MAIN DATA
        r.delete(employee_key)

        # DELETE TASK DATA
        r.delete(f"tasks:emp:{delete_id}")

        # DELETE HISTORY
        r.delete(f"history:{delete_id}")

        # DELETE LOGS
        r.delete(f"audit:{delete_id}")

        st.success(
            f"✅ Employee {delete_id} deleted successfully"
        )

        st.rerun()

    else:

        st.error("❌ Employee ID not found")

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
# -------------------------
# -------------------------
# 📂 CSV UPLOAD PAGE
# -------------------------
elif page == "Upload CSV":

    st.markdown("## 📂 Upload Employee CSV")
    st.divider()

    # -------------------------
    # PRIMARY & FOREIGN KEY
    # -------------------------
    st.success("🔑 Primary Key: employee_id")
    st.info("🔗 Foreign Key: department_id")

    # -------------------------
    # REQUIRED CSV COLUMNS
    # -------------------------
    required_columns = [

        "employee_id",
        "name",
        "department_id",
        "department",
        "role",
        "tasks",
        "projects",
        "score",
        "salary",
        "bonus",
        "commission",
        "trend"
    ]

    # -------------------------
    # FILE UPLOADER
    # -------------------------
    uploaded_file = st.file_uploader(
        "Upload Employee CSV File",
        type=["csv"]
    )

    # -------------------------
    # PROCESS FILE
    # -------------------------
    if uploaded_file is not None:

        try:

            # READ CSV
            df_upload = pd.read_csv(uploaded_file)

            st.markdown("### 👀 Preview Data")
            st.dataframe(
                df_upload,
                use_container_width=True
            )

            st.divider()

            # -------------------------
            # CHECK MISSING COLUMNS
            # -------------------------
            missing_columns = [

                col for col in required_columns
                if col not in df_upload.columns
            ]

            if missing_columns:

                st.error(
                    f"❌ Missing Columns: {missing_columns}"
                )

            else:

                # -------------------------
                # REMOVE DUPLICATES
                # -------------------------
                df_upload = df_upload.drop_duplicates(
                    subset=["employee_id"],
                    keep="last"
                )

                st.success(
                    "✅ CSV Format Verified Successfully"
                )

                st.divider()

                # -------------------------
                # UPLOAD BUTTON
                # -------------------------
                if st.button("⬆ Upload To System"):

                    # LOOP THROUGH CSV
                    for _, row in df_upload.iterrows():

                        employee_id = str(row["employee_id"])

                        # SAVE EMPLOYEE DATA
                        r.hset(
                            f"employee:{employee_id}",
                            mapping={

                                "employee_id": employee_id,
                                "name": row["name"],
                                "department_id": row["department_id"],
                                "department": row["department"],
                                "role": row["role"],
                                "projects": int(row["projects"]),
                                "tasks": int(row["tasks"]),
                                "score": float(row["score"]),
                                "salary": int(row["salary"]),
                                "bonus": int(row["bonus"]),
                                "commission": int(row["commission"]),
                                "trend": row["trend"]
                            }
                        )

                        # SAVE TASKS
                        r.set(
                            f"tasks:emp:{employee_id}",
                            int(row["tasks"])
                        )

                        # SAVE HISTORY
                        r.rpush(
                            f"history:{employee_id}",
                            int(row["tasks"])
                        )

                    # SAVE CSV LOCALLY
                    df_upload.to_csv(
                        "uploaded_employee_data.csv",
                        index=False
                    )

                    # LOG ACTION
                    log_action(
                        "CSV Employee Data Uploaded"
                    )

                    st.success(
                        "🎉 Employee Data Uploaded Successfully!"
                    )

                    st.balloons()

                    st.markdown("### 📊 Uploaded Employee Data")

                    st.dataframe(
                        df_upload,
                        use_container_width=True
                    )

        except Exception as e:

            st.error(f"❌ Error: {e}")
# -------------------------
# 📊 ANALYTICS PAGE
# -------------------------
elif page == "Analytics":
    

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
# LOGS
# -------------------------
if page == "Logs":

  st.markdown("## 📋 Employee Logs")

emp_ids = [
        key.replace("employee:", "")
        for key in r.keys("employee:*")
    ]

if not emp_ids:

        st.warning("No employees found")

else:

        selected_emp = st.selectbox(
            "Select Employee",
            emp_ids
        )

        logs = r.lrange(
            f"audit:{selected_emp}",
            0,
            20
        )

        if logs:

            data = []

            for log in logs:

                record = eval(log)

                data.append({

                    "Time": record["time"],
                    "Old Score": record["old_score"],
                    "New Score": record["new_score"],
                    "Old Salary": record["old_salary"],
                    "New Salary": record["new_salary"]
                })

            df_logs = pd.DataFrame(data)

            st.dataframe(
                df_logs,
                use_container_width=True
            )

        else:

            st.info("No logs available")
 # -------------------------
# 📈 EMPLOYEE UPDATE HISTORY GRAPH
# -------------------------

st.markdown("## 📈 Employee Update History")

selected_emp = st.selectbox(
    "Select Employee",
    df["id"].unique(),
    key="history_graph"
)

# LOAD LOGS
logs = r.lrange(
    f"audit:{selected_emp}",
    0,
    20
)

if logs:

    history_data = []

    for i, log in enumerate(logs[::-1]):

        record = eval(log)

        history_data.append({

            "Update": f"Update {i+1}",

            "Old Salary": int(record["old_salary"]),
            "New Salary": int(record["new_salary"]),

           "Old Tasks": int(record.get("old_tasks", 0)),
           "New Tasks": int(record.get("new_tasks", 0)),

            "Old Score": float(record["old_score"]),
            "New Score": float(record["new_score"])
        })

    history_df = pd.DataFrame(history_data)

    # -------------------------
    # LINE GRAPH
    # -------------------------
    st.markdown("### 📊 Employee Update History Graph")

    st.line_chart(

        history_df.set_index("Update")[

            [
                "Old Salary",
                "New Salary",

                "Old Tasks",
                "New Tasks",

                "Old Score",
                "New Score"
            ]
        ]
    )

    st.divider()

    # -------------------------
    # HISTORY TABLE
    # -------------------------
    st.markdown("### 📋 Update History Details")

    st.dataframe(
        history_df,
        use_container_width=True
    )

else:

    st.warning("No update history found")
# -------------------------
# 🔗 JOIN OPERATIONS PAGE
# -------------------------
if page == "Join Operations":

    st.markdown("## 🔗 Employee & Department JOIN")
    st.divider()

    # -------------------------
    # LOAD EMPLOYEE DATA
    # -------------------------
    employee_data = []

    for key in r.keys("employee:*"):

        emp = r.hgetall(key)

        employee_data.append({

            "employee_id": emp.get("employee_id", ""),
            "name": emp.get("name", ""),
            "department_id": emp.get("department_id", ""),
            "role": emp.get("role", ""),
            "salary": int(emp.get("salary", 0)),
            "score": float(emp.get("score", 0))
        })

    employee_df = pd.DataFrame(employee_data)

    # -------------------------
    # DEPARTMENT TABLE
    # -------------------------
    department_data = [

        {
            "department_id": "D01",
            "department_name": "IT"
        },

        {
            "department_id": "D02",
            "department_name": "HR"
        },

        {
            "department_id": "D03",
            "department_name": "Finance"
        },

        {
            "department_id": "D04",
            "department_name": "Marketing"
        },

        {
            "department_id": "D05",
            "department_name": "Sales"
        }
    ]

    department_df = pd.DataFrame(
        department_data
    )

    # -------------------------
    # SHOW PRIMARY & FOREIGN KEY
    # -------------------------
    st.success(
        "🔑 Primary Key: employee_id"
    )

    st.info(
        "🔗 Foreign Key: department_id"
    )

    st.divider()

    # -------------------------
    # INNER JOIN
    # -------------------------
    joined_df = pd.merge(

        employee_df,
        department_df,

        on="department_id",

        how="inner"
    )

    # -------------------------
    # DISPLAY JOIN RESULT
    # -------------------------
    st.markdown(
        "### 📊 Employee Department JOIN Result"
    )

    st.dataframe(

        joined_df[

            [
                "employee_id",
                "name",
                "department_id",
                "department_name",
                "role",
                "salary",
                "score"
            ]
        ],

        use_container_width=True
    )

    st.divider()

    # -------------------------
    # JOIN GRAPH
    # -------------------------
    st.markdown(
        "### 📈 Department Wise Salary"
    )

    graph_df = joined_df.groupby(

        "department_name"

    )["salary"].mean().reset_index()

    st.bar_chart(

        graph_df.set_index(
            "department_name"
        )
    )

    st.divider()

    # -------------------------
    # SQL QUERY DISPLAY
    # -------------------------
    st.markdown(
        "### 💻 SQL JOIN Query"
    )

    st.code(

        '''
SELECT employee.name,
department.department_name

FROM employee

JOIN department

ON employee.department_id =
department.department_id;
        ''',

        language="sql"
    )
