from decimal import Decimal, ROUND_HALF_UP
from io import BytesIO
from xml.sax.saxutils import escape

def money(value):
    return value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

def totals(lines, discount, rate):
    subtotal = money(sum((line.amount for line in lines), Decimal('0')))
    if not Decimal('0') <= discount <= subtotal or not Decimal('0') <= rate <= Decimal('100'):
        raise ValueError('Descuento o impuesto fuera de rango.')
    tax = money((subtotal-discount)*rate/100)
    return subtotal, tax, money(subtotal-discount+tax)

def quote_pdf(q):
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    buffer = BytesIO()
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='Brand', fontSize=25, leading=30, textColor=colors.HexColor('#101827')))
    def p(value):
        return Paragraph(escape(str(value)).replace('\n','<br/>'), styles['BodyText'])
    def cash(value):
        return f'${value:,.2f}'
    story = [Paragraph('EVOLUCIONÓ', styles['Brand']), p('Marketing · Tecnología · Innovación | Motozintla, Chiapas'), p('evoluciono.net'), Spacer(1,20), Paragraph('Cotización '+q.folio, styles['Heading1']), p('Cliente: '+q.customer), p('Negocio: '+q.business), p('Contacto: '+q.contact), p('Emisión: '+q.created_at.date().isoformat()+' | Vigencia: '+q.valid_until.isoformat()), Spacer(1,16)]
    rows = [['Concepto','Cant.','Precio MXN','Importe MXN']]
    for line in q.lines:
        rows.append([p(line.description+' / '+line.unit),str(line.quantity),cash(line.price),cash(line.amount)])
    table = Table(rows,colWidths=[240,45,95,100],repeatRows=1)
    table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#101827')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('VALIGN',(0,0),(-1,-1),'TOP'),('ALIGN',(1,1),(-1,-1),'RIGHT'),('LINEBELOW',(0,1),(-1,-1),0.4,colors.lightgrey),('BOTTOMPADDING',(0,0),(-1,-1),9)]))
    story += [table,Spacer(1,16),p('Subtotal: '+cash(q.subtotal)),p('Descuento: '+cash(q.discount)),p(f'Impuesto ({q.tax_rate}%): '+cash(q.tax)),Paragraph('TOTAL MXN '+cash(q.total),styles['Heading2']),p(q.notes),Spacer(1,12),p('Cotización comercial. No es factura ni CFDI.')]
    SimpleDocTemplate(buffer,pagesize=letter,rightMargin=54,leftMargin=54,topMargin=45,bottomMargin=45).build(story)
    buffer.seek(0)
    return buffer
