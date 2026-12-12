from playwright.sync_api import sync_playwright
svg=open('/tmp/logo/logo.svg').read()
html=f'<body style="margin:0;background:#ddd;display:flex;gap:20px;align-items:end;padding:20px"><div style="width:384px">{svg}</div><div style="width:96px">{svg}</div><div style="width:48px">{svg}</div></body>'
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={'width':620,'height':430});pg.set_content(html);pg.screenshot(path='/tmp/logo/v.png')
