# 🚌 Campus Shuttle Analytics & Intelligence Platform

<p align="center">
  <b>Where, and at what time, should a campus add a shuttle departure?</b><br>
  Transportation analytics, delay monitoring and AI-assisted decision support, built on Hadoop, MongoDB and Redis.
</p>

<p align="center">
  <a href="https://navettes-du-campus-aya.streamlit.app"><img src="https://img.shields.io/badge/🚀_LIVE_DEMO-Launch_Application-4F46E5?style=for-the-badge" alt="Launch the live application"></a>
</p>

<p align="center">
  <a href="https://github.com/Aya04LA/efm-navettes-aya/actions/workflows/ci.yml"><img src="https://github.com/Aya04LA/efm-navettes-aya/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status"></a>
  <a href="https://github.com/Aya04LA/efm-navettes-aya/actions/workflows/cd.yml"><img src="https://github.com/Aya04LA/efm-navettes-aya/actions/workflows/cd.yml/badge.svg" alt="CD status"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Hadoop-66CCFF?style=for-the-badge&logo=apachehadoop&logoColor=black" alt="Hadoop">
  <img src="https://img.shields.io/badge/MongoDB-47A248?style=for-the-badge&logo=mongodb&logoColor=white" alt="MongoDB">
  <img src="https://img.shields.io/badge/Redis-DC382D?style=for-the-badge&logo=redis&logoColor=white" alt="Redis">
  <img src="https://img.shields.io/badge/scikit--learn-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white" alt="scikit-learn">
  <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit">
</p>

<p align="center">
  <a href="docs/GUIDE.fr.md">🇫🇷 Guide complet en français</a> · <a href="docs/preuves/README.md">Execution evidence</a> · <a href="https://github.com/K40ut4r/efm-navettes-kaoutar">Kaoutar Mezouahi's repository</a>
</p>

---

## 📸 Application Preview

<p align="center">
  <a href="https://navettes-du-campus-aya.streamlit.app"><img src="docs/assets/dashboard.png" width="100%" alt="Overview page: key indicators and daily delay rate"></a>
</p>

| Buses in motion | Decision support |
|---|---|
| ![Map replaying a real day: each bus moves along its line, coloured by its delay](docs/assets/buses.gif) | ![Recommendation: line 28 between 17:00 and 18:00](docs/assets/decision.png) |
| **Time slots** | **Prediction center** |
| ![Delay rate by line and hour](docs/assets/time-slots.png) | ![Risk of delay for a chosen bus, according to both models](docs/assets/prediction.png) |

## 🎯 Project Overview

A late shuttle makes students miss the start of a class. An extra departure costs a vehicle and a driver, so the campus has to choose the right line and the right hour.

This project processes one month of real bus data, measures the delays of every line and hour, predicts the risk of delay and recommends one departure to reinforce. A trip is **late** when it reaches its last stop at least 10 minutes behind schedule.

> **Result:** try one more departure on **line 28 between 17:00 and 18:00**. In April 2024, 175 of its 293 trips were late (59.7%), against 14.4% for the whole network.

The campus has no published data, so the project uses the buses of Boston: [MBTA Bus Arrival Departure Times 2024](https://gis.data.mass.gov/datasets/96c77138c3144906bce93d0257531b6a/about) (CC0 licence). The figures describe Boston; the method can be reused with campus schedules. The analysis shows where delays occur, not that an extra departure will reduce them: the recommendation is a trial to measure.

## ✨ Main Modules

| Module | What it does |
|---|---|
| 📊 **Overview** | Key indicators, daily trend and the lines with the most delays |
| 🗺️ **Network Map** | A real day of April 2024 replayed with moving buses, or the month's delays by line and stop |
| 🕒 **Time Slots** | Delay rate by line and departure hour |
| 🤖 **Prediction Center** | Risk of delay for the bus you choose, then the comparison of the two models |
| 💡 **Decision Support** | Recommended departure, with the reasons and the limits |
| 🗄️ **Data & Services** | Hadoop, MongoDB and Redis outputs, and who did what |

The interface is in French.

**How the buses move.** The departure and arrival times of each bus are measured. Between them, the position is estimated: the bus follows the official route at constant speed. It is a replay of Boston buses, not a live feed.

## 📈 Key Dashboard Indicators

| Measured trips | Late trips | Delay rate | Average delay | Lines |
|:---:|:---:|:---:|:---:|:---:|
| **282,301** | **40,589** | **14.4%** | **3.4 min** | **151** |

## 🏗️ Architecture

```mermaid
flowchart TD
    A[("MBTA data<br/>2,229,612 rows")] --> B["1 · Cleaning"] --> C["2 · One row per trip<br/>282,301 trips"]
    C --> D[("7 · HDFS")]
    C --> W["5 · WordCount"]
    D --> E["6 · Hadoop Streaming<br/>line and hour"]
    E --> F[("8 · MongoDB<br/>2,601 time slots")]
    F --> G[("9 · Redis<br/>60 s cache")]
    G --> H["10 · Dashboard"]
    C --> I["3 · Features"]
    I --> V["4 · Delay analysis"]
    I --> J["11 · Random forest"] --> F
    I --> K["11 · Gradient boosting"] --> F
    classDef kaoutar fill:#4F46E5,stroke:#312E81,color:#ffffff
    classDef aya fill:#DB2777,stroke:#831843,color:#ffffff
    classDef both fill:#334155,stroke:#0F172A,color:#ffffff
    class B,C,D,W,F,J kaoutar
    class I,V,E,G,K aya
    class A,H both
```

🟪 Kaoutar · 🩷 Aya · ⬛ shared

Hadoop, MongoDB and Redis run in the project's virtual machine. The online application reads the results they produced, saved in [`plateforme/ressources`](plateforme/ressources), so it stays available without the machine.

## 🤖 Machine Learning Results

Will this trip arrive at least 10 minutes late? Both models use only information known before departure. They were tested on 77,351 trips from 23 to 30 April that they had never seen.

| Model | Author | Precision | Recall | F1 | PR-AUC |
|---|---|:---:|:---:|:---:|:---:|
| Gradient boosting | Aya | 0.414 | **0.491** | **0.449** | **0.438** |
| Random forest | Kaoutar | **0.424** | 0.443 | 0.434 | 0.430 |
| Baseline: past delay rate of the time slot | Kaoutar | 0.387 | 0.439 | 0.411 | 0.385 |

Both models beat the baseline, by a moderate margin.

## ✅ Requirements and Evidence

| Requirement | Verified result | Evidence |
|---|---|---|
| **F1** Clean the raw data | Every removed row is counted under one reason | [report](https://github.com/K40ut4r/efm-navettes-kaoutar/blob/main/docs/preuves/rapport_nettoyage.json) |
| **F2** One row per trip | 282,301 trips, no duplicate | [notebook](https://github.com/K40ut4r/efm-navettes-kaoutar/blob/main/notebooks/nettoyage_transformation.ipynb) |
| **F3** Count trips and delays | 282,301 pairs emitted, 282,301 trips counted | [job log](docs/preuves/log_creneaux.txt) |
| **F4** One document per time slot | 2,601 documents for 2,601 Hadoop lines | [MongoDB output](https://github.com/K40ut4r/efm-navettes-kaoutar/blob/main/docs/preuves/mongodb.txt) |
| **F5** Search with an index | 23 documents examined instead of 2,601 | [query plans](https://github.com/K40ut4r/efm-navettes-kaoutar/blob/main/docs/preuves/mongodb.txt) |
| **F6** Speed up repeated reads | First read from MongoDB, second from Redis | [cache output](docs/preuves/redis.txt) |
| **F7** Predict delays | Two models and a baseline, same test set | [results above](#-machine-learning-results) |
| **F8** Show slots and recommendation | Time Slots and Decision Support pages | [live application](https://navettes-du-campus-aya.streamlit.app) |

## 🛠️ Technologies

| Area | Tools |
|---|---|
| Processing | Python, pandas, NumPy |
| Big Data | Hadoop HDFS, YARN, MapReduce, Hadoop Streaming |
| NoSQL | MongoDB, Redis |
| Machine learning | scikit-learn |
| Dashboard | Streamlit, Plotly |
| Quality and delivery | Pytest, Ruff, Playwright, GitHub Actions, Streamlit Community Cloud |

## 💻 Installation

Python 3.14 is recommended: it is the version used online.

```bash
git clone https://github.com/Aya04LA/efm-navettes-aya.git
cd efm-navettes-aya
pip install -r plateforme/requirements.txt
streamlit run plateforme/app.py
```

Run the last command from the root of the repository.

**Rebuild everything from the raw data.** Clone both repositories side by side, then follow the ordered commands in the [French guide](docs/GUIDE.fr.md#lancer-les-étapes). The Hadoop, MongoDB and Redis steps need a machine where they are installed. To see the method on a small sample, open the [notebook](notebooks/exploration_retards.ipynb): variables, delay charts and local MapReduce.

## 🔄 CI/CD

| Workflow | When | What it does |
|---|---|---|
| [CI](.github/workflows/ci.yml) | Every push and pull request | Ruff, then Pytest: data processing, decision rule, models, notebook, application start and its six pages |
| [CD](.github/workflows/cd.yml) | After a green CI on `main` | Moves the `production` branch forward, waits for Streamlit to redeploy, then checks the version and the six pages online |

If CI fails, `production` does not move and the online application stays as it was.

Run the same checks on your computer:

```bash
pip install -r tests/requirements.txt
ruff check .
python -m pytest
```

## 👩‍💻 Author

**Aya Laajoul**, AI engineering student at ISMAGI · [GitHub profile](https://github.com/Aya04LA)

| Step | My work | Folder |
|---|---|---|
| 3 | Variables known before departure | [`03_features`](03_features) |
| 4 | Delay analysis by hour, day and line | [`04_visualisation`](04_visualisation) |
| 6 | Two Hadoop Streaming jobs | [`06_streaming`](06_streaming) |
| 9 | Redis cache in front of MongoDB | [`09_redis`](09_redis) |
| 10 | Decision page and recommendation rule | [`10_dashboard`](10_dashboard) |
| 11 | Gradient boosting | [`11_modeles`](11_modeles) |

This is a two-person project. The other steps are by **Kaoutar Mezouahi**, in [efm-navettes-kaoutar](https://github.com/K40ut4r/efm-navettes-kaoutar). The same dashboard is online on both accounts: [mine](https://navettes-du-campus-aya.streamlit.app) and [the second copy](https://navettes-du-campus.streamlit.app).

Final project of the *Big Data and NoSQL Databases* module, ISMAGI, 2026–2027, supervised by Pr. AISSA Mohamed Khalil.

---

<p align="center"><b>Built with Python, Big Data tools and machine learning.</b></p>
