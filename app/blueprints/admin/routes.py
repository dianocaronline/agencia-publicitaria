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

from app.models import Client, Project, ProjectTask, ProjectPayment
from sqlalchemy.exc import IntegrityError

PROJECT_STATES = ('pendiente','en_proceso','revision','entregado','cancelado')

@bp.get('/clientes')
def clientes():
    return render_template('admin/clientes.html', clients=Client.query.order_by(Client.id.desc()).all())

@bp.get('/proyectos')
def proyectos():
    return render_template('admin/proyectos.html', projects=Project.query.order_by(Project.id.desc()).all())

@bp.post('/cotizaciones/<int:quote_id>/aceptar')
def aceptar_cotizacion(quote_id):
    q = db.get_or_404(Quote, quote_id)
    existing = Project.query.filter_by(quote_id=q.id).first()
    if existing:
        return redirect(url_for('admin.proyecto',project_id=existing.id))
    if q.valid_until < date.today():
        flash('Cotización vencida. Genera una nueva antes de aceptar.')
        return redirect(url_for('admin.ver_cotizacion',quote_id=q.id))
    if request.form.get('confirmar') != 'si':
        abort(400)
    try:
        lead = db.session.get(Lead,q.lead_id)
        client = Client.query.filter_by(lead_id=q.lead_id).first()
        if client is None:
            client = Client(lead_id=q.lead_id,name=q.customer,business=q.business,contact=q.contact)
            db.session.add(client)
            db.session.flush()
        project = Project(quote_id=q.id,client_id=client.id,title=('Proyecto '+q.folio+' / '+q.business)[:200])
        db.session.add(project)
        db.session.flush()
        for line in q.lines:
            db.session.add(ProjectTask(project_id=project.id,title=(line.description+' × '+str(line.quantity))[:200]))
        lead.estado = 'cerrado'
        db.session.commit()
        return redirect(url_for('admin.proyecto',project_id=project.id))
    except IntegrityError:
        db.session.rollback()
        flash('La operación no se completó. Revisa si el proyecto ya existe.')
        return redirect(url_for('admin.ver_cotizacion',quote_id=q.id))

@bp.get('/proyectos/<int:project_id>')
def proyecto(project_id):
    p = db.get_or_404(Project,project_id)
    paid = sum((x.amount for x in p.payments),Decimal('0'))
    return render_template('admin/proyecto.html',p=p,paid=paid,balance=p.quote.total-paid,states=PROJECT_STATES,today=date.today().isoformat())

@bp.post('/proyectos/<int:project_id>/actualizar')
def actualizar_proyecto(project_id):
    p = db.get_or_404(Project,project_id)
    action = request.form.get('action')
    try:
        if action == 'status':
            status = request.form.get('status')
            title = request.form.get('title','').strip()
            if status not in PROJECT_STATES or not title or len(title)>200:
                raise ValueError('Datos de proyecto inválidos.')
            due = request.form.get('due_date','')
            p.due_date = date.fromisoformat(due) if due else None
            p.title,p.status = title,status
        elif action == 'task':
            title = request.form.get('title','').strip()
            if not title or len(title)>200:
                raise ValueError('Actividad inválida.')
            db.session.add(ProjectTask(project_id=p.id,title=title))
        elif action == 'toggle':
            task = ProjectTask.query.filter_by(id=request.form.get('task_id',type=int),project_id=p.id).first_or_404()
            task.done = request.form.get('done') == '1'
        elif action == 'payment':
            # Serialize payments for this project on PostgreSQL.
            p = Project.query.filter_by(id=p.id).with_for_update().one()
            amount = money(Decimal(request.form.get('amount','')))
            paid_on = date.fromisoformat(request.form.get('paid_on',''))
            paid = db.session.query(db.func.sum(ProjectPayment.amount)).filter_by(project_id=p.id).scalar() or Decimal('0')
            reference = request.form.get('reference','').strip()
            if not amount.is_finite() or not 0<amount<=p.quote.total-paid or paid_on>date.today() or not reference or len(reference)>200:
                raise ValueError('Revisa importe, fecha y referencia. No se permite superar el saldo.')
            db.session.add(ProjectPayment(project_id=p.id,amount=amount,paid_on=paid_on,reference=reference))
        else:
            abort(400)
        db.session.commit()
        flash('Proyecto actualizado.')
    except (ValueError,InvalidOperation,OverflowError) as exc:
        db.session.rollback()
        flash(str(exc) if isinstance(exc,ValueError) else 'Importe inválido.')
    return redirect(url_for('admin.proyecto',project_id=project_id))

from app.models import ConnectLink
from app.services.connect import valid_destination, parse_content
from secrets import token_urlsafe
from io import BytesIO

@bp.get('/connect')
def connect():
    return render_template('admin/connect.html', links=ConnectLink.query.order_by(ConnectLink.id.desc()).all())

@bp.route('/connect/nuevo',methods=['GET','POST'])
@bp.route('/connect/<int:link_id>/editar',methods=['GET','POST'])
def editar_connect(link_id=None):
    link = db.get_or_404(ConnectLink,link_id) if link_id else None
    if request.method=='POST':
        try:
            kind=request.form.get('kind')
            title=request.form.get('title','').strip()
            description=request.form.get('description','').strip()
            destination=request.form.get('destination','').strip()
            content=request.form.get('content','').strip()
            client_id=request.form.get('client_id',type=int)
            if kind not in ('enlace','perfil','menu') or not title or len(title)>150 or len(description)>3000 or len(content)>20000 or len(destination)>2000:
                raise ValueError('Revisa los datos del producto.')
            if client_id and not db.session.get(Client,client_id):
                raise ValueError('Cliente inválido.')
            if kind=='enlace':
                if not valid_destination(destination):
                    raise ValueError('Introduce una dirección HTTP o HTTPS válida.')
            else:
                parse_content(kind,content)
            if link is None:
                link=ConnectLink(code=token_urlsafe(12))
                db.session.add(link)
            link.kind,link.title,link.description=kind,title,description
            link.destination,link.content,link.client_id=destination,content,client_id
            link.active=request.form.get('active')=='1'
            db.session.commit()
            flash('Producto Connect guardado.')
            return redirect(url_for('admin.connect'))
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc))
    return render_template('admin/connect_edit.html',link=link,clients=Client.query.order_by(Client.business).all())

@bp.get('/connect/<int:link_id>/qr')
def connect_qr(link_id):
    import qrcode
    link=db.get_or_404(ConnectLink,link_id)
    qr=qrcode.QRCode(box_size=12,border=4,error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data('https://evoluciono.net'+url_for('main.connect_public',code=link.code))
    qr.make(fit=True)
    buffer=BytesIO()
    qr.make_image(fill_color='black',back_color='white').save(buffer,format='PNG')
    buffer.seek(0)
    return send_file(buffer,mimetype='image/png',as_attachment=True,download_name='EV-CONNECT-'+link.code+'.png')

from app.models import ClientAccount

@bp.route('/clientes/<int:client_id>/acceso',methods=['GET','POST'])
def acceso_cliente(client_id):
    client=db.get_or_404(Client,client_id)
    account=ClientAccount.query.filter_by(client_id=client.id).first()
    if request.method=='POST':
        username=request.form.get('username','').strip().lower()
        password=request.form.get('password','')
        enabled=request.form.get('enabled')=='1'
        if not username or len(username)>80 or (password and not 12<=len(password)<=256) or (account is None and not password):
            flash('Usuario requerido y contraseña inicial de 12 a 256 caracteres.')
        else:
            try:
                if account is None:
                    account=ClientAccount(client_id=client.id,session_version=1)
                    db.session.add(account)
                else:
                    account.session_version+=1
                account.username,account.enabled=username,enabled
                if password:
                    account.set_password(password)
                    account.must_change=True
                db.session.commit()
                flash('Acceso actualizado.')
                return redirect(url_for('admin.clientes'))
            except IntegrityError:
                db.session.rollback()
                flash('Usuario duplicado o cuenta ya existente.')
                account=ClientAccount.query.filter_by(client_id=client.id).first()
    return render_template('admin/acceso_cliente.html',client=client,account=account)

from app.models import Expense
from sqlalchemy import func

EXPENSE_CATEGORIES = ('infraestructura','publicidad','materiales','transporte','servicios','equipo','otros')
FINANCE_DIVISIONS = ('media','tech','connect','ai','cloud','general')

@bp.get('/finanzas')
def finanzas():
    today = date.today()
    try:
        start = date.fromisoformat(request.args.get('desde',today.replace(day=1).isoformat()))
        end = date.fromisoformat(request.args.get('hasta',today.isoformat()))
        if start>end:
            raise ValueError()
    except ValueError:
        abort(400)
    income = db.session.query(func.sum(ProjectPayment.amount)).filter(ProjectPayment.paid_on.between(start,end)).scalar() or Decimal('0')
    expenses = Expense.query.filter(Expense.paid_on.between(start,end)).order_by(Expense.paid_on.desc(),Expense.id.desc()).all()
    income += db.session.query(func.sum(Renewal.amount)).filter(Renewal.paid_on.between(start,end)).scalar() or Decimal('0')
    outflow = sum((e.amount for e in expenses),Decimal('0'))
    paid_by_project = dict(db.session.query(ProjectPayment.project_id,func.sum(ProjectPayment.amount)).group_by(ProjectPayment.project_id).all())
    costs_by_project = dict(db.session.query(Expense.project_id,func.sum(Expense.amount)).filter(Expense.project_id.isnot(None)).group_by(Expense.project_id).all())
    rows = []
    for p in Project.query.all():
        paid = paid_by_project.get(p.id,Decimal('0'))
        costs = costs_by_project.get(p.id,Decimal('0'))
        rows.append(dict(project=p,paid=paid,costs=costs,balance=p.quote.total-paid,net=paid-costs))
    receivable = sum((r['balance'] for r in rows if r['project'].status!='cancelado'),Decimal('0'))
    by_division = {d:sum((e.amount for e in expenses if e.division==d),Decimal('0')) for d in FINANCE_DIVISIONS}
    return render_template('admin/finanzas.html',start=start,end=end,income=income,outflow=outflow,receivable=receivable,rows=rows,expenses=expenses,by_division=by_division)

@bp.route('/finanzas/gastos/nuevo',methods=['GET','POST'])
def nuevo_gasto():
    projects = Project.query.order_by(Project.id.desc()).all()
    if request.method=='POST':
        try:
            amount=money(Decimal(request.form.get('amount','')))
            paid_on=date.fromisoformat(request.form.get('paid_on',''))
            category=request.form.get('category')
            division=request.form.get('division')
            description=request.form.get('description','').strip()
            raw_project=request.form.get('project_id','')
            project_id=int(raw_project) if raw_project else None
            if not amount.is_finite() or not 0<amount<=Decimal('999999999999') or paid_on>date.today() or category not in EXPENSE_CATEGORIES or division not in FINANCE_DIVISIONS or not description or len(description)>200 or (project_id is not None and not db.session.get(Project,project_id)):
                raise ValueError('Revisa los datos del gasto.')
            db.session.add(Expense(project_id=project_id,division=division,category=category,description=description,amount=amount,paid_on=paid_on))
            db.session.commit()
            flash('Gasto registrado.')
            return redirect(url_for('admin.finanzas'))
        except (ValueError,InvalidOperation,OverflowError):
            db.session.rollback()
            flash('Revisa importe, fecha y clasificación del gasto.')
    return render_template('admin/gasto.html',projects=projects,categories=EXPENSE_CATEGORIES,divisions=FINANCE_DIVISIONS,today=date.today().isoformat())

from app.models import Subscription, Renewal
from app.services.subscriptions import advance_due

@bp.get('/suscripciones')
def suscripciones():
    today=date.today()
    items=Subscription.query.order_by(Subscription.due_date,Subscription.id).all()
    mrr=sum((s.amount/s.months for s in items if s.active and s.due_date>=today),Decimal('0'))
    return render_template('admin/suscripciones.html',items=items,today=today,soon=today+timedelta(days=30),mrr=money(mrr),arr=money(mrr*12))

@bp.route('/suscripciones/nueva',methods=['GET','POST'])
@bp.route('/suscripciones/<int:sid>/editar',methods=['GET','POST'])
def editar_suscripcion(sid=None):
    s=db.get_or_404(Subscription,sid) if sid else None
    if request.method=='POST':
        try:
            client_id=int(request.form.get('client_id',''))
            client=db.session.get(Client,client_id)
            connect_id=int(request.form['connect_id']) if request.form.get('connect_id') else None
            link=db.session.get(ConnectLink,connect_id) if connect_id else None
            name=request.form.get('name','').strip()
            division=request.form.get('division')
            amount=money(Decimal(request.form.get('amount','')))
            months=int(request.form.get('months',''))
            due=date.fromisoformat(request.form.get('due_date',''))
            if not client or (connect_id and (not link or link.client_id!=client_id)) or not name or len(name)>150 or division not in FINANCE_DIVISIONS[:-1] or not amount.is_finite() or not 0<amount<=Decimal('9999999999') or months not in (1,3,6,12):
                raise ValueError('Datos inválidos.')
            if s is None:
                s=Subscription(client_id=client_id,due_date=due)
                db.session.add(s)
            elif s.client_id!=client_id or s.due_date!=due:
                raise ValueError('El cliente y vencimiento inicial no se modifican; registra una renovación.')
            s.connect_id,s.name,s.division,s.amount,s.months=connect_id,name,division,amount,months
            s.active=request.form.get('active')=='1'
            db.session.commit()
            return redirect(url_for('admin.suscripciones'))
        except (ValueError,InvalidOperation,OverflowError):
            db.session.rollback()
            flash('Revisa los datos. El producto debe pertenecer al cliente; el vencimiento existente se actualiza mediante renovación.')
    return render_template('admin/suscripcion_edit.html',s=s,clients=Client.query.order_by(Client.business).all(),links=ConnectLink.query.order_by(ConnectLink.title).all(),divisions=FINANCE_DIVISIONS[:-1],today=date.today())

@bp.route('/suscripciones/<int:sid>/renovar',methods=['GET','POST'])
def renovar_suscripcion(sid):
    s=db.get_or_404(Subscription,sid)
    if request.method=='POST':
        try:
            s=Subscription.query.filter_by(id=sid).with_for_update().populate_existing().one()
            if not s.active or request.form.get('expected_due')!=s.due_date.isoformat():
                raise ValueError('Suscripción inactiva o modificada. Actualiza la página.')
            paid_on=date.fromisoformat(request.form.get('paid_on',''))
            reference=request.form.get('reference','').strip()
            if paid_on>date.today() or not reference or len(reference)>200:
                raise ValueError('Fecha o referencia inválida.')
            next_due=advance_due(s.due_date,s.months)
            db.session.add(Renewal(subscription_id=s.id,previous_due=s.due_date,next_due=next_due,amount=s.amount,paid_on=paid_on,reference=reference))
            s.due_date=next_due
            db.session.commit()
            flash('Renovación registrada en Finanzas.')
            return redirect(url_for('admin.suscripciones'))
        except (ValueError,IntegrityError,OverflowError):
            db.session.rollback()
            flash('No se registró la renovación. Revisa los datos o si ya fue registrada.')
    return render_template('admin/suscripcion_renovar.html',s=s,today=date.today(),history=Renewal.query.filter_by(subscription_id=s.id).order_by(Renewal.id.desc()).all())

from app.models import SiteImage, PortfolioItem
from app.services.media import SLOTS, prepare_image

@bp.get('/contenidos')
def contenidos():
    return render_template('admin/contenidos.html',slots=SLOTS,works=PortfolioItem.query.order_by(PortfolioItem.id.desc()).all())

@bp.post('/contenidos/imagen/<slot>')
def guardar_imagen(slot):
    if slot not in SLOTS:
        abort(404)
    try:
        upload=request.files.get('image')
        alt=request.form.get('alt','').strip()
        if not upload or not alt or len(alt)>200:
            raise ValueError('Selecciona una imagen y escribe su descripción.')
        data=prepare_image(upload)
        item=db.session.get(SiteImage,slot)
        if item is None:
            item=SiteImage(slot=slot)
            db.session.add(item)
        item.data,item.alt=data,alt
        db.session.commit()
        flash('Imagen actualizada.')
    except ValueError as exc:
        db.session.rollback()
        flash(str(exc))
    return redirect(url_for('admin.contenidos'))

@bp.route('/contenidos/trabajo/nuevo',methods=['GET','POST'])
@bp.route('/contenidos/trabajo/<int:item_id>',methods=['GET','POST'])
def editar_trabajo(item_id=None):
    item=db.get_or_404(PortfolioItem,item_id) if item_id else None
    if request.method=='POST':
        try:
            title=request.form.get('title','').strip()
            division=request.form.get('division')
            description=request.form.get('description','').strip()
            alt=request.form.get('alt','').strip()
            video=request.form.get('video_url','').strip()
            authorized=request.form.get('authorized')=='1'
            published=request.form.get('published')=='1'
            upload=request.files.get('image')
            if not title or len(title)>150 or division not in SLOTS[1:] or not description or len(description)>5000 or len(alt)>200 or (video and not valid_destination(video)) or (published and not authorized):
                raise ValueError('Revisa los datos y la autorización de publicación.')
            data=prepare_image(upload) if upload and upload.filename else (item.image if item else None)
            if data and not alt:
                raise ValueError('Escribe una descripción de la fotografía.')
            if item is None:
                item=PortfolioItem()
                db.session.add(item)
            item.title,item.division,item.description,item.alt=title,division,description,alt
            item.video_url,item.image,item.authorized,item.published=video,data,authorized,published
            db.session.commit()
            return redirect(url_for('admin.contenidos'))
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc))
    return render_template('admin/trabajo.html',item=item,divisions=SLOTS[1:])

from app.models import AIDraft
from app.services.ai import TASKS, generate_draft
from openai import APIError

@bp.route('/ia',methods=['GET','POST'])
def ia():
    if request.method=='POST':
        kind=request.form.get('kind')
        title=request.form.get('title','').strip()
        brief=request.form.get('brief','').strip()
        if kind not in TASKS or not title or len(title)>150 or not 20<=len(brief)<=5000 or request.form.get('consent')!='1':
            flash('Revisa el título, tipo, brief y autorización de envío.')
        else:
            try:
                output,model=generate_draft(kind,brief)
                draft=AIDraft(kind=kind,title=title,brief=brief,output=output,model=model)
                db.session.add(draft)
                db.session.commit()
                return redirect(url_for('admin.ia_borrador',draft_id=draft.id))
            except ValueError as exc:
                db.session.rollback()
                flash(str(exc))
            except APIError:
                db.session.rollback()
                flash('No se pudo generar el borrador. Revisa la configuración, saldo y disponibilidad del proveedor.')
    drafts=AIDraft.query.order_by(AIDraft.id.desc()).limit(50).all()
    return render_template('admin/ia.html',tasks=TASKS,drafts=drafts)

@bp.route('/ia/<int:draft_id>',methods=['GET','POST'])
def ia_borrador(draft_id):
    draft=db.get_or_404(AIDraft,draft_id)
    if request.method=='POST':
        output=request.form.get('output','').strip()
        if not output or len(output)>30000:
            flash('El texto debe contener entre 1 y 30000 caracteres.')
        else:
            draft.output=output
            db.session.commit()
            flash('Borrador guardado.')
            return redirect(url_for('admin.ia_borrador',draft_id=draft.id))
    return render_template('admin/ia_borrador.html',draft=draft)

@bp.after_request
def private_admin(response):
    response.headers['Cache-Control']='no-store'
    response.headers['X-Robots-Tag']='noindex, nofollow'
    return response
