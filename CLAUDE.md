# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Architecture
LeakLens is an AI-powered repository security analysis tool. It consists of:
- **Core Intelligence Engine (`/secret-leak-guard/intelligence/`):** Orchestrates the analysis workflow, relationships, and engine components.
- **Scanner (`/secret-leak-guard/scanner/`):** Handles interaction with code repositories (including GitHub).
- **Machine Learning (`/secret-leak-guard/ml/`):** Contains training scripts, feature engineering, and data generation utilities for secret detection.
- **Web Interface (`/secret-leak-guard/app.py` & `/secret-leak-guard/pages/`):** A Streamlit application providing dashboard visualization for analysis results.

## Development Tasks

### Running the App
To launch the Streamlit dashboard:
```bash
cd secret-leak-guard
streamlit run app.py
```

### Testing
Tests are located in `/secret-leak-guard/tests/`. To run all tests, use `pytest` from the root of the project or within the `/secret-leak-guard/` directory:
```bash
pytest secret-leak-guard/tests/
```

To run a specific test file:
```bash
pytest secret-leak-guard/tests/test_scanner.py
```

### ML Pipeline
- To generate training data or train the detector, refer to scripts in `/secret-leak-guard/ml/`.
- Training metrics are saved in `/secret-leak-guard/models/model_metrics.json`.
