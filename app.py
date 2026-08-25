import sqlite3
from datetime import date
import pandas as pd
import streamlit as st

DB='ccbrs.db'

st.set_page_config(page_title='CCBRS – City Council Battery Registry', page_icon='🔋', layout='wide')


def conn():
    c=sqlite3.connect(DB, check_same_thread=False)
    c.row_factory=sqlite3.Row
    return c


def init_db():
    c=conn()
    c.executescript('''
    CREATE TABLE IF NOT EXISTS companies (
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, reg_no TEXT, sector TEXT,
      address TEXT, pic TEXT, phone TEXT, email TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS batteries (
      id INTEGER PRIMARY KEY AUTOINCREMENT, asset_id TEXT UNIQUE NOT NULL, company_id INTEGER,
      premise TEXT, application TEXT, chemistry TEXT, manufacturer TEXT, model TEXT,
      serial_no TEXT, manufacture_year INTEGER, installation_date TEXT, voltage REAL,
      capacity_ah REAL, quantity INTEGER, weight_kg REAL, last_replacement TEXT,
      condition TEXT, status TEXT DEFAULT 'In Service', test_date TEXT, notes TEXT,
      FOREIGN KEY(company_id) REFERENCES companies(id));
    CREATE TABLE IF NOT EXISTS lifecycle (
      id INTEGER PRIMARY KEY AUTOINCREMENT, asset_id TEXT, event_date TEXT, event_type TEXT,
      capacity_before REAL, capacity_after REAL, service_provider TEXT, cost_rm REAL,
      destination TEXT, co2_avoided_kg REAL, document_ref TEXT, notes TEXT);
    ''')
    c.commit(); c.close()

init_db()

SECTORS=['Manufacturing','Data Centre','Telecommunications','Rail / MRT / LRT','Power / Utility','Warehouse / Logistics','Solar / Renewable Energy','Commercial Building','Hospital','Government','Education','Other']
CHEM=['Lead-acid VRLA','Lead-acid flooded','AGM','Gel','Lithium-ion LFP','Lithium-ion NMC','NiCad','Other']
APPS=['UPS','Substation / PMU / PPU','Signalling','Communication','Rail traction / locomotive','Station backup','Forklift / AGV','Solar / BESS','Telecom tower','Emergency power','Other']
CONDITIONS=['Healthy','Monitor','Repair / Regenerate','Replace / Recycle']
EVENTS=['Test','Maintenance','Repair','Regeneration','Reuse','Second Life','Collection','Recycling','Replacement']


def df(sql, params=()):
    return pd.read_sql_query(sql, conn(), params=params)


def exec_sql(sql, params=()):
    c=conn(); cur=c.execute(sql,params); c.commit(); rid=cur.lastrowid; c.close(); return rid

st.title('🔋 City Council Battery Registry System (CCBRS)')
st.caption('MVP testing platform — battery inventory, lifecycle, circularity and CO₂ reporting')

pages=['Dashboard','Register Industry','Register Battery','Lifecycle Event','Battery Registry','Reports']
page=st.sidebar.radio('Module',pages)

if page=='Dashboard':
    companies=df('SELECT * FROM companies')
    bats=df('SELECT * FROM batteries')
    events=df('SELECT * FROM lifecycle')
    total_units=int(bats.quantity.sum()) if not bats.empty else 0
    total_weight=float((bats.quantity*bats.weight_kg).sum()) if not bats.empty else 0
    total_capacity=float((bats.quantity*bats.capacity_ah*bats.voltage/1000).sum()) if not bats.empty else 0
    co2=float(events.co2_avoided_kg.fillna(0).sum()) if not events.empty else 0
    a,b,c,d=st.columns(4)
    a.metric('Registered premises / companies',len(companies))
    b.metric('Battery units',f'{total_units:,}')
    c.metric('Battery weight',f'{total_weight:,.1f} kg')
    d.metric('CO₂ avoided',f'{co2:,.1f} kg')
    st.subheader('Battery inventory by chemistry')
    if bats.empty: st.info('No batteries registered yet.')
    else:
        chem=bats.groupby('chemistry',dropna=False)['quantity'].sum().reset_index().sort_values('quantity',ascending=False)
        st.bar_chart(chem.set_index('chemistry'))
        st.subheader('Condition profile')
        cond=bats.groupby('condition',dropna=False)['quantity'].sum().reset_index()
        st.dataframe(cond,use_container_width=True,hide_index=True)

elif page=='Register Industry':
    st.header('Register Industry / Premise')
    with st.form('company'):
        name=st.text_input('Company / organisation name *')
        reg=st.text_input('Registration number')
        sector=st.selectbox('Industry sector',SECTORS)
        address=st.text_area('Premise address')
        pic=st.text_input('PIC / contact person')
        phone=st.text_input('Phone')
        email=st.text_input('Email')
        ok=st.form_submit_button('Save Industry')
    if ok:
        if not name.strip(): st.error('Company name is required.')
        else:
            exec_sql('INSERT INTO companies(name,reg_no,sector,address,pic,phone,email) VALUES(?,?,?,?,?,?,?)',(name,reg,sector,address,pic,phone,email))
            st.success('Industry registered successfully.')

elif page=='Register Battery':
    st.header('Register Battery Asset / Bank')
    companies=df('SELECT id,name FROM companies ORDER BY name')
    if companies.empty:
        st.warning('Register an industry first.')
    else:
        labels={f"{r.id} — {r['name']}":int(r.id) for _,r in companies.iterrows()}
        with st.form('battery'):
            selected=st.selectbox('Industry',list(labels))
            asset=st.text_input('Battery Asset ID *',placeholder='MBSA-BAT-000001')
            premise=st.text_input('Premise / building / room')
            application=st.selectbox('Application',APPS)
            chemistry=st.selectbox('Chemistry',CHEM)
            manufacturer=st.text_input('Manufacturer')
            model=st.text_input('Model')
            serial=st.text_input('Serial number')
            c1,c2,c3=st.columns(3)
            year=c1.number_input('Manufacture year',1900,2100,2026)
            voltage=c2.number_input('Nominal voltage (V)',0.0,1000.0,12.0)
            capacity=c3.number_input('Capacity per unit (Ah)',0.0,100000.0,100.0)
            c4,c5,c6=st.columns(3)
            qty=c4.number_input('Quantity / bank units',1,100000,1)
            weight=c5.number_input('Weight per unit (kg)',0.0,10000.0,20.0)
            install=c6.date_input('Installation date',date.today())
            replacement=st.date_input('Last replacement date',date.today())
            condition=st.selectbox('Condition',CONDITIONS)
            test=st.date_input('Last test date',date.today())
            notes=st.text_area('Notes')
            ok=st.form_submit_button('Register Battery')
        if ok:
            if not asset.strip(): st.error('Battery Asset ID is required.')
            else:
                try:
                    exec_sql('''INSERT INTO batteries(asset_id,company_id,premise,application,chemistry,manufacturer,model,serial_no,manufacture_year,installation_date,voltage,capacity_ah,quantity,weight_kg,last_replacement,condition,test_date,notes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                    (asset,labels[selected],premise,application,chemistry,manufacturer,model,serial,int(year),str(install),voltage,capacity,int(qty),weight,str(replacement),condition,str(test),notes))
                    st.success(f'Battery {asset} registered.')
                except sqlite3.IntegrityError: st.error('Asset ID already exists.')

elif page=='Lifecycle Event':
    st.header('Battery Lifecycle / Circularity Event')
    bats=df('SELECT asset_id FROM batteries ORDER BY asset_id')
    if bats.empty: st.warning('Register a battery first.')
    else:
        with st.form('event'):
            asset=st.selectbox('Battery Asset ID',bats.asset_id.tolist())
            event_date=st.date_input('Event date',date.today())
            event=st.selectbox('Event type',EVENTS)
            c1,c2,c3=st.columns(3)
            before=c1.number_input('Capacity before (Ah)',0.0,100000.0,0.0)
            after=c2.number_input('Capacity after (Ah)',0.0,100000.0,0.0)
            cost=c3.number_input('Cost (RM)',0.0,10000000.0,0.0)
            provider=st.text_input('Service provider')
            destination=st.text_input('Destination / next use')
            co2=st.number_input('CO₂ avoided (kg CO₂e)',0.0,100000000.0,0.0,help='Enter approved/verified factor-based result; do not assume a factor.')
            doc=st.text_input('Test report / certificate reference')
            notes=st.text_area('Notes')
            ok=st.form_submit_button('Save Lifecycle Event')
        if ok:
            exec_sql('INSERT INTO lifecycle(asset_id,event_date,event_type,capacity_before,capacity_after,service_provider,cost_rm,destination,co2_avoided_kg,document_ref,notes) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(asset,str(event_date),event,before,after,provider,cost,destination,co2,doc,notes))
            st.success('Lifecycle event recorded.')

elif page=='Battery Registry':
    st.header('Battery Registry')
    bats=df('''SELECT b.asset_id,c.name company,c.sector,b.premise,b.application,b.chemistry,b.manufacturer,b.model,b.serial_no,b.manufacture_year,b.installation_date,b.voltage,b.capacity_ah,b.quantity,b.weight_kg,b.condition,b.test_date,b.last_replacement FROM batteries b LEFT JOIN companies c ON b.company_id=c.id ORDER BY b.id DESC''')
    if bats.empty: st.info('No records.')
    else:
        search=st.text_input('Search company, asset ID, chemistry or manufacturer')
        if search: bats=bats[bats.astype(str).apply(lambda row: row.str.contains(search,case=False,na=False).any(),axis=1)]
        bats['total_weight_kg']=bats.quantity*bats.weight_kg
        bats['bank_energy_kWh']=bats.quantity*bats.capacity_ah*bats.voltage/1000
        st.dataframe(bats,use_container_width=True,hide_index=True)
        st.download_button('Download CSV',bats.to_csv(index=False).encode(),file_name='ccbrs_battery_registry.csv',mime='text/csv')

elif page=='Reports':
    st.header('Circularity & Policy Reports')
    bats=df('SELECT * FROM batteries')
    ev=df('SELECT * FROM lifecycle')
    if bats.empty: st.info('No data available.')
    else:
        bats['total_weight_kg']=bats.quantity*bats.weight_kg
        bats['energy_kWh']=bats.quantity*bats.capacity_ah*bats.voltage/1000
        st.subheader('Battery mass by chemistry')
        r=bats.groupby('chemistry').agg(units=('quantity','sum'),weight_kg=('total_weight_kg','sum'),energy_kWh=('energy_kWh','sum')).reset_index()
        st.dataframe(r,use_container_width=True,hide_index=True)
        st.subheader('Lifecycle outcomes')
        if ev.empty: st.info('No lifecycle events recorded.')
        else:
            outcome=ev.groupby('event_type').agg(events=('id','count'),co2_avoided_kg=('co2_avoided_kg','sum')).reset_index()
            st.dataframe(outcome,use_container_width=True,hide_index=True)
        st.subheader('Potential replacement forecast')
        cutoff=date.today().year-5
        old=bats[bats.manufacture_year<=cutoff]
        st.metric('Units manufactured 5+ years ago',int(old.quantity.sum()))
        st.caption('This MVP uses a simple age flag. Production deployment should use application-specific replacement policies and validated technical criteria.')

st.sidebar.markdown('---')
st.sidebar.caption('CCBRS MVP v0.1 • Local SQLite testing database')
