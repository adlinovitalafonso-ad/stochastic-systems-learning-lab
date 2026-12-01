# Stochastic Systems Learning Lab

An interactive Streamlit application developed to help students understand stochastic systems through hands-on exploration of:

- Discrete-Time Markov Chains (DTMC)
- Continuous-Time Markov Chains (CTMC)
- Queueing Theory using the M/M/1 model

The application is designed for classroom use in Mathematical Modelling for AI and Optimization, particularly for students of Business Analytics.

## Purpose

Stochastic-process concepts can often appear abstract when studied only through equations and transition matrices. This application allows students to define their own business scenarios and observe how stochastic models behave over time.

The learning flow is:

**Business Scenario → States → Transitions / Rates → System Evolution → Long-Run Behaviour → Managerial Interpretation**

## Features

### Discrete-Time Markov Chain

Students can define their own scenario, specify state names, enter an initial state distribution, define the transition matrix, calculate future state distributions, examine `P^n`, observe convergence over successive periods, calculate the steady-state distribution, and track the behaviour of an individual state over time.

The DTMC model uses the row-stochastic convention:

`X_(n+1) = X_n P`

and the steady-state condition:

`πP = π`

### Continuous-Time Markov Chain

Students can define their own CTMC scenario, specify states, enter transition rates, automatically construct the generator matrix `Q`, examine exit rates, calculate mean holding times, view next-state probabilities conditional on leaving a state, calculate the long-run distribution, and simulate an event path in continuous time.

The steady-state condition is:

`πQ = 0`

The event-path simulation helps students observe that transitions in a CTMC may occur at irregular points in continuous time.

### Queueing Theory

The application includes an M/M/1 queueing model.

Students can define what is arriving, what provides the service, the arrival rate `λ`, and the service rate `μ`.

The application calculates utilization, average number in the system, average number waiting, average time in the system, and average waiting time.

Students can also simulate arrivals and service and compare simulated behaviour with theoretical queueing measures.

## User-Defined Scenarios

The application is not restricted to a particular example.

Students can explore scenarios such as customer retention and churn, credit-risk migration, employee movement, subscription behaviour, inventory states, healthcare states, website or customer journeys, loan-processing queues, customer-service systems, and API or server requests.

This allows the same mathematical models to be connected to different business and analytics applications.

## Student Information

Before using the learning lab, students provide:

- Name
- Institutional email
- Roll number
- Section

This enables classroom usage to be associated with individual students.

## Learning Analytics

The application records relevant learning interactions such as:

- Model used
- Scenario selected
- Analysis or simulation performed
- Date and time of activity
- Student roll number
- Section

A faculty analytics dashboard provides an overview of student engagement, including:

- Number of students using the application
- Usage by section
- Usage of DTMC, CTMC, and Queueing modules
- Individual student activity
- Last activity
- Downloadable activity data

## Technology

The application is developed using:

- Python
- Streamlit
- NumPy
- Pandas
- Matplotlib

## Running the Application Locally

Install the required packages:

```bash
python -m pip install -r requirements.txt
```

Run the application:

```bash
python -m streamlit run app.py
```

The application will open in a web browser.

## Files

```text
app.py
requirements.txt
README.md
```

## Educational Objective

The application is intended to move students beyond merely solving stochastic-model equations.

The objective is to help them understand what the states represent, how transitions occur, how systems evolve over time, why long-run behaviour is useful, and how stochastic models can support business and analytics decisions.
