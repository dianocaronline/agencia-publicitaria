from flask import render_template, redirect, url_for, abort, request, flash
from flask_login import login_required, current_user
from sqlalchemy import or_
from app.extensions import db
from app.models import Lead
from app.forms import EstadoForm
from . import bp

STATES = ('nuevo','contactado','propuesta','cerrado','descartado')

@bp.before_request
@login_required
def proteger():
    if not current_user.is_active_admin:
        abort(403)

@bp.get('/')
def panel():
    counts = dict(db.session.query(Lead.estado, db.func.count(Lead.id)).group_by(Lead.estado).all())
    return render_template('admin/panel.html', counts=counts, total=sum(counts.values()), leads=Lead.query.order_by(Lead.created_at.desc()).limit(8).all())

@bp.get('/prospectos')
def prospectos():
    q = request.args.get('q','').strip()[:150]
    estado = request.args.get('estado','')
    query = Lead.query
    if q:
        query = query.filter(or_(Lead.nombre.ilike('%'+q+'%'), Lead.negocio.ilike('%'+q+'%'), Lead.contacto.ilike('%'+q+'%')))
    if estado in STATES:
        query = query.filter_by(estado=estado)
    pagination = query.order_by(Lead.created_at.desc(), Lead.id.desc()).paginate(page=max(1,request.args.get('page',1,type=int)),per_page=20,error_out=False)
    return render_template('admin/prospectos.html', leads=pagination.items, pagination=pagination, q=q, estado=estado, states=STATES)

@bp.route('/lead/<int:lead_id>', methods=['GET','POST'])
def detalle(lead_id):
    lead = db.get_or_404(Lead, lead_id)
    form = EstadoForm(obj=lead)
    if form.validate_on_submit():
        lead.estado = form.estado.data
        db.session.commit()
        flash('Estado actualizado.')
        return redirect(url_for('admin.detalle',lead_id=lead.id))
    return render_template('admin/detalle.html', lead=lead, form=form)

from uuid import uuid4
from app.models import CatalogProduct
from app.forms import CatalogForm

@bp.get('/catalogo')
def catalogo():
    products = CatalogProduct.query.order_by(CatalogProduct.position, CatalogProduct.id).all()
    return render_template('admin/catalogo.html', products=products)

@bp.route('/catalogo/nuevo', methods=['GET','POST'])
@bp.route('/catalogo/<product_id>/editar', methods=['GET','POST'])
def editar_producto(product_id=None):
    product = db.get_or_404(CatalogProduct, product_id) if product_id else None
    form = CatalogForm(obj=product)
    if form.validate_on_submit():
        if product is None:
            product = CatalogProduct(id=uuid4().hex)
            db.session.add(product)
        for field in ('division','name','price','unit','features','is_package','active','position'):
            setattr(product, field, getattr(form, field).data)
        db.session.commit()
        flash('Producto guardado. El sitio comercial refleja el cambio.')
        return redirect(url_for('admin.catalogo'))
    return render_template('admin/producto.html', form=form, product=product)
