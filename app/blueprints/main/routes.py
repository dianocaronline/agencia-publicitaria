from flask import render_template, redirect, url_for, flash
from app.extensions import db
from app.forms import ContactoForm
from app.models import Lead
from . import bp
@bp.get('/')
def inicio():
    return render_template('main/index.html')
@bp.route('/contacto', methods=['GET','POST'])
def contacto():
    form = ContactoForm()
    if form.validate_on_submit():
        if not form.sitio.data:
            db.session.add(Lead(**{k:getattr(form,k).data.strip() for k in ('nombre','negocio','contacto','servicio','mensaje')}))
            db.session.commit()
        flash('Recibimos tu solicitud. Gracias.')
        return redirect(url_for('main.contacto'))
    return render_template('form.html', form=form, titulo='Solicita un diagnóstico')
@bp.get('/salud')
def salud():
    return {'status':'ok','servicio':'evoluciono'}
