import os
import json
from pathlib import Path
from datetime import date,timedelta
from decimal import Decimal
from time import perf_counter
from concurrent.futures import ThreadPoolExecutor
from app import create_app
from app.extensions import db
from app.models import (User, Lead, Client, ClientAccount, Quote, QuoteLine, Project,
    ProjectTask, ProjectPayment, ConnectLink, Subscription, Renewal, Expense)
from sqlalchemy import func
from flask import template_rendered

URI='postgresql+psycopg://audit:audit@127.0.0.1:5432/evoluciono_audit'
assert os.environ.get('DATABASE_URL')==URI, 'Disposable CI database only'
app=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':URI,'WTF_CSRF_ENABLED':False})
today=date.today()
D=Decimal
report={}
with app.app_context():
    assert db.engine.url.render_as_string(hide_password=False)==URI
    assert not Quote.query.count(), 'Requires fresh audit database'
    admin=User(username='business-audit')
    admin.set_password('audit-password-123')
    db.session.add(admin)
    leads=[Lead(nombre='Persona '+str(i),negocio='Negocio '+str(i),contacto='audit@example.com',servicio='media',mensaje='Simulacion') for i in range(1000)]
    db.session.add_all(leads)
    db.session.flush()
    clients=[Client(lead_id=l.id,name=l.nombre,business=l.negocio,contact=l.contacto) for l in leads[:200]]
    db.session.add_all(clients)
    db.session.flush()
    quotes=[Quote(lead_id=l.id,customer=l.nombre,business=l.negocio,contact=l.contacto,valid_until=today+timedelta(days=15),subtotal=D('1000'),discount=D('0'),tax_rate=D('16'),tax=D('160'),total=D('1160'),notes='Simulacion',lines=[QuoteLine(description='Servicio',unit='proyecto',quantity=1,price=D('1000'),amount=D('1000'))]) for l in leads[:500]]
    db.session.add_all(quotes)
    db.session.flush()
    projects=[Project(quote_id=q.id,client_id=c.id,title='Proyecto '+str(i)) for i,(q,c) in enumerate(zip(quotes,clients))]
    db.session.add_all(projects)
    db.session.flush()
    db.session.add_all([ProjectTask(project_id=p.id,title='Entregable '+str(j)) for p in projects for j in range(5)])
    db.session.add_all([ProjectPayment(project_id=p.id,amount=D('200'),paid_on=today,reference='Simulacion '+str(j)) for p in projects for j in range(2)])
    links=[ConnectLink(code='business-'+str(i),client_id=c.id,kind='menu',title='Menu '+str(i),content='Producto | 100') for i,c in enumerate(clients)]
    db.session.add_all(links)
    db.session.flush()
    subs=[Subscription(client_id=c.id,connect_id=l.id,name='Menu',division='connect',amount=D('149'),months=1,due_date=today) for c,l in zip(clients[:150],links[:150])]
    db.session.add_all(subs)
    db.session.add_all([Expense(project_id=projects[i%200].id,division='media',category='materiales',description='Simulacion',amount=D('50'),paid_on=today) for i in range(300)])
    for i,c in enumerate(clients[:2]):
        account=ClientAccount(client_id=c.id,username='business-client-'+str(i),must_change=False)
        account.set_password('audit-password-123')
        db.session.add(account)
    db.session.commit()
    sid=subs[0].id
    qid=quotes[0].id
    pid=projects[0].id
    linkids=[l.id for l in links[:2]]
    counts=dict(prospectos=len(leads),clientes=len(clients),cotizaciones=len(quotes),proyectos=len(projects),entregables=1000,pagos=400,connect=len(links),suscripciones=len(subs),gastos=300)
    report['seed']=counts

web=app.test_client()
assert web.post('/acceso/',data={'username':'business-audit','password':'audit-password-123'}).status_code==302
pages=['/os/','/os/prospectos','/os/prospectos?page=50','/os/prospectos?q=Negocio+999','/os/cotizaciones','/os/cotizaciones?page=20','/os/clientes','/os/proyectos','/os/connect','/os/finanzas','/os/suscripciones']
report['pages']=[]
for path in pages:
    start=perf_counter()
    response=web.get(path)
    assert response.status_code==200,(path,response.status_code)
    report['pages'].append(dict(path=path,ms=round((perf_counter()-start)*1000,2)))
assert b'Negocio 999' in web.get('/os/prospectos?q=Negocio+999').data
pdf=web.get(f'/os/cotizaciones/{qid}/pdf')
assert pdf.status_code==200 and pdf.data.startswith(b'%PDF')
Path('audit-results').mkdir(exist_ok=True)
Path('audit-results/cotizacion-simulada.pdf').write_bytes(pdf.data)
data={'expected_due':today.isoformat(),'paid_on':today.isoformat(),'reference':'Renovacion audit'}
assert web.post(f'/os/suscripciones/{sid}/renovar',data=data).status_code==302
web.post(f'/os/suscripciones/{sid}/renovar',data=data)
with app.app_context():
    assert Renewal.query.filter_by(subscription_id=sid).count()==1
    assert db.session.get(Subscription,sid).due_date>today
web.post(f'/os/proyectos/{pid}/actualizar',data={'action':'payment','amount':'761','paid_on':today.isoformat(),'reference':'Exceso'})
with app.app_context():
    assert ProjectPayment.query.filter_by(project_id=pid).count()==2
contexts=[]
def capture(sender,template,context,**kwargs):
    if template.name=='admin/finanzas.html':
        contexts.append(context)
with template_rendered.connected_to(capture,app):
    assert web.get('/os/finanzas').status_code==200
assert contexts
c=contexts[-1]
assert c['income']==D('80149') and c['outflow']==D('15000') and c['receivable']==D('152000')
report['finance']={k:str(c[k]) for k in ('income','outflow','receivable')}
client=app.test_client()
client.post('/portal/acceso',data={'username':'business-client-0','password':'audit-password-123'})
assert client.get('/portal/').status_code==200
assert client.get('/portal/connect/'+str(linkids[0])).status_code==200
assert client.get('/portal/connect/'+str(linkids[1])).status_code==404
def visit(i):
    with app.test_client() as browser:
        return browser.get('/c/business-'+str(i%200)).status_code
start=perf_counter()
with ThreadPoolExecutor(max_workers=10) as pool:
    statuses=list(pool.map(visit,range(10000)))
assert all(s==200 for s in statuses)
with app.app_context():
    counts= db.session.query(ConnectLink.visits).filter(ConnectLink.code.like('business-%')).all()
    assert len(counts)==200 and all(v==50 for (v,) in counts)
report['visits']={'requests':10000,'errors':0,'seconds':round(perf_counter()-start,2)}
report['checks']=['PDF generated','duplicate renewal rejected','overpayment rejected','finance reconciled','client isolation','visit counts exact']
Path('audit-results/business.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
