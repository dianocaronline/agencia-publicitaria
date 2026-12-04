from flask import render_template, redirect, url_for, abort
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Lead
from app.forms import EstadoForm
from . import bp
@bp.before_request
@login_required
def proteger():
    if not current_user.is_active_admin:
        abort(403)
@bp.get('/')
def panel():
    return render_template('admin/panel.html', leads=Lead.query.order_by(Lead.created_at.desc()).limit(100).all(), total=Lead.query.count())
@bp.route('/lead/<int:lead_id>', methods=['GET','POST'])
def detalle(lead_id):
    lead = db.get_or_404(Lead, lead_id)
    form = EstadoForm(obj=lead)
    if form.validate_on_submit():
        lead.estado = form.estado.data
        db.session.commit()
        return redirect(url_for('admin.panel'))
    return render_template('admin/detalle.html', lead=lead, form=form)
