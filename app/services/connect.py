from urllib.parse import urlsplit

def valid_destination(value):
    try:
        if not value or len(value)>2000 or any(c.isspace() or ord(c)<32 for c in value) or '\\' in value:
            return False
        u = urlsplit(value)
        return u.scheme in ('https','http') and bool(u.hostname) and not u.username and not u.password
    except ValueError:
        return False

def parse_content(kind, content):
    rows = []
    for line in content.splitlines():
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split('|',1)]
        if len(parts)!=2 or not all(parts) or len(parts[0])>150 or len(parts[1])>2000:
            raise ValueError('Usa una línea por elemento: nombre | enlace o precio.')
        if kind=='perfil' and not valid_destination(parts[1]):
            raise ValueError('Los enlaces del perfil deben usar HTTP o HTTPS.')
        rows.append(parts)
    if len(rows)>100:
        raise ValueError('Máximo 100 elementos.')
    return rows
