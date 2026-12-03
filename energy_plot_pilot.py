import pybdsim
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import tempfile
import os

PLOT_TITLE = "Energy deposition visualiser"
X_AXIS_TITLE, Y_AXIS_TITLE = "x-position / cm", "y-position / cm"


@st.cache_resource
def load_data(file_bytes):
    """
    Based on the input file (which must have a .root extension), writes a temporary file.
    Loads the dataset using pybdsim. Remove the temporary file once this is done.

    Args:
        file_bytes: Raw binary contents of the uploaded .root file

    Returns:
        None

    Raises:
        Exception: Caught internally and displayed via st.error if pybdsim fails to load the file.
    """
    with tempfile.NamedTemporaryFile(suffix=".root", delete=False) as temp_file:
        temp_file.write(file_bytes)
        temp_filename = temp_file.name

    try:
        # Load data
        data = pybdsim.Data.Load(temp_filename)

        return data

    except Exception as e:
        st.error(f"Could not load the ROOT file: {e}")

        return None

    finally:
        if temp_file is not None and os.path.exists(temp_filename):
            os.remove(temp_filename)


def make_dataset(data):
    """
    Extract the 3D histograms for each particle species (protons, photons, positrons). Projects each
    histogram onto the x-y plane and determines the energy deposited for each binned x-y position.

    Args:
        data: instance of class pybdsim.Data.RebdsimFile

    Reeturns:
        dataset: dict
    """
    # Extract histograms
    proton = data.histograms3dpy["Event/MergedHistograms/EnergyMesh-protonDep"]
    photon = data.histograms3dpy["Event/MergedHistograms/EnergyMesh-photonDep"]
    positron = data.histograms3dpy["Event/MergedHistograms/EnergyMesh-positronDep"]

    particle_species = {
        "Proton": proton,
        "Photon": photon,
        "Positron": positron,
    }

    energy_arrays = {}
    x_array, y_array = None, None

    for particle_name, hist in particle_species.items():
        x_pos = hist.xcentres
        y_pos = hist.ycentres

        if x_array is None and y_array is None:
            x_array, y_array = x_pos, y_pos

        energy = hist.contents.sum(
            axis=2
        )  # project onto the x-y plane and determine the energy deposited

        energy_arrays[particle_name] = energy

    dataset = {
        "x_position_cm": x_array,
        "y_position_cm": y_array,
        "energy_arrays": energy_arrays,
    }

    return dataset


def calculate_marker_sizes(energy_array, min_log_energy, max_log_energy):
    """
    Interpolates a given array of energy deposition values onto a pre-defined range of plot marker sizes.

    Args:
        energy_array: numpy array
        min_log_energy: float
        max_log_energy: float

    Returns:
        marker_sizes: numpy array
    """
    # Calculate the base-10 log of the energy values so that you don't have large values dominating the visualisation
    log_energy = np.log10(energy_array)

    # Configure marker sizes by mapping min value of combined energy array to 4 and max value to 15. Scale intermediate values proportionally
    marker_sizes = np.interp(log_energy, [min_log_energy, max_log_energy], [4, 15])

    return marker_sizes


def find_data_points(energy_array, x_pos, y_pos):
    """
    Given an array of energy deposition values, determines the index at which energy deposited is a
    positive value as well as the corresponding (x,y) positions.

    Returns:
        valid_energy_array: numpy array
        valid_x_pos: numpy array
        valid_y_pos: numpy array
    """
    energy_array = np.asarray(energy_array, dtype="float").ravel()

    valid_index = energy_array > 0
    valid_energy_array = energy_array[valid_index]
    valid_x_pos, valid_y_pos = (
        x_pos[valid_index] * 100,
        y_pos[valid_index] * 100,
    )  # convert from metres to cm

    return valid_energy_array, valid_x_pos, valid_y_pos


def plot(dataset, encoding):
    """
    Generates scatter plot visualisation based on the visual encoding chosen by the user.

    Args:
        dataset: dict

    Returns:
        fig: instance of class 'matplotlib.figure.Figure'
    """
    particle_names = ["Proton", "Photon", "Positron"]
    marker_colours = ["red", "orange", "forestgreen"]
    marker_shapes = ["circle", "square", "diamond"]

    energy_arrays = dataset["energy_arrays"]

    # Extract the 2D energy array for each particle species, convert them into flattened 1D np arrays and concatenate them
    combined_energy_arrays = np.concatenate(
        [np.asarray(array, dtype=float).ravel() for array in energy_arrays.values()]
    )

    combined_energy_arrays = combined_energy_arrays[
        combined_energy_arrays > 0
    ]  # keep only entries with positive energy deposition

    log_energy = np.log10(combined_energy_arrays)
    min_log_energy, max_log_energy = log_energy.min(), log_energy.max()

    X, Y = np.meshgrid(
        dataset["x_position_cm"], dataset["y_position_cm"], indexing="ij"
    )

    x_pos, y_pos = X.ravel(), Y.ravel()

    fig = go.Figure()
    colourbar_added = False

    if encoding == "Size (energy) and hue (particle species)":
        # Size of marker corresponds to energy and colour corresponds to particle species
        for particle_name, colour in zip(particle_names, marker_colours):
            energy_array = energy_arrays[particle_name]
            valid_energy_array, valid_x_pos, valid_y_pos = find_data_points(
                energy_array, x_pos, y_pos
            )

            marker_sizes = calculate_marker_sizes(
                valid_energy_array, min_log_energy, max_log_energy
            )
            marker = dict(size=marker_sizes, color=colour, symbol="circle")

            fig.add_trace(
                go.Scatter(
                    x=valid_x_pos,
                    y=valid_y_pos,
                    mode="markers",
                    marker=marker,
                    name=particle_name,
                )
            )

    elif encoding == "Size (energy) and shape (particle species)":
        # Size of marker corresponds to energy and shape corresponds to particle species
        for particle_name, shape in zip(particle_names, marker_shapes):
            energy_array = energy_arrays[particle_name]
            valid_energy_array, valid_x_pos, valid_y_pos = find_data_points(
                energy_array, x_pos, y_pos
            )

            marker_sizes = calculate_marker_sizes(
                valid_energy_array, min_log_energy, max_log_energy
            )
            marker = dict(size=marker_sizes, color="royalblue", symbol=shape)

            fig.add_trace(
                go.Scatter(
                    x=valid_x_pos,
                    y=valid_y_pos,
                    mode="markers",
                    marker=marker,
                    name=particle_name,
                )
            )

    else:
        # Value corresponds to energy (brighter means more energy deposited) and shape corresponds to particle species
        for particle_name, shape in zip(particle_names, marker_shapes):
            energy_array = energy_arrays[particle_name]
            valid_energy_array, valid_x_pos, valid_y_pos = find_data_points(
                energy_array, x_pos, y_pos
            )

            marker = dict(
                size=8,
                color=np.log10(valid_energy_array),
                colorscale="Portland",
                cmin=min_log_energy,
                cmax=max_log_energy,
                showscale=not colourbar_added,
                colorbar=dict(title="log<sub>10</sub>(E / GeV)"),
                symbol=shape,
            )

            colourbar_added = True  # colourbar only gets added for first particle species in the for loop

            fig.add_trace(
                go.Scatter(
                    x=valid_x_pos,
                    y=valid_y_pos,
                    mode="markers",
                    marker=marker,
                    name=particle_name,
                )
            )

    # Formatting of scatter plot
    fig.update_layout(
        showlegend=True,
        legend=dict(
            orientation="h",
            x=0.5,
            y=1.02,
            xanchor="center",
            yanchor="bottom",
        ),
        title=PLOT_TITLE,
        xaxis_title=X_AXIS_TITLE,
        yaxis_title=Y_AXIS_TITLE,
        template="plotly_white",
        height=700,
    )

    return fig


def main():
    """
    Configures a page titled "Energy deposition visualiser" and requests for user to upload an input file
    of .root extension. It then uses pybdsim to load the data from the input file. Asks user to choose
    from three visual encoding options to represent the energy deposition data for each particle
    species and generates the corresponding scatter plot. User can also view the 2D array of energy
    deposition values that was utilised for each particle species.

    Returns:
        None
    """
    st.set_page_config("Energy deposition visualiser", layout="wide")
    st.write(
        "Explore different visual representations of energy deposited by various particle species"
    )

    # Request user to upload input file, restrict displayed file choices to .root extension
    input_file = st.sidebar.file_uploader("Upload ROOT input file", type=["root"])

    # Don't execute remaining code block until input file has been uploaded
    if input_file is None:
        st.info("Please upload your ROOT input file.")
        st.stop()

    data = load_data(input_file.getvalue())

    if data is None:
        st.stop()

    dataset = make_dataset(data)

    # Create drop-down menu
    encoding = st.sidebar.selectbox(
        "Select visual encoding",
        [
            "Size (energy) and hue (particle species)",
            "Size (energy) and shape (particle species)",
            "Value (energy) and shape (particle species)",
        ],
    )

    fig = plot(dataset, encoding)

    st.plotly_chart(fig, use_container_width=True)

    with st.expander("View numerical data"):
        particle_species = list(dataset["energy_arrays"].keys())

        selected_particle = st.selectbox("Select particle species", particle_species)
        selected_energy_array = dataset["energy_arrays"][selected_particle]

        selected_dataframe = pd.DataFrame(
            selected_energy_array,
            index=dataset["x_position_cm"] * 100,
            columns=dataset["y_position_cm"] * 100,
        )
        selected_dataframe.index.name = "Position"

        selected_dataframe.index = [
            f"{x:.1f}" if isinstance(x, (int, float)) else x
            for x in selected_dataframe.index
        ]

        selected_dataframe.columns = [
            f"{x:.1f}" if isinstance(x, (int, float)) else x
            for x in selected_dataframe.columns
        ]

        st.caption(
            "Rows denote x-position, columns denote y-position, entries denote energy deposited (in GeV)"
        )

        st.dataframe(
            selected_dataframe.style.format("{:.2e}").background_gradient(cmap="Blues")
        )


if __name__ == "__main__":
    main()
