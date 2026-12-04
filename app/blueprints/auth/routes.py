from flask import render_template, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required
from app.forms import LoginForm
from app.models import User
from . import bp
@bp.route('/', methods=['GET','POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data.strip()).first()
        if user and user.is_active and user.check_password(form.password.data):
            login_user(user)
            return redirect(url_for('admin.panel'))
        flash('Usuario o contraseña incorrectos.')
    return render_template('form.html', form=form, titulo='Acceso EVOLUCIONÓ OS')
@bp.post('/salir')
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.inicio'))
