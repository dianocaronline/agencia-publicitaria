import os
import secrets
import click
from flask import Flask, render_template, request
from .extensions import db, login_manager, migrate, csrf

def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object('config.Config')
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)
    if not app.config['SECRET_KEY']:
        app.config['SECRET_KEY'] = secrets.token_hex(32)
        app.logger.warning('Configure SECRET_KEY for persistent sessions.')
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    migrate.init_app(app, db)
    csrf.init_app(app)
    from .models import User, Lead, ClientAccount
    @login_manager.user_loader
    def cargar_usuario(user_id):
        try:
            if user_id.startswith('client:'):
                _, account_id, version = user_id.split(':')
                account = db.session.get(ClientAccount, int(account_id))
                return account if account and account.enabled and account.session_version == int(version) else None
            user = db.session.get(User, int(user_id))
            return user if user and user.is_active else None
        except (TypeError, ValueError):
            return None
    from .blueprints.main import bp as main_bp
    from .blueprints.auth import bp as auth_bp
    from .blueprints.admin import bp as admin_bp
    from .blueprints.portal import bp as portal_bp
    for bp in (main_bp, auth_bp, admin_bp, portal_bp):
        app.register_blueprint(bp)
    @app.cli.command('init-db')
    def init_db():
        db.create_all()
        click.echo('Base de datos preparada.')
    @app.cli.command('create-admin')
    @click.option('--username', prompt=True)
    @click.password_option()
    def create_admin(username, password):
        if len(password) < 12 or User.query.filter_by(username=username).first():
            raise click.ClickException('Usuario existente o contraseña menor de 12 caracteres.')
        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
    with app.app_context():
        db.create_all()
        from .services.bootstrap import bootstrap_admin
        bootstrap_admin(app)
        from .services.catalog import seed_catalog
        seed_catalog()
    @app.after_request
    def security_headers(response):
        response.headers.setdefault('X-Content-Type-Options','nosniff')
        response.headers.setdefault('X-Frame-Options','DENY')
        response.headers.setdefault('Referrer-Policy','strict-origin-when-cross-origin')
        if request.path.startswith(('/acceso/','/portal/','/os/')):
            response.headers['Cache-Control']='no-store'
        return response
    return app
