
# 🛡️ E-Commerce Fraud Detection System

<p align="center">
  <strong>An intelligent hybrid fraud detection system using Python, Pandas, Prolog and Streamlit.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13-blue?logo=python" alt="Python"/>
  <img src="https://img.shields.io/badge/Prolog-SWI--Prolog-orange" alt="SWI-Prolog"/>
  <img src="https://img.shields.io/badge/Integration-Janus-green" alt="Janus"/>
  <img src="https://img.shields.io/badge/Dashboard-Streamlit-red?logo=streamlit" alt="Streamlit"/>
  <img src="https://img.shields.io/badge/Status-In%20Development-yellow" alt="Status"/>
</p>

---

## 📌 Project Overview

**E-Commerce Fraud Detection System** is an academic project designed to identify potentially fraudulent transactions in an e-commerce environment.

The system combines **Python-based data processing** with **Prolog-based rule reasoning** to analyze order characteristics, calculate fraud risk scores and identify suspicious transactions.

The objective is not only to detect potentially fraudulent orders but also to provide understandable explanations for each detection.

## 🎯 Objectives

- Analyze e-commerce transaction data.
- Identify suspicious patterns and abnormal behaviors.
- Implement rule-based fraud detection using Prolog.
- Calculate risk scores for suspicious transactions.
- Integrate Python and Prolog using Janus.
- Provide an interactive dashboard for visualizing detection results.

## 🔍 Fraud Categories

The project focuses on three main categories of fraud:

| Category | Description |
|---|---|
| 💰 Amount Anomalies | Detect unusually high or suspicious order amounts. |
| 🔄 Frequency Anomalies | Identify customers placing an unusually high number of orders within a short period. |
| ⚠️ Information Inconsistencies | Detect inconsistencies between billing, shipping and IP location information. |

## 🏗️ System Architecture

The system follows a hybrid architecture combining data processing and logical reasoning.

```text
             E-commerce Dataset
                     |
                     v
             Python + Pandas
              Data Processing
                     |
          +----------+----------+
          |          |          |
          v          v          v
       Amount    Frequency  Inconsistency
       Analysis   Analysis    Analysis
          |          |          |
          v          v          v
       Prolog     Prolog      Prolog
       Rules      Rules       Rules
          |          |          |
          +----------+----------+
                     |
                     v
              Janus Interface
             Python <-> Prolog
                     |
                     v
              Risk Score Engine
                     |
                     v
              Streamlit Dashboard
```

## 🛠️ Technologies

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Pandas | Data processing and analysis |
| SWI-Prolog | Logical reasoning and fraud detection rules |
| Janus | Communication between Python and Prolog |
| Streamlit | Interactive dashboard |
| Git & GitHub | Version control and collaboration |

## 📂 Project Structure

```text
Detection-Fraude-E-Commerce/
│
├── data/
│   └── orders.csv
│
├── frequency_detection/
│   ├── frequency.py
│   ├── frequency_rules.pl
│   └── test_frequency.py
│
├── amount_detection/
│   ├── amount.py
│   ├── amount_rules.pl
│   └── test_amount.py
│
├── inconsistency_detection/
│   ├── inconsistency.py
│   ├── inconsistency_rules.pl
│   └── test_inconsistency.py
│
├── integration/
│   ├── main.py
│   └── fraud_engine.py
│
├── dashboard/
│   └── app.py
│
├── tests/
│   └── test_integration.py
│
├── README.md
├── requirements.txt
└── .gitignore
```

## ⚙️ Installation and Setup

### 1. Prerequisites

Make sure you have installed:

- Python 3.13
- SWI-Prolog
- Git
- Visual Studio C++ Build Tools (if required for Janus installation)

### 2. Clone the repository

```bash
git clone https://github.com/YOUR-USERNAME/Detection-Fraude-E-Commerce.git
cd Detection-Fraude-E-Commerce
```

### 3. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Configure SWI-Prolog

Make sure SWI-Prolog is accessible from your terminal:

```bash
swipl --version
```

Configure the `SWI_HOME_DIR` environment variable if necessary.

## 🚀 Running the Application

Once the implementation is complete, launch the dashboard using:

```bash
streamlit run dashboard/app.py
```

## 🧪 Testing

Run the project tests using:

```bash
python -m pytest tests/
```

Individual detection modules can also be tested separately.

## 📊 Expected Results

The system is designed to provide:

- A list of analyzed e-commerce orders.
- Identification of suspicious transactions.
- Fraud risk scores.
- Detection explanations based on Prolog rules.
- Statistics and visualizations through the dashboard.

## 👥 Project Team

**Group 5**

This project is developed collaboratively by the members of Group 5.

## 🎓 Academic Context

This project is developed as part of an academic assignment to explore the integration of **data processing, artificial intelligence and logic programming** in an e-commerce fraud detection application.

## 📌 Project Status

🚧 **Currently under development.**

---

<p align="center">
  <strong>Group 5 — E-Commerce Fraud Detection System</strong>
  <br/>
  Built with Python, Prolog and Streamlit.
</p>
