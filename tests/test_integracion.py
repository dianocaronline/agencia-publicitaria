import unittest
from unittest.mock import patch
from datetime import date
from app import create_app
from app.extensions import db
from app.models import Lead, Client, ClientAccount, ConnectLink
from app.services.subscriptions import advance_due

class IntegrationTest(unittest.TestCase):
    def setUp(self):
        with patch.dict('os.environ',{'ADMIN_USERNAME':'auditadmin','ADMIN_PASSWORD':'audit-password-123'}):
            self.app=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite:///:memory:','SECRET_KEY':'test-only','WTF_CSRF_ENABLED':False,'SESSION_COOKIE_SECURE':False})
        self.web=self.app.test_client()

    def test_public(self):
        for path in ['/', '/contacto','/paquetes','/portafolio','/robots.txt','/sitemap.xml','/google49143ae5087b7628.html']+['/servicios/'+s for s in ['media','tech','connect','ai','cloud']]:
            with self.subTest(path=path):
                self.assertEqual(self.web.get(path).status_code,200)
        self.assertEqual(self.web.get('/servicios/no-existe').status_code,404)

    def test_admin_pages(self):
        paths=['/os/','/os/prospectos','/os/catalogo','/os/cotizaciones','/os/clientes','/os/proyectos','/os/connect','/os/finanzas','/os/suscripciones','/os/contenidos','/os/ia']
        for path in paths:
            self.assertEqual(self.web.get(path).status_code,302)
        self.web.post('/acceso/',data={'username':'auditadmin','password':'audit-password-123'})
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(self.web.get(path).status_code,200)

    def test_client_isolation(self):
        with self.app.app_context():
            ids=[]
            for n in ['uno','dos']:
                lead=Lead(nombre=n,negocio=n,contacto='test@example.com',servicio='connect',mensaje='Prueba de aislamiento')
                db.session.add(lead)
                db.session.flush()
                client=Client(lead_id=lead.id,name=n,business=n,contact=lead.contacto)
                db.session.add(client)
                db.session.flush()
                account=ClientAccount(client_id=client.id,username=n,must_change=False)
                account.set_password('client-password-123')
                link=ConnectLink(code=n,client_id=client.id,kind='menu',title=n,content='Pollo | 100')
                db.session.add_all([account,link])
                db.session.flush()
                ids.append(link.id)
            db.session.commit()
        self.web.post('/portal/acceso',data={'username':'uno','password':'client-password-123'})
        self.assertEqual(self.web.get('/portal/').status_code,200)
        self.assertEqual(self.web.get('/os/').status_code,403)
        self.assertEqual(self.web.get('/portal/connect/'+str(ids[0])).status_code,200)
        self.assertEqual(self.web.get('/portal/connect/'+str(ids[1])).status_code,404)
        self.assertEqual(self.web.post('/portal/connect/'+str(ids[1]),data={'description':'Cambio','content':'Otro | 1'}).status_code,404)
        self.assertEqual(self.web.get('/c/uno').status_code,200)

    def test_dates(self):
        self.assertEqual(advance_due(date(2028,1,31),1),date(2028,2,29))

    def test_csrf(self):
        self.app.config['WTF_CSRF_ENABLED']=True
        self.assertEqual(self.web.post('/acceso/',data={'username':'auditadmin','password':'audit-password-123'}).status_code,400)
