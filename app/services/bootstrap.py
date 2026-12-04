import os
from sqlalchemy.exc import IntegrityError
from app.extensions import db
from app.models import User

def bootstrap_admin(app):
    username = os.getenv('ADMIN_USERNAME', '').strip()
    password = os.getenv('ADMIN_PASSWORD', '')
    if not username and not password:
        return
    if not username or len(username) > 80 or len(password) < 12 or len(password) > 256:
        app.logger.warning('Configuracion inicial de administrador invalida.')
        return
    if User.query.first() is not None:
        return
    user = User(username=username)
    user.set_password(password)
    db.session.add(user)
    try:
        db.session.commit()
        app.logger.info('Administrador inicial creado. Retire ADMIN_USERNAME y ADMIN_PASSWORD.')
    except IntegrityError:
        db.session.rollback()
        if not User.query.filter_by(username=username).first():
            raise
