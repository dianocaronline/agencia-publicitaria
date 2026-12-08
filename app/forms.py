from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, TextAreaField
from wtforms.validators import DataRequired, Length
SERVICIOS = [(x.lower(), 'EVOLUCIONÓ '+x) for x in ('Media','Tech','Connect','AI','Cloud')] + [('general','Asesoría general')]
class ContactoForm(FlaskForm):
    nombre = StringField('Nombre', validators=[DataRequired(), Length(max=120)])
    negocio = StringField('Negocio', validators=[DataRequired(), Length(max=150)])
    contacto = StringField('Correo o teléfono', validators=[DataRequired(), Length(min=5,max=150)])
    servicio = SelectField('Servicio', choices=SERVICIOS, validators=[DataRequired()])
    mensaje = TextAreaField('¿Qué necesitas?', validators=[DataRequired(), Length(min=10,max=2000)])
    sitio = StringField('Dejar vacío')
class LoginForm(FlaskForm):
    username = StringField('Usuario', validators=[DataRequired(),Length(max=80)])
    password = PasswordField('Contraseña', validators=[DataRequired(),Length(max=256)])
class EstadoForm(FlaskForm):
    estado = SelectField('Estado', choices=[(x,x.capitalize()) for x in ('nuevo','contactado','propuesta','cerrado','descartado')], validators=[DataRequired()])

from wtforms import DecimalField, BooleanField, IntegerField
from wtforms.validators import Optional, NumberRange, InputRequired

class CatalogForm(FlaskForm):
    division = SelectField('División', choices=SERVICIOS[:-1], validators=[DataRequired()])
    name = StringField('Nombre', validators=[DataRequired(), Length(max=150)])
    price = DecimalField('Precio MXN (vacío = a cotizar)', places=2, validators=[Optional(), NumberRange(min=0,max=9999999999)])
    unit = StringField('Unidad de cobro', validators=[DataRequired(), Length(max=50)])
    features = TextAreaField('Características (una por línea)', validators=[DataRequired(), Length(max=5000)])
    is_package = BooleanField('Es paquete')
    active = BooleanField('Visible en el sitio', default=True)
    position = IntegerField('Orden', default=100, validators=[InputRequired(), NumberRange(min=0,max=10000)])
