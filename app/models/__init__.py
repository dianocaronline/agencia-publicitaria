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

class Quote(db.Model):
    __tablename__ = 'quotes'
    id = db.Column(db.Integer, primary_key=True)
    lead_id = db.Column(db.Integer, db.ForeignKey('leads.id'), nullable=False)
    customer = db.Column(db.String(120), nullable=False)
    business = db.Column(db.String(150), nullable=False)
    contact = db.Column(db.String(150), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    valid_until = db.Column(db.Date, nullable=False)
    subtotal = db.Column(db.Numeric(16,2), nullable=False)
    discount = db.Column(db.Numeric(16,2), nullable=False)
    tax_rate = db.Column(db.Numeric(5,2), nullable=False)
    tax = db.Column(db.Numeric(16,2), nullable=False)
    total = db.Column(db.Numeric(16,2), nullable=False)
    notes = db.Column(db.Text, nullable=False)
    lines = db.relationship('QuoteLine', cascade='all, delete-orphan', order_by='QuoteLine.id')
    @property
    def folio(self):
        return f'EV-COT-{self.id:06d}'

class QuoteLine(db.Model):
    __tablename__ = 'quote_lines'
    id = db.Column(db.Integer, primary_key=True)
    quote_id = db.Column(db.Integer, db.ForeignKey('quotes.id'), nullable=False)
    description = db.Column(db.String(200), nullable=False)
    unit = db.Column(db.String(50), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Numeric(12,2), nullable=False)
    amount = db.Column(db.Numeric(16,2), nullable=False)

class Client(db.Model):
    __tablename__ = 'clients'
    id = db.Column(db.Integer, primary_key=True)
    lead_id = db.Column(db.Integer, db.ForeignKey('leads.id'), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    business = db.Column(db.String(150), nullable=False)
    contact = db.Column(db.String(150), nullable=False)

class Project(db.Model):
    __tablename__ = 'projects'
    id = db.Column(db.Integer, primary_key=True)
    quote_id = db.Column(db.Integer, db.ForeignKey('quotes.id'), unique=True, nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='pendiente')
    due_date = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    client = db.relationship('Client')
    quote = db.relationship('Quote')
    tasks = db.relationship('ProjectTask', order_by='ProjectTask.id')
    payments = db.relationship('ProjectPayment', order_by='ProjectPayment.id')

class ProjectTask(db.Model):
    __tablename__ = 'project_tasks'
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    done = db.Column(db.Boolean, nullable=False, default=False)

class ProjectPayment(db.Model):
    __tablename__ = 'project_payments'
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    amount = db.Column(db.Numeric(16,2), nullable=False)
    paid_on = db.Column(db.Date, nullable=False)
    reference = db.Column(db.String(200), nullable=False)

class ConnectLink(db.Model):
    __tablename__ = 'connect_links'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(40), unique=True, nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=True)
    kind = db.Column(db.String(20), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False, default='')
    destination = db.Column(db.String(2000), nullable=False, default='')
    content = db.Column(db.Text, nullable=False, default='')
    active = db.Column(db.Boolean, nullable=False, default=True)
    visits = db.Column(db.BigInteger, nullable=False, default=0)
    client = db.relationship('Client')

class ClientAccount(UserMixin, db.Model):
    __tablename__ = 'client_accounts'
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), unique=True, nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    enabled = db.Column(db.Boolean, nullable=False, default=True)
    must_change = db.Column(db.Boolean, nullable=False, default=True)
    session_version = db.Column(db.Integer, nullable=False, default=1)
    client = db.relationship('Client')
    is_active_admin = False
    @property
    def is_active(self):
        return self.enabled
    def get_id(self):
        return f'client:{self.id}:{self.session_version}'
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Expense(db.Model):
    __tablename__ = 'expenses'
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=True)
    division = db.Column(db.String(20), nullable=False)
    category = db.Column(db.String(40), nullable=False)
    description = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Numeric(16,2), nullable=False)
    paid_on = db.Column(db.Date, nullable=False)
    project = db.relationship('Project')

class Subscription(db.Model):
    __tablename__ = 'subscriptions'
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=False)
    connect_id = db.Column(db.Integer, db.ForeignKey('connect_links.id'), nullable=True)
    name = db.Column(db.String(150), nullable=False)
    division = db.Column(db.String(20), nullable=False)
    amount = db.Column(db.Numeric(12,2), nullable=False)
    months = db.Column(db.Integer, nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    active = db.Column(db.Boolean, nullable=False, default=True)
    client = db.relationship('Client')
    link = db.relationship('ConnectLink')

class Renewal(db.Model):
    __tablename__ = 'subscription_renewals'
    id = db.Column(db.Integer, primary_key=True)
    subscription_id = db.Column(db.Integer, db.ForeignKey('subscriptions.id'), nullable=False)
    previous_due = db.Column(db.Date, nullable=False)
    next_due = db.Column(db.Date, nullable=False)
    amount = db.Column(db.Numeric(12,2), nullable=False)
    paid_on = db.Column(db.Date, nullable=False)
    reference = db.Column(db.String(200), nullable=False)
    __table_args__ = (db.UniqueConstraint('subscription_id','previous_due'),)

class SiteImage(db.Model):
    __tablename__ = 'site_images'
    slot = db.Column(db.String(20), primary_key=True)
    data = db.Column(db.LargeBinary, nullable=False)
    alt = db.Column(db.String(200), nullable=False)

class PortfolioItem(db.Model):
    __tablename__ = 'portfolio_items'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    division = db.Column(db.String(20), nullable=False)
    description = db.Column(db.Text, nullable=False)
    video_url = db.Column(db.String(2000), nullable=False, default='')
    image = db.Column(db.LargeBinary, nullable=True)
    alt = db.Column(db.String(200), nullable=False, default='')
    published = db.Column(db.Boolean, nullable=False, default=False)
    authorized = db.Column(db.Boolean, nullable=False, default=False)

    @property
    def has_image(self):
        return self.image is not None

class AIDraft(db.Model):
    __tablename__ = 'ai_drafts'
    id = db.Column(db.Integer, primary_key=True)
    kind = db.Column(db.String(30), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    brief = db.Column(db.Text, nullable=False)
    output = db.Column(db.Text, nullable=False)
    model = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)
