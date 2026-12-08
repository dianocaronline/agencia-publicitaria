from playwright.sync_api import sync_playwright
from pathlib import Path

out=Path('audit-results')
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch()
    for width,height in [(1440,900),(390,844)]:
        page=browser.new_page(viewport={'width':width,'height':height})
        errors=[]
        page.on('pageerror',lambda error:errors.append(str(error)))
        for path in ['/', '/paquetes','/portafolio','/servicios/media','/servicios/tech','/servicios/connect','/servicios/ai','/servicios/cloud','/contacto']:
            response=page.goto('http://127.0.0.1:8000'+path)
            assert response.status==200,(path,response.status)
            page.screenshot(path=str(out/(str(width)+'-'+(path.strip('/').replace('/','-') or 'inicio')+'.png')),full_page=True)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2'),(path,width,'horizontal overflow')
        assert not errors,errors
        page.close()
    browser.close()
