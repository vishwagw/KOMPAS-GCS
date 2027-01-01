# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `logging.keep_flight_logs` (default 100) and `video.keep_recordings` (default 0, keep all) delete the oldest flight CSVs and recordings (#60).
- Simulator link-fault injection via `simulator.telemetry_loss_pct` (`--loss`) and `simulator.command_latency_ms` (`--latency`) (#63).
- Confirmation prompt to land the drone before closing the window while flying (#58).
- `CHANGELOG.md` and a tag-triggered GitHub Actions release workflow checking that the tag matches `__version__` (#64).
- Pre-commit configuration (`.pre-commit-config.yaml`) and `ruff` linting in CI (#40, #50).
- Single-source version number in `src/kompas_version.py` and `--version` CLI flag, verified against `CITATION.cff` (#43).
- Keyboard flight-control shortcut hints under the telemetry box (#38).
- `--drone-ip` command-line flag to override `network.drone_ip` without editing the config file (#25).
- `tools/plot_flight.py` utility to chart altitude, battery, attitude, and speed from a flight log CSV (#20).
- User manual and README documentation for automatic flight CSV logging (#19) and expanded API reference for `ConfigManager`, telemetry, pre-flight, and simulator modules (#35).
- Zenodo DOI badge in `README.md` (#21).

### Changed

- Removed unused runtime dependencies (`pygame`, `pyserial`, `matplotlib`, `av`) from `requirements.txt` (#41).
- Converted legacy return-value tests to assertions and added `DroneController` safety and error-path tests (#42, #49).

### Fixed

- Show "Takeoff in progress" in the pre-flight checklist while the drone climbs, instead of a red "TAKEOFF BLOCKED" (#69).
- Drop out-of-range telemetry sensor values instead of overwriting live readings (#62).
- Ignore held-key movement repeats while a movement command is already pending (#53).
- Apply configured `default_move_distance`, `default_speed`, and `default_rotation_degrees` to flight controls (#52).
- Apply configured `hud.*`, `video.*`, `logging.level`, and `advanced.enable_debug_mode` settings (#32, #33, #34).
- Use `initialfile` instead of `initialname` in save file dialogs (#39).
- Start flight CSV logging before sending the takeoff command so climb telemetry is captured, and stop logging if takeoff fails (#36).
- Wrap text in the telemetry display on word boundaries rather than mid-word (#37).
- Sync the main-window video status label when the camera window closes (#26).

## [0.1.2] - 2026-11-27

### Added

- `CITATION.cff` and `.zenodo.json` citation metadata (#12).

## [0.1.1] - 2026-11-27

### Added

- Automatic per-flight CSV telemetry logging (`TelemetryLogger`, `logging.save_flight_csv`) (#11).
- Protocol-level flight simulator (`--sim`, `run_simulator.py`) and synthetic video feed.
- Eight-check pre-flight checklist gating takeoff and automatic in-flight safety monitor.
- YAML configuration loader and validator (`config/drone_config.yaml`, `config/settings.py`).
- Docker image with headless noVNC browser access and GitHub Actions test suite.
- Desktop Tkinter ground control station with UDP command/telemetry link, camera HUD overlay, and video recording.

[Unreleased]: https://github.com/vishwagw/KOMPAS-GCS/compare/v0.1.2...HEAD
[0.1.2]: https://github.com/vishwagw/KOMPAS-GCS/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/vishwagw/KOMPAS-GCS/releases/tag/v0.1.1
