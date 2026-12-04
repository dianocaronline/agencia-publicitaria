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
