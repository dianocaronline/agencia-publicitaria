import os
import unittest
from datetime import date
from concurrent.futures import ThreadPoolExecutor
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from app import create_app
from app.extensions import db
from app.models import Lead, Client, ConnectLink

@unittest.skipUnless(os.getenv('AUDIT_POSTGRES_URL'), 'Requires disposable PostgreSQL')
class PostgresAudit(unittest.TestCase):
    def test_database_and_concurrency(self):
        uri=os.environ['AUDIT_POSTGRES_URL']
        if not uri.startswith('postgresql+psycopg://audit:audit@127.0.0.1:5432/evoluciono_audit'):
            self.fail('Only disposable local audit database allowed')
        app=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':uri,'SECRET_KEY':'audit-only','SESSION_COOKIE_SECURE':False})
        with app.app_context():
            self.assertEqual(db.engine.dialect.name,'postgresql')
            self.assertEqual(db.session.execute(text('SELECT 1')).scalar(),1)
            lead=Lead(nombre='Audit',negocio='Audit',contacto='audit@example.com',servicio='connect',mensaje='Audit')
            db.session.add(lead)
            db.session.flush()
            client=Client(lead_id=lead.id,name='Audit',business='Audit',contact='audit@example.com')
            db.session.add(client)
            db.session.flush()
            link=ConnectLink(code='audit-concurrency',client_id=client.id,kind='menu',title='Audit',content='Producto | 10')
            db.session.add(link)
            db.session.commit()
            db.session.add(ConnectLink(code='audit-concurrency',kind='menu',title='Duplicate'))
            with self.assertRaises(IntegrityError):
                db.session.commit()
            db.session.rollback()
        def visit(_):
            with app.test_client() as web:
                return web.get('/c/audit-concurrency').status_code
        with ThreadPoolExecutor(max_workers=5) as pool:
            self.assertEqual(list(pool.map(visit,range(50))),[200]*50)
        with app.app_context():
            self.assertEqual(ConnectLink.query.filter_by(code='audit-concurrency').one().visits,50)
