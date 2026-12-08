from decimal import Decimal
from sqlalchemy.exc import IntegrityError
from app.extensions import db
from app.models import CatalogProduct
from app.blueprints.main.catalog import CATALOG

def seed_catalog():
    # Preserve administrator changes and disabled products.
    for i, p in enumerate(CATALOG.values()):
        if db.session.get(CatalogProduct, p['id']) is None:
            try:
                with db.session.begin_nested():
                    db.session.add(CatalogProduct(id=p['id'], division=p['division'], name=p['name'],
                        price=Decimal(p['price'].replace(',', '')) if p['price'] else None,
                        unit=p['unit'], features='\n'.join(p['features']), is_package=i < 3, position=i))
                    db.session.flush()
            except IntegrityError:
                if db.session.get(CatalogProduct, p['id']) is None:
                    raise
    db.session.commit()

def public_catalog():
    return [p.public_data() for p in CatalogProduct.query.filter_by(active=True).order_by(CatalogProduct.position, CatalogProduct.id).all()]
