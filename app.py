import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from datetime import datetime
import re

st.set_page_config(page_title="Stochastic Systems Learning Lab", page_icon="📊", layout="wide")
APP_TITLE = "Stochastic Systems Learning Lab"

try:
    STUDENT_ACCESS_CODE = st.secrets["STUDENT_ACCESS_CODE"]
    FACULTY_ACCESS_CODE = st.secrets["FACULTY_ACCESS_CODE"]
except KeyError:
    st.error("Access settings are not configured. Add STUDENT_ACCESS_CODE and FACULTY_ACCESS_CODE in Streamlit Secrets.")
    st.stop()

FACULTY_EMAILS = {"adlinovitalafonso@gim.ac.in"}
SECTION_OPTIONS = ["A", "B", "C"]

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
PROFILE_FILE = DATA_DIR / "student_profiles.csv"
ACTIVITY_FILE = DATA_DIR / "activity_log.csv"

PROFILE_COLUMNS = ["email","name","roll_no","section","first_login","last_login"]
ACTIVITY_COLUMNS = ["timestamp","email","name","roll_no","section","model","scenario","action","details"]
ROLL_RE = re.compile(r"^[A-Za-z0-9/-]{3,30}$")

def ensure_csv(path, columns):
    if not path.exists():
        pd.DataFrame(columns=columns).to_csv(path, index=False)

def read_profiles():
    ensure_csv(PROFILE_FILE, PROFILE_COLUMNS)
    return pd.read_csv(PROFILE_FILE, dtype=str).fillna("")

def read_activity():
    ensure_csv(ACTIVITY_FILE, ACTIVITY_COLUMNS)
    return pd.read_csv(ACTIVITY_FILE, dtype=str).fillna("")

def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def save_or_update_profile(student):
    df = read_profiles()
    email = student["email"].lower()
    ts = now_str()
    mask = df["email"].str.lower() == email
    if mask.any():
        idx = df.index[mask][0]
        df.loc[idx, ["name","roll_no","section","last_login"]] = [student["name"], student["roll_no"], student["section"], ts]
    else:
        df = pd.concat([df, pd.DataFrame([{
            "email": email,
            "name": student["name"],
            "roll_no": student["roll_no"],
            "section": student["section"],
            "first_login": ts,
            "last_login": ts
        }])], ignore_index=True)
    df.to_csv(PROFILE_FILE, index=False)

def log_event(model, action, scenario="", details=""):
    if "student" not in st.session_state:
        return
    s = st.session_state.student
    df = read_activity()
    df = pd.concat([df, pd.DataFrame([{
        "timestamp": now_str(),
        "email": s["email"],
        "name": s["name"],
        "roll_no": s["roll_no"],
        "section": s["section"],
        "model": model,
        "scenario": scenario,
        "action": action,
        "details": details
    }])], ignore_index=True)
    df.to_csv(ACTIVITY_FILE, index=False)

def parse_states(text):
    return [s.strip() for s in text.split(",") if s.strip()]

def valid_prob_vector(x):
    return np.all(x >= 0) and np.isclose(x.sum(), 1.0, atol=1e-6)

def valid_P(P):
    return np.all(P >= 0) and np.allclose(P.sum(axis=1), 1.0, atol=1e-6)

def stationary_dtmc(P):
    n = P.shape[0]
    A = np.vstack([P.T - np.eye(n), np.ones(n)])
    b = np.r_[np.zeros(n), 1.0]
    pi, *_ = np.linalg.lstsq(A, b, rcond=None)
    pi[np.abs(pi) < 1e-12] = 0
    return pi / pi.sum()

def build_Q(R):
    Q = R.copy().astype(float)
    np.fill_diagonal(Q, 0.0)
    for i in range(Q.shape[0]):
        Q[i, i] = -Q[i].sum()
    return Q

def stationary_ctmc(Q):
    n = Q.shape[0]
    A = np.vstack([Q.T, np.ones(n)])
    b = np.r_[np.zeros(n), 1.0]
    pi, *_ = np.linalg.lstsq(A, b, rcond=None)
    pi[np.abs(pi) < 1e-12] = 0
    return pi / pi.sum()

# Student access gate
if not st.session_state.get("student_access_ok", False):
    st.title(f"📊 {APP_TITLE}")
    st.subheader("Student Access")
    code = st.text_input("Enter Student Access Code", type="password")
    if st.button("Continue"):
        if code == STUDENT_ACCESS_CODE:
            st.session_state.student_access_ok = True
            st.rerun()
        else:
            st.error("Incorrect access code.")
    st.stop()

# Student login
if "student" not in st.session_state:
    st.title(f"📊 {APP_TITLE}")
    st.subheader("Student Login")
    st.write("Please enter your details. All fields are compulsory.")
    with st.form("student_login"):
        name = st.text_input("Full Name *")
        email = st.text_input("Institutional Email *")
        roll_no = st.text_input("Roll No. *")
        section = st.selectbox("Section *", ["Select section"] + SECTION_OPTIONS)
        consent = st.checkbox("I understand that my app usage will be recorded for classroom learning analytics.")
        submitted = st.form_submit_button("Enter Learning Lab")
    if submitted:
        errors = []
        email_n = email.strip().lower()
        roll_n = roll_no.strip().upper()
        if not name.strip():
            errors.append("Full Name is required.")
        if not email_n or "@" not in email_n or "." not in email_n.split("@")[-1]:
            errors.append("Please enter a valid institutional email address.")
        if not roll_n:
            errors.append("Roll No. is required.")
        elif not ROLL_RE.match(roll_n):
            errors.append("Roll No. may contain only letters, numbers, / or -.")
        if section == "Select section":
            errors.append("Section is required.")
        if not consent:
            errors.append("Please acknowledge the learning analytics notice.")
        profiles = read_profiles()
        if roll_n and not profiles.empty:
            same_roll = profiles[profiles["roll_no"].str.upper() == roll_n]
            if not same_roll.empty and same_roll.iloc[0]["email"].lower() != email_n:
                errors.append("This Roll No. is already linked to another email address.")
        if errors:
            for e in errors:
                st.error(e)
        else:
            st.session_state.student = {"name": name.strip(), "email": email_n, "roll_no": roll_n, "section": section}
            save_or_update_profile(st.session_state.student)
            log_event("System", "Login", details="Entered learning lab")
            st.rerun()
    st.stop()

student = st.session_state.student
st.sidebar.success(f"{student['name']}\n\nRoll: {student['roll_no']}\n\nSection: {student['section']}")

is_faculty = student["email"].lower() in {e.lower() for e in FACULTY_EMAILS}
nav_options = ["Learning Lab"] + (["Faculty Analytics"] if is_faculty else [])
nav_page = st.sidebar.radio("Navigation", nav_options)

if st.sidebar.button("Logout"):
    log_event("System", "Logout", details="Logged out")
    st.session_state.pop("student", None)
    st.session_state.student_access_ok = False
    st.session_state.faculty_access_ok = False
    st.rerun()

# Faculty analytics
if nav_page == "Faculty Analytics":
    st.title("📈 Faculty Analytics Dashboard")
    if not st.session_state.get("faculty_access_ok", False):
        st.subheader("Faculty Access")
        fcode = st.text_input("Enter Faculty Access Code", type="password")
        if st.button("Open Analytics"):
            if fcode == FACULTY_ACCESS_CODE:
                st.session_state.faculty_access_ok = True
                st.rerun()
            else:
                st.error("Incorrect faculty access code.")
        st.stop()

    profiles = read_profiles()
    activity = read_activity()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Registered students", profiles["roll_no"].nunique() if not profiles.empty else 0)
    c2.metric("Recorded activities", len(activity))
    c3.metric("Sections represented", profiles["section"].nunique() if not profiles.empty else 0)
    model_activity = activity[activity["model"].isin(["DTMC","CTMC","Queueing"])] if not activity.empty else activity
    c4.metric("Models used", model_activity["model"].nunique() if not model_activity.empty else 0)

    if not profiles.empty:
        st.subheader("Students by Section")
        sec = profiles.groupby("section")["roll_no"].nunique().reset_index(name="Students")
        st.dataframe(sec, use_container_width=True)

    if not activity.empty:
        st.subheader("Model Usage")
        if not model_activity.empty:
            mc = model_activity.groupby("model").size().reset_index(name="Actions")
            st.bar_chart(mc.set_index("model"))

        st.subheader("Student Activity Summary")
        summary = activity.groupby(["roll_no","name","email","section"], as_index=False).agg(
            total_actions=("action","count"),
            last_active=("timestamp","max")
        )
        for m in ["DTMC","CTMC","Queueing"]:
            counts = activity[activity["model"] == m].groupby("roll_no").size().rename(m)
            summary = summary.merge(counts, how="left", left_on="roll_no", right_index=True)
            summary[m] = summary[m].fillna(0).astype(int)
        summary = summary.sort_values(["section","roll_no"])
        st.dataframe(summary, use_container_width=True)

        st.subheader("Filter Activity Log")
        a,b,c = st.columns(3)
        with a:
            sec_filter = st.selectbox("Section filter", ["All"] + sorted([x for x in activity["section"].unique() if x]))
        with b:
            model_filter = st.selectbox("Model filter", ["All"] + sorted([x for x in activity["model"].unique() if x]))
        with c:
            roll_filter = st.text_input("Roll No. contains")
        filtered = activity.copy()
        if sec_filter != "All":
            filtered = filtered[filtered["section"] == sec_filter]
        if model_filter != "All":
            filtered = filtered[filtered["model"] == model_filter]
        if roll_filter.strip():
            filtered = filtered[filtered["roll_no"].str.contains(roll_filter.strip(), case=False, na=False)]
        st.dataframe(filtered, use_container_width=True)
        st.download_button("Download activity log", filtered.to_csv(index=False).encode("utf-8"), "stochastic_lab_activity.csv", "text/csv")
        st.download_button("Download student profiles", profiles.to_csv(index=False).encode("utf-8"), "stochastic_lab_students.csv", "text/csv")
    else:
        st.info("No activity recorded yet.")
    st.stop()

# Learning lab
st.title(f"📊 {APP_TITLE}")
st.caption("User-defined DTMC, CTMC, and M/M/1 queueing models for classroom exploration.")
mode = st.sidebar.radio("Choose model", ["DTMC", "CTMC", "Queueing (M/M/1)"])

if mode == "DTMC":
    st.header("Discrete-Time Markov Chain")
    st.write("Use when the system is observed at fixed periods.")
    scenario = st.text_input("Scenario name", "Customer Retention")
    time_unit = st.text_input("Time unit", "Month")
    n = st.number_input("Number of states", 2, 8, 3, 1)
    default_states = "Active, At Risk, Churned" if n == 3 else ", ".join([f"State {i+1}" for i in range(n)])
    states = parse_states(st.text_input("State names", default_states))
    if len(states) != n:
        st.error(f"Enter exactly {n} state names.")
        st.stop()
    default_x = "0.7, 0.2, 0.1" if n == 3 else ", ".join([str(round(1/n, 4))] * n)
    X0 = np.array([float(x.strip()) for x in st.text_input("Initial probabilities", default_x).split(",")])
    if len(X0) != n or not valid_prob_vector(X0):
        st.error("Initial distribution must have one value per state and sum to 1.")
        st.stop()
    if n == 3:
        base = np.array([[0.75,0.20,0.05],[0.25,0.60,0.15],[0.10,0.20,0.70]])
    else:
        base = np.full((n,n), 1/n)
    P_df = st.data_editor(pd.DataFrame(base, index=states, columns=states), use_container_width=True, key=f"P_{n}")
    P = P_df.to_numpy(float)
    if not valid_P(P):
        st.error("All entries must be non-negative and every row must sum to 1.")
        st.stop()
    target = st.number_input("Period n", 0, 500, 5, 1)
    Pn = np.linalg.matrix_power(P, int(target))
    Xn = X0 @ Pn
    st.dataframe(pd.DataFrame({"State": states, "Value": np.round(Xn,6)}), use_container_width=True)
    pi = stationary_dtmc(P)
    st.dataframe(pd.DataFrame({"State": states, "π": np.round(pi,6), "πP": np.round(pi@P,6)}), use_container_width=True)
    if st.button("Record DTMC analysis"):
        log_event("DTMC","Run analysis",scenario=scenario,details=f"period={target}; states={states}; time_unit={time_unit}")
        st.success("DTMC analysis recorded.")

elif mode == "CTMC":
    st.header("Continuous-Time Markov Chain")
    scenario = st.text_input("Scenario name", "Credit Risk Journey")
    time_unit = st.text_input("Rate time unit", "Month")
    n = st.number_input("Number of states", 2, 8, 3, 1)
    default_states = "Healthy, Watchlist, Default" if n == 3 else ", ".join([f"State {i+1}" for i in range(n)])
    states = parse_states(st.text_input("State names", default_states))
    if len(states) != n:
        st.error(f"Enter exactly {n} state names.")
        st.stop()
    base = np.array([[0.0,0.12,0.03],[0.30,0.0,0.10],[0.20,0.0,0.0]]) if n == 3 else np.zeros((n,n))
    R_df = st.data_editor(pd.DataFrame(base, index=states, columns=states), use_container_width=True, key=f"R_{n}")
    R = R_df.to_numpy(float)
    if np.any(R < 0):
        st.error("Transition rates cannot be negative.")
        st.stop()
    Q = build_Q(R)
    st.dataframe(pd.DataFrame(np.round(Q,6), index=states, columns=states), use_container_width=True)
    pi = stationary_ctmc(Q)
    st.dataframe(pd.DataFrame({"State": states, "π": np.round(pi,6), "πQ": np.round(pi@Q,10)}), use_container_width=True)
    start = st.selectbox("Starting state", states)
    events = st.number_input("Number of transitions", 1, 100, 15, 1)
    if st.button("Simulate CTMC path"):
        log_event("CTMC","Simulate path",scenario=scenario,details=f"start={start}; events={events}; states={states}; time_unit={time_unit}")
        st.success("CTMC simulation recorded.")

else:
    st.header("Queueing Model: M/M/1")
    entity = st.text_input("What is arriving?", "Customers")
    server = st.text_input("Who/what serves them?", "Service Agent")
    scenario = st.text_input("Scenario name", "Service System")
    unit = st.text_input("Time unit", "Hour")
    lam = st.number_input(f"Arrival rate λ ({entity.lower()} per {unit.lower()})", 0.001, value=8.0, step=0.1)
    mu = st.number_input(f"Service rate μ (served per {unit.lower()})", 0.001, value=10.0, step=0.1)
    rho = lam/mu
    st.metric("Utilization ρ = λ/μ", f"{rho:.4f}")
    if lam >= mu:
        st.error("Unstable queue: λ ≥ μ.")
    else:
        L = lam/(mu-lam)
        Lq = lam**2/(mu*(mu-lam))
        W = 1/(mu-lam)
        Wq = lam/(mu*(mu-lam))
        st.dataframe(pd.DataFrame({"Measure":["ρ","L","Lq",f"W ({unit}s)",f"Wq ({unit}s)"],"Value":[rho,L,Lq,W,Wq]}), use_container_width=True)
    N = st.number_input(f"Number of {entity.lower()} to simulate", 10, 5000, 200, 10)

    if st.button("Run queue simulation"):
        log_event(
            "Queueing",
            "Run simulation",
            scenario=scenario,
            details=f"entity={entity}; server={server}; lambda={lam}; mu={mu}; n={N}"
        )

        rng = np.random.default_rng()
        interarrival_times = rng.exponential(1 / lam, int(N))
        arrival_times = np.cumsum(interarrival_times)
        service_times = rng.exponential(1 / mu, int(N))

        service_start_times = np.zeros(int(N))
        departure_times = np.zeros(int(N))

        for i in range(int(N)):
            if i == 0:
                service_start_times[i] = arrival_times[i]
            else:
                service_start_times[i] = max(arrival_times[i], departure_times[i - 1])
            departure_times[i] = service_start_times[i] + service_times[i]

        waiting_times = service_start_times - arrival_times
        time_in_system = departure_times - arrival_times

        sim_df = pd.DataFrame({
            "Customer": np.arange(1, int(N) + 1),
            "Inter-arrival Time": interarrival_times,
            "Arrival Time": arrival_times,
            "Service Time": service_times,
            "Service Start": service_start_times,
            "Departure Time": departure_times,
            "Waiting Time": waiting_times,
            "Time in System": time_in_system
        })

        st.success("Queue simulation completed and recorded.")
        st.subheader("Simulation Results")
        st.dataframe(sim_df.head(50), use_container_width=True)

        c1, c2, c3 = st.columns(3)
        with c1:
            st.metric("Simulated average waiting time", f"{waiting_times.mean():.4f} {unit.lower()}(s)")
        with c2:
            st.metric("Simulated average time in system", f"{time_in_system.mean():.4f} {unit.lower()}(s)")
        with c3:
            st.metric("Maximum observed waiting time", f"{waiting_times.max():.4f} {unit.lower()}(s)")

        if lam < mu:
            st.subheader("Theory vs Simulation")
            compare_df = pd.DataFrame({
                "Measure": ["Average waiting time Wq", "Average time in system W"],
                "Theoretical": [Wq, W],
                "Simulated": [waiting_times.mean(), time_in_system.mean()]
            })
            st.dataframe(compare_df, use_container_width=True)

        st.subheader("Observed Waiting Times")
        fig, ax = plt.subplots(figsize=(9, 4))
        ax.plot(np.arange(1, len(waiting_times) + 1), waiting_times)
        ax.set_xlabel(entity)
        ax.set_ylabel(f"Waiting time ({unit})")
        ax.set_title(f"{scenario}: Waiting Time by {entity.rstrip('s')}")
        ax.grid(alpha=0.25)
        st.pyplot(fig)
