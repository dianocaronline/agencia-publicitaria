import unittest
from unittest.mock import patch
from app import create_app
from app.extensions import db
from app.models import User, Lead

class OSTest(unittest.TestCase):
    def setUp(self):
        with patch.dict('os.environ', {'ADMIN_USERNAME':'testadmin','ADMIN_PASSWORD':'test-password-123'}):
            self.app = create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite:///:memory:','SECRET_KEY':'test-only','WTF_CSRF_ENABLED':False,'SESSION_COOKIE_SECURE':False})
        self.client = self.app.test_client()
    def test_admin_and_crm(self):
        self.assertEqual(self.client.get('/os/').status_code,302)
        with self.app.app_context():
            user = User.query.one()
            self.assertTrue(user.check_password('test-password-123'))
            db.session.add(Lead(nombre='Prueba',negocio='Agencia',contacto='test@example.com',servicio='media',mensaje='Mensaje de prueba'))
            db.session.commit()
            lead_id = Lead.query.one().id
        self.assertEqual(self.client.post('/acceso/',data={'username':'testadmin','password':'test-password-123'}).status_code,302)
        self.assertEqual(self.client.get('/os/').status_code,200)
        self.assertIn(b'Agencia',self.client.get('/os/prospectos?q=Agencia').data)
        self.assertEqual(self.client.post(f'/os/lead/{lead_id}',data={'estado':'contactado'}).status_code,302)
        with self.app.app_context():
            self.assertEqual(db.session.get(Lead,lead_id).estado,'contactado')
    def test_bootstrap_no_overwrite(self):
        from app.services.bootstrap import bootstrap_admin
        with self.app.app_context(), patch.dict('os.environ',{'ADMIN_USERNAME':'other','ADMIN_PASSWORD':'another-password-123'}):
            bootstrap_admin(self.app)
            self.assertEqual(User.query.count(),1)
