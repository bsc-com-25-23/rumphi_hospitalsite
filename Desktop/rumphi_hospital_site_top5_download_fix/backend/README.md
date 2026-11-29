# RumphiHospitalSite backend (FastAPI + PostgreSQL/PostGIS)
1. In pgAdmin create a database named  rumphihospitalsite
2. python -m venv .venv   then   .venv\Scripts\activate   then   pip install -r requirements.txt
3. copy .env.example .env   and put your postgres password in it (database name rumphihospitalsite)
4. python init_db.py      (enables PostGIS, creates tables)
5. python load_data.py    (loads the prepared Rumphi data from the data/ folder)
6. uvicorn main:app --reload --port 8000     -> http://localhost:8000/docs

To rebuild data/ from the raw shapefiles (needs numpy: pip install numpy):
   cd data_prep
   python prepare_units.py "C:\path\to\01_Raw_Data"
then run load_data.py again.
