# City Council Battery Registry System (CCBRS) — MVP

A local prototype for MBSA-style battery registration, asset inventory, lifecycle events, circularity reporting and CO2 avoidance capture.

## Run locally

1. Install Python 3.11+.
2. Open terminal in this folder.
3. Run:

```bash
pip install -r requirements.txt
streamlit run app.py
```

The browser will open the CCBRS dashboard.

## MVP modules
- Dashboard
- Register Industry / Premise
- Register Battery / Battery Bank
- Lifecycle Event
- Searchable Battery Registry
- Circularity & policy reports
- CSV export

## Important production changes
- Replace SQLite with PostgreSQL/PostGIS.
- Add user authentication and MBSA role permissions.
- Add GIS map and premise coordinates.
- Add PDF test-report/document upload.
- Add QR / Digital Battery Passport.
- Add validated carbon-emission-factor library with source/version/date.
- Add EPR manufacturer/importer fields.
- Add audit trail and approval workflow.
- Add API for BATTMAMA/IoT integration.
- Add authorised collector/recycler records and certificates.
- Add backup, encryption, logging and PDPA controls.
