# Electric Powertrain Modeling, Energy Analytics and Pilot Design

Electric Vehicle (EV) Powertrain Digital Twin for the LAB Electric Mobility Showroom car
(Polestar 4 Long Range Dual Motor, 2025). All results come from the model. Connecting it to measured
data from the car (validation and real-time data) is the next step.

## How the parts connect

```
vehicle-parameters/  ->  Modelling and simulation/  ->  energy-analytics/  ->  dashboard/
 car values (sheet)      powertrain model (params.py)    checks, KPIs,          6-tab dashboard
                         WLTP, scenarios, range          energy breakdown
```

## Main results (simulated, team baseline)

WLTP cycle, full regenerative braking, 0.3 kW auxiliary load, 20 °C. The baseline is a team assumption.

| Result | Value |
|---|---|
| Consumption (energy from the battery cells) | 19.5 kWh/100 km |
| Range, 100 % to 10 % SoC | 438 km |
| Polestar official (WLTP, at the charging plug) | 19.0–21.7 kWh/100 km |

The official figure includes charging losses, so it is not directly comparable. Battery to battery,
the model is about 14–23 % above the official figures (see [`energy-analytics/`](energy-analytics/README.md)).

## Module READMEs

- [Vehicle parameters](vehicle-parameters/README.md)
- [Modelling and simulation](<Modelling and simulation/README.MD>)
- [Energy analytics](energy-analytics/README.md)
- [Dashboard](dashboard/README.md)
- [Documentation and references](docs/README.md)

## Repository structure

| Folder | Owner | What is in it |
|---|---|---|
| `vehicle-parameters/` | Pratibha Gyawali | Vehicle parameter sheet for the Polestar 4 |
| `Modelling and simulation/` | Mamata Nepal | Powertrain model (vehicle, gearbox, motor, inverter, battery blocks), WLTP simulation, scenarios, sensitivity, charging, results |
| `energy-analytics/` | Sajib Chandra Das | Data checks, KPIs (kWh/100 km, range, regen), energy breakdown, scenario comparison, figures and tests |
| `dashboard/` | Kashif Jawad Mazhar | Streamlit digital twin dashboard |
| `docs/` | Team | Research papers and references, powertrain equations |

## How to run

Needs Python 3.10 or newer.

```
pip install -r requirements.txt

# Dashboard (from the repository root)
streamlit run dashboard/dashboard.py

# Energy analytics: KPIs, figures and tests
python energy-analytics/run_analysis.py
pytest energy-analytics/tests
```

## Team members and roles

- Pratibha Gyawali – Powertrain & Vehicles: Understands real electric vehicle systems and decides what the digital twin needs to represent.
- Mamata Nepal – Simulation & Modelling: Develops powertrain models and runs simulations of system behavior.
- Sajib Chandra Das – Data & Analytics: Analyzes power, energy, efficiency, and system data.
- Kashif Jawad Mazhar – Visualization: Presents data, analysis, and simulation results through graphs and visual tools.

## Project Overview

This university team project focuses on designing and developing a digital twin of an electric vehicle (EV) powertrain for the Electric Mobility showroom.

The project includes power system modeling, data and energy analytics, simulation, visualization, and pilot preparation.

The work starts with understanding the relevant EV powertrain components and continues toward developing models, analyzing system data, performing simulations, visualizing results, and preparing a digital twin pilot.

## Project Objectives

The main objectives of the project are to:

- Understand the main components and operation of an EV powertrain
- Develop suitable models for the powertrain system
- Perform data and energy analysis
- Carry out powertrain simulations
- Visualize important data and simulation results
- Develop a digital twin concept
- Prepare a pilot demonstration

## Main Project Areas

### 1. Powertrain Modeling
Study the EV powertrain and develop suitable models for the project.

### 2. Energy and Data Analytics
Analyze relevant power, energy, efficiency, and system data.

### 3. Simulation
Use the developed models to study the behavior of the EV powertrain under different operating conditions.

### 4. Visualization
Present important data, analysis, and simulation results using clear graphs and other suitable visualization methods.

### 5. Digital Twin and Pilot
Combine the modeling, analytics, simulation, and visualization work toward the development of a digital twin and pilot demonstration.

## Project Workflow

```
Understanding EV Powertrain Components
↓
Powertrain Modeling
↓
Data & Energy Analytics
↓
Simulation
↓
Visualization
↓
Digital Twin
↓
Pilot Preparation
```
