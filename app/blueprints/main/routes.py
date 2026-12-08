from flask import render_template, redirect, url_for, flash, Response, request, abort
from app.extensions import db
from app.forms import ContactoForm
from app.models import Lead
from . import bp
from .divisions import DIVISIONS
from app.services.catalog import public_catalog
@bp.get('/')
def inicio():
    return render_template('main/index.html')
@bp.route('/contacto', methods=['GET','POST'])
def contacto():
    form = ContactoForm()
    if request.method == 'GET' and request.args.get('servicio') in DIVISIONS:
        form.servicio.data = request.args['servicio']
    if request.method == 'GET':
        product = next((p for p in public_catalog() if p['id'] == request.args.get('producto')), None)
        if product:
            form.servicio.data = product['division']
            form.mensaje.data = 'Me interesa: ' + product['name'] + '. Solicito información y cotización.'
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
    paths = [url_for('main.inicio'), url_for('main.contacto'), url_for('main.paquetes'), url_for('main.portafolio')] + [url_for('main.division', slug=slug) for slug in DIVISIONS]
    urls = ''.join(f'<url><loc>https://evoluciono.net{path}</loc></url>' for path in paths)
    return Response('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + urls + '</urlset>', mimetype='application/xml')

@bp.get('/google49143ae5087b7628.html')
def google_verification():
    from flask import current_app
    return current_app.send_static_file('google49143ae5087b7628.html')

@bp.get('/servicios/<slug>')
def division(slug):
    item = DIVISIONS.get(slug)
    if item is None:
        abort(404)
    return render_template('main/division.html', division=item, divisions=DIVISIONS.values(), offers=[p for p in public_catalog() if p['division'] == slug])

@bp.get('/paquetes')
def paquetes():
    return render_template('main/paquetes.html', offers=list(CATALOG.values()), divisions=DIVISIONS)

@bp.get('/portafolio')
def portafolio():
    return render_template('main/portafolio.html', divisions=DIVISIONS.values())
