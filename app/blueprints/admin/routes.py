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

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from flask import send_file
from app.models import Quote, QuoteLine
from app.services.quotes import money, totals, quote_pdf

@bp.get('/cotizaciones')
def cotizaciones():
    page = Quote.query.order_by(Quote.id.desc()).paginate(page=max(1,request.args.get('page',1,type=int)),per_page=25,error_out=False)
    return render_template('admin/cotizaciones.html', page=page)

@bp.route('/cotizaciones/nueva', methods=['GET','POST'])
def nueva_cotizacion():
    products = CatalogProduct.query.filter_by(active=True).order_by(CatalogProduct.position).all()
    leads = Lead.query.order_by(Lead.id.desc()).all()
    if request.method == 'POST':
        try:
            lead = db.session.get(Lead, int(request.form.get('lead_id','')))
            if not lead:
                raise ValueError('Selecciona un prospecto.')
            valid = date.fromisoformat(request.form.get('valid_until',''))
            if valid < date.today():
                raise ValueError('La vigencia no puede estar vencida.')
            discount = money(Decimal(request.form.get('discount','0')))
            rate = money(Decimal(request.form.get('tax_rate','0')))
            ids = request.form.getlist('product_id')
            quantities = request.form.getlist('quantity')
            prices = request.form.getlist('price')
            if not len(ids)==len(quantities)==len(prices) or len(ids)>30:
                raise ValueError('Conceptos inválidos.')
            available = {p.id:p for p in products}
            lines = []
            for pid, qty, price in zip(ids, quantities, prices):
                if not pid:
                    continue
                product = available.get(pid)
                if not product:
                    raise ValueError('Producto no disponible.')
                quantity = int(qty)
                unit_price = money(Decimal(price)) if price.strip() else product.price
                if not 1<=quantity<=10000 or unit_price is None or not unit_price.is_finite() or not 0<=unit_price<=Decimal('99999999'):
                    raise ValueError('Revisa cantidades y precios.')
                lines.append(QuoteLine(description=product.name,unit=product.unit,quantity=quantity,price=unit_price,amount=money(unit_price*quantity)))
            if not lines or not discount.is_finite() or not rate.is_finite():
                raise ValueError('Agrega al menos un concepto y revisa los importes.')
            subtotal,tax,total = totals(lines,discount,rate)
            q = Quote(lead_id=lead.id,customer=lead.nombre,business=lead.negocio,contact=lead.contacto,valid_until=valid,subtotal=subtotal,discount=discount,tax_rate=rate,tax=tax,total=total,notes=request.form.get('notes','')[:3000],lines=lines)
            db.session.add(q)
            db.session.commit()
            return redirect(url_for('admin.ver_cotizacion',quote_id=q.id))
        except (ValueError, InvalidOperation, OverflowError) as exc:
            db.session.rollback()
            flash(str(exc) if isinstance(exc,ValueError) else 'Importes inválidos.')
    return render_template('admin/nueva_cotizacion.html',products=products,leads=leads,selected=request.args.get('lead_id',type=int),valid=(date.today()+timedelta(days=15)).isoformat())

@bp.get('/cotizaciones/<int:quote_id>')
def ver_cotizacion(quote_id):
    return render_template('admin/ver_cotizacion.html',q=db.get_or_404(Quote,quote_id))

@bp.get('/cotizaciones/<int:quote_id>/pdf')
def descargar_cotizacion(quote_id):
    q=db.get_or_404(Quote,quote_id)
    return send_file(quote_pdf(q),mimetype='application/pdf',as_attachment=True,download_name=q.folio+'.pdf')
