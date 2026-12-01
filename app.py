import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from datetime import datetime
import re

st.set_page_config(page_title='Stochastic Systems Learning Lab', page_icon='📊', layout='wide')


# -----------------------------
# Student login + analytics
# -----------------------------
DATA_DIR = Path('data')
DATA_DIR.mkdir(exist_ok=True)
PROFILE_FILE = DATA_DIR / 'student_profiles.csv'
ACTIVITY_FILE = DATA_DIR / 'activity_log.csv'

PROFILE_COLUMNS = ['email','name','roll_no','section','first_login','last_login']
ACTIVITY_COLUMNS = ['timestamp','email','name','roll_no','section','model','scenario','action','details']
SECTION_OPTIONS = ['A','B','C']
FACULTY_EMAILS = {'adlinovitalafonso@gim.ac.in'}  # change if needed
ROLL_RE = re.compile(r'^[A-Za-z0-9/-]{3,30}$')


def _ensure_csv(path, columns):
    if not path.exists():
        pd.DataFrame(columns=columns).to_csv(path, index=False)


def _read_csv(path, columns):
    _ensure_csv(path, columns)
    try:
        return pd.read_csv(path, dtype=str).fillna('')
    except Exception:
        return pd.DataFrame(columns=columns)


def _now():
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def save_or_update_profile(student):
    df = _read_csv(PROFILE_FILE, PROFILE_COLUMNS)
    email = student['email'].lower()
    ts = _now()
    mask = df['email'].str.lower() == email
    if mask.any():
        idx = df.index[mask][0]
        df.loc[idx, ['name','roll_no','section','last_login']] = [
            student['name'], student['roll_no'], student['section'], ts
        ]
    else:
        row = {
            'email': email,
            'name': student['name'],
            'roll_no': student['roll_no'],
            'section': student['section'],
            'first_login': ts,
            'last_login': ts,
        }
        df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    df.to_csv(PROFILE_FILE, index=False)


def log_event(model, action, scenario='', details=''):
    if 'student' not in st.session_state:
        return
    s = st.session_state.student
    df = _read_csv(ACTIVITY_FILE, ACTIVITY_COLUMNS)
    row = {
        'timestamp': _now(),
        'email': s['email'],
        'name': s['name'],
        'roll_no': s['roll_no'],
        'section': s['section'],
        'model': model,
        'scenario': scenario,
        'action': action,
        'details': details,
    }
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    df.to_csv(ACTIVITY_FILE, index=False)


# Login gate. All four fields are compulsory.
if 'student' not in st.session_state:
    st.title('📊 Stochastic Systems Learning Lab')
    st.subheader('Student Login')
    st.write('Please enter your details. All fields are compulsory.')

    with st.form('student_login'):
        name = st.text_input('Full Name *')
        email = st.text_input('Institutional Email *')
        roll_no = st.text_input('Roll No. *')
        section = st.selectbox('Section *', ['Select section'] + SECTION_OPTIONS)
        consent = st.checkbox('I understand that my app usage will be recorded for classroom learning analytics.')
        submitted = st.form_submit_button('Enter Learning Lab')

    if submitted:
        errors = []
        email_n = email.strip().lower()
        roll_n = roll_no.strip().upper()
        if not name.strip():
            errors.append('Full Name is required.')
        if not email_n or '@' not in email_n or '.' not in email_n.split('@')[-1]:
            errors.append('Please enter a valid institutional email address.')
        if not roll_n:
            errors.append('Roll No. is required.')
        elif not ROLL_RE.match(roll_n):
            errors.append('Roll No. may contain only letters, numbers, / or -.')
        if section == 'Select section':
            errors.append('Section is required.')
        if not consent:
            errors.append('Please acknowledge the learning analytics notice.')

        profiles = _read_csv(PROFILE_FILE, PROFILE_COLUMNS)
        if roll_n and not profiles.empty:
            same_roll = profiles[profiles['roll_no'].str.upper() == roll_n]
            if not same_roll.empty and same_roll.iloc[0]['email'].lower() != email_n:
                errors.append('This Roll No. is already linked to another email address.')

        if errors:
            for e in errors:
                st.error(e)
        else:
            st.session_state.student = {
                'name': name.strip(),
                'email': email_n,
                'roll_no': roll_n,
                'section': section,
            }
            save_or_update_profile(st.session_state.student)
            log_event('System', 'Login', details='Entered learning lab')
            st.rerun()
    st.stop()

student = st.session_state.student
st.sidebar.success(
    f"{student['name']}\n\nRoll: {student['roll_no']}\n\nSection: {student['section']}"
)

is_faculty = student['email'].lower() in {e.lower() for e in FACULTY_EMAILS}
nav_options = ['Learning Lab'] + (['Faculty Analytics'] if is_faculty else [])
nav_page = st.sidebar.radio('Navigation', nav_options)

if st.sidebar.button('Logout'):
    log_event('System', 'Logout', details='Logged out')
    del st.session_state.student
    st.rerun()

if nav_page == 'Faculty Analytics':
    st.title('📈 Faculty Analytics Dashboard')
    profiles = _read_csv(PROFILE_FILE, PROFILE_COLUMNS)
    activity = _read_csv(ACTIVITY_FILE, ACTIVITY_COLUMNS)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric('Registered students', profiles['roll_no'].nunique() if not profiles.empty else 0)
    c2.metric('Recorded activities', len(activity))
    c3.metric('Sections represented', profiles['section'].nunique() if not profiles.empty else 0)
    model_activity = activity[activity['model'].isin(['DTMC','CTMC','Queueing'])] if not activity.empty else activity
    c4.metric('Models used', model_activity['model'].nunique() if not model_activity.empty else 0)

    if not profiles.empty:
        st.subheader('Students by Section')
        sec = profiles.groupby('section')['roll_no'].nunique().reset_index(name='Students')
        st.dataframe(sec, use_container_width=True)

    if not activity.empty:
        st.subheader('Model Usage')
        if not model_activity.empty:
            mc = model_activity.groupby('model').size().reset_index(name='Actions')
            st.bar_chart(mc.set_index('model'))

        st.subheader('Student Activity Summary')
        summary = activity.groupby(['roll_no','name','email','section'], as_index=False).agg(
            total_actions=('action','count'), last_active=('timestamp','max')
        )
        for m in ['DTMC','CTMC','Queueing']:
            counts = activity[activity['model'] == m].groupby('roll_no').size().rename(m)
            summary = summary.merge(counts, how='left', left_on='roll_no', right_index=True)
            summary[m] = summary[m].fillna(0).astype(int)
        summary = summary.sort_values(['section','roll_no'])
        st.dataframe(summary, use_container_width=True)

        st.subheader('Filter Activity Log')
        a,b,c = st.columns(3)
        with a:
            sec_filter = st.selectbox('Section filter', ['All'] + sorted([x for x in activity['section'].unique() if x]))
        with b:
            model_filter = st.selectbox('Model filter', ['All'] + sorted([x for x in activity['model'].unique() if x]))
        with c:
            roll_filter = st.text_input('Roll No. contains')

        filtered = activity.copy()
        if sec_filter != 'All':
            filtered = filtered[filtered['section'] == sec_filter]
        if model_filter != 'All':
            filtered = filtered[filtered['model'] == model_filter]
        if roll_filter.strip():
            filtered = filtered[filtered['roll_no'].str.contains(roll_filter.strip(), case=False, na=False)]

        st.dataframe(filtered, use_container_width=True)
        st.download_button('Download activity log', filtered.to_csv(index=False).encode('utf-8'), 'stochastic_lab_activity.csv', 'text/csv')
        st.download_button('Download student profiles', profiles.to_csv(index=False).encode('utf-8'), 'stochastic_lab_students.csv', 'text/csv')
    else:
        st.info('No activity recorded yet.')
    st.stop()

st.title('📊 Stochastic Systems Learning Lab')
st.caption('User-defined DTMC, CTMC, and M/M/1 queueing models for classroom exploration.')


def parse_states(text):
    return [s.strip() for s in text.split(',') if s.strip()]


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


mode = st.sidebar.radio('Choose model', ['DTMC', 'CTMC', 'Queueing (M/M/1)'])
st.sidebar.markdown('---')
st.sidebar.write('Start with the business story, then enter the model inputs.')

if mode == 'DTMC':
    st.header('Discrete-Time Markov Chain')
    st.write('Use when the system is observed at fixed periods: day, month, quarter, year, etc.')

    c1, c2 = st.columns([2, 1])
    with c1:
        scenario = st.text_input('Scenario name', 'Customer Retention')
        time_unit = st.text_input('Time unit', 'Month')
    with c2:
        n = st.number_input('Number of states', 2, 8, 3, 1)

    default_states = 'Active, At Risk, Churned' if n == 3 else ', '.join([f'State {i+1}' for i in range(n)])
    states = parse_states(st.text_input('State names', default_states))
    if len(states) != n:
        st.error(f'Enter exactly {n} state names.')
        st.stop()

    st.subheader('1. Initial distribution X₀')
    default_x = '0.7, 0.2, 0.1' if n == 3 else ', '.join([str(round(1/n, 4))] * n)
    try:
        X0 = np.array([float(x.strip()) for x in st.text_input('Initial probabilities', default_x).split(',')])
    except ValueError:
        st.error('Initial distribution must contain numbers.')
        st.stop()
    if len(X0) != n or not valid_prob_vector(X0):
        st.error('Initial distribution must have one value per state and sum to 1.')
        st.stop()
    st.dataframe(pd.DataFrame({'State': states, 'X₀': X0}), use_container_width=True)

    st.subheader('2. Transition matrix P')
    st.caption('Rows = current state; columns = next state; each row must sum to 1.')
    if n == 3:
        base = np.array([[0.75, 0.20, 0.05], [0.25, 0.60, 0.15], [0.10, 0.20, 0.70]])
    else:
        base = np.full((n, n), 1/n)
    P_df = st.data_editor(pd.DataFrame(base, index=states, columns=states), use_container_width=True, key=f'P_{n}')
    P = P_df.to_numpy(float)
    if not valid_P(P):
        st.error('All entries must be non-negative and every row must sum to 1.')
        st.stop()

    st.subheader('3. Explore future periods')
    c1, c2, c3 = st.columns(3)
    with c1:
        target = st.number_input('Period n', 0, 500, 5, 1)
    with c2:
        max_iter = st.number_input('Max periods for convergence', 10, 5000, 200, 10)
    with c3:
        tol = st.number_input('Convergence tolerance', 1e-8, 0.1, 0.0001, format='%.6f')

    Pn = np.linalg.matrix_power(P, int(target))
    Xn = X0 @ Pn
    l, r = st.columns(2)
    with l:
        st.write(f'X{int(target)} = X₀P^{int(target)}')
        st.dataframe(pd.DataFrame({'State': states, 'Value': np.round(Xn, 6)}), use_container_width=True)
    with r:
        st.write(f'P^{int(target)}')
        st.dataframe(pd.DataFrame(np.round(Pn, 6), index=states, columns=states), use_container_width=True)

    history = [X0.copy()]
    X = X0.copy()
    conv = None
    for t in range(1, int(max_iter) + 1):
        Xnew = X @ P
        history.append(Xnew.copy())
        if conv is None and np.max(np.abs(Xnew - X)) < tol:
            conv = t
        X = Xnew
    H = pd.DataFrame(history, columns=states)
    H.insert(0, 'Period', range(len(H)))

    st.subheader('4. Observe convergence')
    fig, ax = plt.subplots(figsize=(9, 4))
    for s in states:
        ax.plot(H['Period'], H[s], label=s)
    ax.set_xlabel('Period')
    ax.set_ylabel('Probability / proportion')
    ax.set_title(f'{scenario}: state evolution')
    ax.legend()
    ax.grid(alpha=0.25)
    st.pyplot(fig)
    if conv:
        st.success(f'Effective convergence detected at period {conv} using tolerance {tol}.')
    else:
        st.warning('No convergence detected within the selected horizon.')

    st.subheader('5. Steady-state distribution')
    pi = stationary_dtmc(P)
    st.dataframe(pd.DataFrame({'State': states, 'π': np.round(pi, 6), 'πP': np.round(pi @ P, 6)}), use_container_width=True)
    st.caption('At steady state, πP = π. Individual entities may still move; the overall proportions remain unchanged.')

    st.subheader('6. Track one state')
    pick = st.selectbox('State to track', states)
    fig2, ax2 = plt.subplots(figsize=(9, 3.5))
    ax2.plot(H['Period'], H[pick])
    ax2.set_xlabel('Period')
    ax2.set_ylabel(pick)
    ax2.set_title(f'{pick} over time')
    ax2.grid(alpha=0.25)
    st.pyplot(fig2)

    if st.button('Record DTMC analysis'):
        log_event('DTMC', 'Run analysis', scenario=scenario, details=f'period={target}; states={states}; time_unit={time_unit}')
        st.success('DTMC analysis recorded.')

elif mode == 'CTMC':
    st.header('Continuous-Time Markov Chain')
    st.write('Use when transitions can occur at any instant rather than only at fixed observation periods.')

    c1, c2 = st.columns([2, 1])
    with c1:
        scenario = st.text_input('Scenario name', 'Credit Risk Journey')
        time_unit = st.text_input('Rate time unit', 'Month')
    with c2:
        n = st.number_input('Number of states', 2, 8, 3, 1)

    default_states = 'Healthy, Watchlist, Default' if n == 3 else ', '.join([f'State {i+1}' for i in range(n)])
    states = parse_states(st.text_input('State names', default_states))
    if len(states) != n:
        st.error(f'Enter exactly {n} state names.')
        st.stop()

    st.subheader('1. Enter transition rates')
    st.caption('Enter off-diagonal rates only. Diagonal entries are generated automatically.')
    if n == 3:
        base = np.array([[0.0, 0.12, 0.03], [0.30, 0.0, 0.10], [0.20, 0.0, 0.0]])
    else:
        base = np.zeros((n, n))
    R_df = st.data_editor(pd.DataFrame(base, index=states, columns=states), use_container_width=True, key=f'R_{n}')
    R = R_df.to_numpy(float)
    if np.any(R < 0):
        st.error('Transition rates cannot be negative.')
        st.stop()

    Q = build_Q(R)
    st.subheader('2. Generator / rate matrix Q')
    st.dataframe(pd.DataFrame(np.round(Q, 6), index=states, columns=states), use_container_width=True)
    st.caption('Off-diagonal entries are transition rates. Diagonal = negative total exit rate, so each row of Q sums to 0.')

    st.subheader('3. Holding times and next-state probabilities')
    hold_rows = []
    embedded = np.zeros_like(Q)
    for i, s in enumerate(states):
        nu = -Q[i, i]
        mean_time = np.inf if nu == 0 else 1 / nu
        hold_rows.append({'State': s, f'Exit rate / {time_unit}': nu, f'Mean holding time ({time_unit}s)': mean_time})
        if nu > 0:
            for j in range(n):
                if i != j:
                    embedded[i, j] = Q[i, j] / nu
    st.dataframe(pd.DataFrame(hold_rows), use_container_width=True)
    st.write('Probability of next state, conditional on leaving the current state')
    st.dataframe(pd.DataFrame(np.round(embedded, 6), index=states, columns=states), use_container_width=True)

    st.subheader('4. Long-run distribution')
    pi = stationary_ctmc(Q)
    st.dataframe(pd.DataFrame({'State': states, 'π': np.round(pi, 6), 'πQ': np.round(pi @ Q, 10)}), use_container_width=True)
    st.caption('At CTMC steady state, πQ = 0 because Q represents instantaneous rates of change.')

    st.subheader('5. Simulate one event path')
    start = st.selectbox('Starting state', states)
    events = st.number_input('Number of transitions', 1, 100, 15, 1)
    if st.button('Simulate CTMC path'):
        log_event('CTMC', 'Simulate path', scenario=scenario, details=f'start={start}; events={events}; states={states}; time_unit={time_unit}')
        rng = np.random.default_rng()
        cur = states.index(start)
        t = 0.0
        records = [{'Event': 0, 'Time': t, 'State': states[cur]}]
        for k in range(1, int(events) + 1):
            nu = -Q[cur, cur]
            if nu <= 0:
                break
            t += rng.exponential(1 / nu)
            probs = embedded[cur]
            if probs.sum() <= 0:
                break
            cur = int(rng.choice(np.arange(n), p=probs))
            records.append({'Event': k, 'Time': t, 'State': states[cur]})
        S = pd.DataFrame(records)
        st.dataframe(S, use_container_width=True)
        fig, ax = plt.subplots(figsize=(9, 4))
        ys = [states.index(s) for s in S['State']]
        ax.step(S['Time'], ys, where='post')
        ax.set_yticks(range(len(states)))
        ax.set_yticklabels(states)
        ax.set_xlabel(time_unit)
        ax.set_ylabel('State')
        ax.set_title(f'{scenario}: simulated CTMC path')
        ax.grid(alpha=0.25)
        st.pyplot(fig)

else:
    st.header('Queueing Model: M/M/1')
    st.write('Use when entities arrive randomly and are served by one server.')

    c1, c2 = st.columns(2)
    with c1:
        entity = st.text_input('What is arriving?', 'Customers')
        server = st.text_input('Who/what serves them?', 'Service Agent')
    with c2:
        scenario = st.text_input('Scenario name', 'Service System')
        unit = st.text_input('Time unit', 'Hour')

    st.subheader('1. Rates')
    c1, c2 = st.columns(2)
    with c1:
        lam = st.number_input(f'Arrival rate λ ({entity.lower()} per {unit.lower()})', 0.001, value=8.0, step=0.1)
    with c2:
        mu = st.number_input(f'Service rate μ (served per {unit.lower()})', 0.001, value=10.0, step=0.1)

    rho = lam / mu
    st.metric('Utilization ρ = λ/μ', f'{rho:.4f}')
    if lam >= mu:
        st.error('Unstable queue: λ ≥ μ, so the queue does not settle into steady state.')
    else:
        L = lam / (mu - lam)
        Lq = lam**2 / (mu * (mu - lam))
        W = 1 / (mu - lam)
        Wq = lam / (mu * (mu - lam))
        st.subheader('2. Theoretical measures')
        st.dataframe(pd.DataFrame({
            'Measure': ['ρ', 'L', 'Lq', f'W ({unit}s)', f'Wq ({unit}s)'],
            'Value': [rho, L, Lq, W, Wq]
        }), use_container_width=True)
        st.write(f'The server is busy about {rho*100:.1f}% of the time.')

    st.subheader('3. Simulate arrivals and service')
    N = st.number_input(f'Number of {entity.lower()} to simulate', 10, 5000, 200, 10)
    if st.button('Run queue simulation'):
        log_event('Queueing', 'Run simulation', scenario=scenario, details=f'entity={entity}; server={server}; lambda={lam}; mu={mu}; n={N}')
        rng = np.random.default_rng()
        inter = rng.exponential(1 / lam, int(N))
        arrivals = np.cumsum(inter)
        service = rng.exponential(1 / mu, int(N))
        start = np.zeros(int(N))
        depart = np.zeros(int(N))
        for i in range(int(N)):
            start[i] = arrivals[i] if i == 0 else max(arrivals[i], depart[i-1])
            depart[i] = start[i] + service[i]
        wait = start - arrivals
        system = depart - arrivals
        D = pd.DataFrame({'Arrival': arrivals, 'Service Start': start, 'Departure': depart, 'Waiting Time': wait, 'Time in System': system})
        st.dataframe(D.head(50), use_container_width=True)
        c1, c2 = st.columns(2)
        with c1:
            st.metric('Simulated avg waiting time', f'{wait.mean():.4f} {unit.lower()}(s)')
        with c2:
            st.metric('Simulated avg time in system', f'{system.mean():.4f} {unit.lower()}(s)')
        fig, ax = plt.subplots(figsize=(9, 4))
        ax.plot(np.arange(1, len(wait)+1), wait)
        ax.set_xlabel(entity)
        ax.set_ylabel(f'Waiting time ({unit})')
        ax.set_title('Observed waiting times')
        ax.grid(alpha=0.25)
        st.pyplot(fig)

st.markdown('---')
st.caption('Learning flow: business story → states → transitions/rates → future behaviour → long-run behaviour → managerial interpretation.')
