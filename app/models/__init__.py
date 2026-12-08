from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_active_admin = db.Column(db.Boolean, default=True, nullable=False)
    @property
    def is_active(self):
        return self.is_active_admin
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
class Lead(db.Model):
    __tablename__ = 'leads'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    negocio = db.Column(db.String(150), nullable=False)
    contacto = db.Column(db.String(150), nullable=False)
    servicio = db.Column(db.String(50), nullable=False)
    mensaje = db.Column(db.Text, nullable=False)
    estado = db.Column(db.String(20), default='nuevo', nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

class CatalogProduct(db.Model):
    __tablename__ = 'catalog_products'
    id = db.Column(db.String(80), primary_key=True)
    division = db.Column(db.String(20), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    price = db.Column(db.Numeric(12,2), nullable=True)
    unit = db.Column(db.String(50), nullable=False)
    features = db.Column(db.Text, nullable=False)
    is_package = db.Column(db.Boolean, nullable=False, default=False)
    active = db.Column(db.Boolean, nullable=False, default=True)
    position = db.Column(db.Integer, nullable=False, default=100)

    def public_data(self):
        return dict(id=self.id, division=self.division, name=self.name,
                    price=(format(self.price, ',.2f').removesuffix('.00') if self.price is not None else ''),
                    unit=self.unit, features=self.features.splitlines(), is_package=self.is_package)
