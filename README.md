# Astrometrics Lab

Created by [Keegan Budavari](https://github.com/Voidveil) · [Support development on Ko-fi](https://ko-fi.com/keegan666)

A Voyager-inspired offline astronomy console and companion to Quarkie. Search for **Sol**, **TRAPPIST 1-B**, **M31**, **99942**, **2004 MN4**, or **Halley**. Select a world to explore its host and sibling planets.

![Astrometrics Lab with Sol selected](preview.png)

## Open the catalog

[Download AstrometricsLab.html](https://github.com/Voidveil/AstrometricsLab/releases/latest/download/AstrometricsLab.html) and open it in a current desktop browser with JavaScript and DecompressionStream support. The file includes the search index and the schematic scanner. No Python, server, or internet connection is needed for offline searches.

## Spoken reports

Select a record and press **Play Audio** in its details. Pause, resume, or stop the report. Changing targets stops the old report. The full readout includes classification, host, all listed measurements, notes, aliases, and source. Longer pauses separate sections. Open **Voice** to preview a voice, set the pace, or choose a recording for the current object. Personal recordings stay in the tab until reload.

The standalone HTML uses browser speech. Install a local English voice for offline playback. Browser speech availability varies by platform. The full app also supports an optional local Piper voice. No voice model or recordings are distributed with this project.

### Optional local Piper setup

For a compatible model you have permission to use, create a private voice folder under `%LOCALAPPDATA%/AstrometricsLab/voice` on Windows or `~/.local/share/AstrometricsLab/voice` on Linux and macOS. In that folder run `python -m venv engine` and install `piper-tts==1.9.3` using `engine/Scripts/python.exe -m pip install piper-tts==1.9.3` on Windows or `engine/bin/python -m pip install piper-tts==1.9.3` elsewhere.

The [Fedcomp community model](https://github.com/sparky-vision/fedcomp) uses the files `en_US-fedcomp-medium.onnx` and `en_US-fedcomp-medium.onnx.json` beside the engine directory. Set the JSON dataset to `en_US-fedcomp-medium` and the inference length scale to 1.1. Restart the full app. **Measured** uses the selected A profile with length scale 1.17. Install scipy in the same voice environment for the optional audio filters. This community approximation is independent of the original performer. The local service runs on loopback and receives the spoken report in short sections.

## Focus on a star

Open **Star map** in the scan panel. Click or tap a point or label to center it, zoom in, and open its record. You can also search or choose a result while the map is open. **Overview** restores the full sky, **Focus** recenters the selection, and **Object scan** returns to the illustration.

The map plots Galactic longitude and latitude for reference stars and planet hosts. A selected planet uses its host direction. Sol is the local reference point. A deep-sky object or detection with sky coordinates can be located through search. The map does not compute moving Solar System positions.

In **Analysis**, click a marker on the 3D or all-sky chart or use the target selector to distinguish overlapping stars. **Reset view** returns to the full map. These chart controls are independent of the transit calculator.

## Run the full app

Download and extract the repository to a writable folder. Install Python 3.10–3.13 with pip and venv. The first launch needs internet access and space for Python dependencies in your user profile.

- On Windows, double-click **Launch_Astrometrics_Lab.bat** or run `python launch.py`.
- On macOS or Linux, run `python3 launch.py` in the project directory.
- Open [the local console](http://127.0.0.1:8517) if your browser does not open automatically. Stop the server with Ctrl+C.

**Analysis** opens the original reference sample for H–R and planet diagrams, a galactic map, sky projection, transit calculations, and compact-object estimates. These models are illustrative. For the optional TOV overlay, place a trusted Quarkie checkout alongside AstrometricsLab. Analysis logs stay in the local logs directory. Use the app on localhost.

## Update the data

Select **Updates** and click **Sync all sources**, or choose feeds and click **Sync selected**. The optional **Sync on startup** setting runs a background check when the server first opens. Reload the main tab after syncing. The app checks each response before replacing the corresponding compressed file. Failed feeds retain their previous snapshot. File dates reflect local downloads or extraction, not observation times. No API keys are required.

From the project directory, `python refresh.py` fetches all feeds. Run `python catalog.py` to rebuild the portable file from local data. Both scripts use only the Python standard library. To run tests use `python -m pip install -r requirements.txt` followed by `python -m pytest -q`.

![TRAPPIST-1 b and its planetary system](trappist.png)

## Coverage and credits

The first release has 117,293 searchable records. Different surveys can describe the same object. The catalog is a snapshot with selected fields and does not cover every known celestial object. Object scans are generated illustrations. The star map uses catalog coordinates.

- This project uses the [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/), operated by Caltech under contract with NASA through the Exoplanet Exploration Program. Composite planet parameters, TESS Objects of Interest and cumulative Kepler Objects of Interest are retrieved through TAP. Candidate, false-positive and confirmed classifications are survey-specific. Masses may be estimates.
- [NASA/JPL Small-Body Database](https://ssd-api.jpl.nasa.gov/doc/sbdb_query.html) supplies named asteroids, comets, near-Earth and hyperbolic objects. Use the external JPL lookup for other designations. Orbital elements refer to the listed epoch.
- [OpenNGC by Mattia Verga and contributors](https://github.com/mattiaverga/OpenNGC) supplies the NGC and IC catalog, including duplicate and historical entries. The source snapshot and adapted OpenNGC data in the search index are distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Changes include field selection, type labels, name formatting and alias indexing.
- The local reference tables provide a small selection of stars, Solar System bodies and compact objects. Model values and classifications can be approximate.

Independent fan project. Unaffiliated with Star Trek, NASA, JPL or Caltech.
