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
    return render_template('main/paquetes.html', offers=public_catalog(), divisions=DIVISIONS)

@bp.get('/portafolio')
def portafolio():
    works = db.session.query(PortfolioItem.id, PortfolioItem.title, PortfolioItem.division, PortfolioItem.description, PortfolioItem.alt, PortfolioItem.video_url, PortfolioItem.image.isnot(None).label('has_image')).filter(PortfolioItem.published.is_(True),PortfolioItem.authorized.is_(True)).order_by(PortfolioItem.id.desc()).limit(60).all()
    return render_template('main/portafolio.html', divisions=DIVISIONS.values(), works=works)

from app.models import ConnectLink
from app.services.connect import parse_content, valid_destination

@bp.get('/c/<code>')
def connect_public(code):
    link = ConnectLink.query.filter_by(code=code,active=True).first_or_404()
    if link.kind=='enlace' and not valid_destination(link.destination):
        abort(404)
    db.session.query(ConnectLink).filter_by(id=link.id,active=True).update({ConnectLink.visits:ConnectLink.visits+1},synchronize_session=False)
    db.session.commit()
    if link.kind=='enlace':
        response = redirect(link.destination,code=302)
    else:
        response = Response(render_template('main/connect_public.html',link=link,rows=parse_content(link.kind,link.content)),mimetype='text/html')
    response.headers['Cache-Control']='no-store'
    response.headers['X-Robots-Tag']='noindex, nofollow'
    return response

from app.models import SiteImage, PortfolioItem
from sqlalchemy.orm import defer
from app.services.media import SLOTS

@bp.app_context_processor
def site_media():
    alts=dict(db.session.query(SiteImage.slot,SiteImage.alt).all())
    def picture(slot):
        return url_for('main.site_image',slot=slot)
    return dict(site_picture=picture,site_alts=alts)

@bp.get('/imagen/<slot>')
def site_image(slot):
    if slot not in SLOTS:
        abort(404)
    item=db.session.get(SiteImage,slot)
    if item is None:
        return redirect(url_for('static',filename='publicidad/'+slot+'.webp'),code=302)
    return Response(item.data,mimetype='image/webp',headers={'Cache-Control':'no-cache','X-Content-Type-Options':'nosniff'})

@bp.get('/portafolio/<int:item_id>/imagen')
def portfolio_image(item_id):
    item=PortfolioItem.query.filter_by(id=item_id,published=True,authorized=True).first_or_404()
    if not item.image:
        abort(404)
    return Response(item.image,mimetype='image/webp',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
