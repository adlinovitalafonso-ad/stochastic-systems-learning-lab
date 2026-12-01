# Stochastic Systems Learning Lab v2

Adds compulsory student login fields (name, institutional email, roll no., section), activity logging, and a faculty analytics dashboard.

## Run locally

```bat
cd /d D:\MMAIO\StochasticLab
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Analytics storage
This version stores `student_profiles.csv` and `activity_log.csv` inside a local `data` folder. This is fine for local testing. For a deployed Streamlit Community Cloud classroom app, use persistent storage such as Google Sheets, Supabase, or PostgreSQL before relying on analytics long-term.

## Faculty access
Change `FACULTY_EMAILS` near the top of `app.py` to the email address(es) that should see the Faculty Analytics page.


## Faculty access code

The Faculty Analytics dashboard now requires both:
- an email listed in `FACULTY_EMAILS`, and
- the `FACULTY_ACCESS_CODE`.

Change the default code in `app.py` before deployment:

```python
FACULTY_ACCESS_CODE = "[faculty code]"
```

For a production deployment, store the code in Streamlit secrets rather than keeping it directly in the source code.


## Student access code

Students now pass through two stages:

1. Enter the shared Student Access Code.
2. Enter compulsory profile details:
   - Full Name
   - Institutional Email
   - Roll No.
   - Section
   - Analytics acknowledgement

Default student access code in this version:

```python
STUDENT_ACCESS_CODE = "[student code]"
```

Change this before deployment.

## Security note

If the GitHub repository is public, do **not** keep real student or faculty access codes directly in `app.py`, because anyone can read them in the source code.

For live deployment, use Streamlit Secrets, for example:

```toml
STUDENT_ACCESS_CODE = "your-secret-student-code"
FACULTY_ACCESS_CODE = "your-secret-faculty-code"
```

and in Python:

```python
STUDENT_ACCESS_CODE = st.secrets["STUDENT_ACCESS_CODE"]
FACULTY_ACCESS_CODE = st.secrets["FACULTY_ACCESS_CODE"]
```


## Secure access codes with Streamlit Secrets

The application no longer contains student or faculty access codes in `app.py`.

It reads:

```python
STUDENT_ACCESS_CODE = st.secrets["STUDENT_ACCESS_CODE"]
FACULTY_ACCESS_CODE = st.secrets["FACULTY_ACCESS_CODE"]
```

### Local use

Create this file on your computer:

```text
.streamlit/secrets.toml
```

Put your real values in it:

```toml
STUDENT_ACCESS_CODE = "your-student-code"
FACULTY_ACCESS_CODE = "your-faculty-code"
```

The repository `.gitignore` excludes `.streamlit/secrets.toml`, so the real codes should not be committed to GitHub.

### Streamlit Community Cloud

After deploying the GitHub repository:

1. Open the app in Streamlit Community Cloud.
2. Open the app settings.
3. Open **Secrets**.
4. Add:

```toml
STUDENT_ACCESS_CODE = "your-student-code"
FACULTY_ACCESS_CODE = "your-faculty-code"
```

5. Save the secrets and restart/redeploy the app if required.

### Important

- Do not put the real codes in `app.py`.
- Do not put the real codes in `README.md`.
- Do not commit `.streamlit/secrets.toml`.
- `secrets.toml.example` contains placeholders only and is safe to commit.
