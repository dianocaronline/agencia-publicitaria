from flask import render_template, redirect, url_for, flash, Response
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

@bp.get('/robots.txt')
def robots():
    return Response('User-agent: *\nDisallow: /os/\nSitemap: https://evoluciono.net/sitemap.xml\n', mimetype='text/plain')

@bp.get('/sitemap.xml')
def sitemap():
    return Response('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://evoluciono.net/</loc></url><url><loc>https://evoluciono.net/contacto</loc></url></urlset>', mimetype='application/xml')

@bp.get('/google49143ae5087b7628.html')
def google_verification():
    from flask import current_app
    return current_app.send_static_file('google49143ae5087b7628.html')
