# BDSIM Energy Deposition Visualiser

## Overview

An interactive Python application for visualising energy deposition profiles produced by BDSIM particle transport simulations.

The application uses Streamlit to provide an interface for uploading ROOT files and exploring energy deposition by different particle species.

## Features

- Load BDSIM ROOT files using `pybdsim`.
- Extract energy deposition histograms for protons, photons and positrons.
- Project three-dimensional energy deposition histograms onto the x-y plane.
- Generate interactive scatter plots using Plotly.
- Explore different visual encodings of energy deposition:
  - Marker size represents energy deposition; colour represents particle species.
  - Marker size represents energy deposition; marker shape represents particle species.
  - Colour value represents energy deposition; marker shape represents particle species.
- Inspect the underlying energy deposition arrays.

## Softwares

- Python
- BDSIM / pybdsim
- ROOT
- NumPy
- Pandas
- Streamlit
- Plotly

## Repository Contents

- `energy_plot_pilot.py`: Main Streamlit application.
- `trial_input_file.root`: Example BDSIM ROOT dataset.
- `requirements.txt`: Installs Python dependencies. **Note:** BDSIM and ROOT must be installed separately.

## Installation

Clone the repository:

```bash
git clone https://github.com/steftan23/bdsim-energy-deposition-visualiser.git
cd bdsim-energy-deposition-visualiser
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

**Important:** Ensure that BDSIM and ROOT are also installed and accessible in your Python environment  The easiest way to install BDSIM is via Conda/Mamba. After installing Conda, one can create a dedicated environment for BDSIM/Geant4 and install it via:

```bash
conda create -n bdsim -c conda-forge bdsim-g4
conda activate bdsim
```

## Running the Application

Start the application:

```bash
streamlit run energy_plot_pilot.py
```

Upload `trial_input_file.root` through the application interface to explore the energy deposition profile.
