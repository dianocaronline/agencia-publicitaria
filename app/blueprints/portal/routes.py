from flask import render_template, redirect, url_for, request, abort, flash, send_file
from flask_login import current_user, login_user, logout_user
from sqlalchemy import select
from app.extensions import db
from app.models import ClientAccount, Quote, Project, ConnectLink
from app.forms import LoginForm
from app.services.quotes import quote_pdf
from app.services.connect import parse_content
from . import bp

@bp.before_request
def protect():
    if request.endpoint == 'portal.login':
        return
    if not current_user.is_authenticated:
        return redirect(url_for('portal.login'))
    if not isinstance(current_user, ClientAccount) or not current_user.enabled:
        abort(403)
    if current_user.must_change and request.endpoint not in ('portal.password','portal.logout'):
        return redirect(url_for('portal.password'))

@bp.after_request
def private(response):
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Robots-Tag'] = 'noindex, nofollow'
    return response

@bp.route('/acceso', methods=['GET','POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        account = ClientAccount.query.filter_by(username=form.username.data.strip().lower()).first()
        if account and account.enabled and account.check_password(form.password.data):
            logout_user()
            login_user(account)
            return redirect(url_for('portal.panel'))
        flash('Usuario o contraseña incorrectos.')
    return render_template('form.html',form=form,titulo='Acceso de clientes EVOLUCIONÓ')

@bp.post('/salir')
def logout():
    logout_user()
    return redirect(url_for('portal.login'))

@bp.route('/password', methods=['GET','POST'])
def password():
    if request.method == 'POST':
        old = request.form.get('old','')
        new = request.form.get('new','')
        if len(old)<=256 and 12<=len(new)<=256 and new==request.form.get('confirm') and current_user.check_password(old) and new!=old:
            account = current_user._get_current_object()
            account.set_password(new)
            account.must_change=False
            account.session_version+=1
            db.session.commit()
            logout_user()
            login_user(account)
            return redirect(url_for('portal.panel'))
        flash('Revisa la contraseña actual y la nueva (12 a 256 caracteres, diferente de la anterior).')
    return render_template('portal/password.html')

@bp.get('/')
def panel():
    client=current_user.client
    quotes=Quote.query.filter_by(lead_id=client.lead_id).order_by(Quote.id.desc()).all()
    projects=Project.query.filter_by(client_id=client.id).order_by(Project.id.desc()).all()
    links=ConnectLink.query.filter_by(client_id=client.id).order_by(ConnectLink.id.desc()).all()
    return render_template('portal/panel.html',client=client,quotes=quotes,projects=projects,links=links)

@bp.get('/cotizaciones/<int:quote_id>/pdf')
def pdf(quote_id):
    q=Quote.query.filter_by(id=quote_id,lead_id=current_user.client.lead_id).first_or_404()
    return send_file(quote_pdf(q),mimetype='application/pdf',as_attachment=True,download_name=q.folio+'.pdf')

@bp.route('/connect/<int:link_id>',methods=['GET','POST'])
def connect(link_id):
    link=ConnectLink.query.filter_by(id=link_id,client_id=current_user.client_id,active=True).first_or_404()
    if link.kind not in ('menu','perfil'):
        abort(403)
    if request.method=='POST':
        description=request.form.get('description','').strip()
        content=request.form.get('content','').strip()
        try:
            if len(description)>3000 or len(content)>20000:
                raise ValueError('Contenido demasiado largo.')
            parse_content(link.kind,content)
            link.description,link.content=description,content
            db.session.commit()
            flash('Contenido actualizado.')
            return redirect(url_for('portal.panel'))
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc))
    return render_template('portal/connect.html',link=link)
