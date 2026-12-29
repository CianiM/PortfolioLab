"""Optional end-to-end browser verification (synthetic data, no live market data).
Run: pip install playwright ; python -m playwright install chromium
     python verify_touch_browser.py
Optional environment: CHROMIUM_PATH=/path/to/chromium, TOUCH_SCREENSHOT=/path.png.
This uses Chromium mobile emulation and CDP touch events, not physical Safari/iOS.
"""
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import build_opener, ProxyHandler
from playwright.sync_api import sync_playwright

def run_browser(url,binary=None,screenshot=None):
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,**({"executable_path":binary,"args":["--no-sandbox","--disable-dev-shm-usage","--no-zygote","--use-gl=angle","--use-angle=swiftshader"]} if binary else {}))
        context=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=2)
        page=context.new_page()
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto(url,wait_until="domcontentloaded")
        page.get_by_text("Configurazioni e portafogli di esempio",exact=True).click(timeout=30000)
        page.get_by_text("Confermo di sostituire le composizioni con gli esempi",exact=True).click()
        page.get_by_role("button",name="Carica esempi A/B/C",exact=True).click(timeout=15000)
        page.get_by_text("3 portafogli validi",exact=False).wait_for(timeout=15000)
        page.get_by_role("button",name="Esegui backtest",exact=True).click(timeout=30000)
        page.get_by_role("tab",name="Rendimenti e rischio",exact=True).click(timeout=30000)
        print("FRAMES",[(f.name,f.url) for f in page.frames],flush=True)
        loc=page.locator('iframe[title*="portfolio_lab_touch_chart"]').first
        loc.wait_for(state="visible",timeout=30000)
        frame=loc.content_frame
        frame.locator("#plot canvas").first.wait_for(timeout=30000)
        frame.locator("#legend .legend-item").first.wait_for(state="visible",timeout=30000)
        print("BASE",frame.locator("#visible-range").inner_text(),frame.locator("#readout-date").inner_text(),frame.locator("#legend").inner_text(),flush=True)
        print("DOM",loc.bounding_box(),frame.locator("#plot").bounding_box(),frame.locator("#panel").bounding_box(),flush=True)
        assert frame.locator("#legend .legend-item").count()==5
        assert "Tutto" in frame.locator(".toolbar").inner_text()
        assert frame.locator("#status").is_hidden()
        # Test range button and reset, before touch gestures.
        first=frame.locator("#visible-range").inner_text()
        frame.get_by_role("button",name="1A",exact=True).click()
        page.wait_for_timeout(250)
        year=frame.locator("#visible-range").inner_text()
        assert year!=first,(first,year)
        frame.get_by_role("button",name="Tutto",exact=True).click()
        page.wait_for_timeout(250)
        assert frame.locator("#visible-range").inner_text()==first
        # Bring the actual canvas fully into the mobile viewport.
        frame.locator("#plot").scroll_into_view_if_needed()
        page.wait_for_timeout(600)
        box=frame.locator("#plot").bounding_box()
        print("PLOT BOX",box,flush=True)
        assert box["y"]>=-2 and box["y"]+box["height"]<=844+2
        session=context.new_cdp_session(page)
        cx=box["x"]+box["width"]*.42;cy=box["y"]+box["height"]*.45
        def touch(type,pts):
            session.send("Input.dispatchTouchEvent",{"type":type,"touchPoints":[{"x":x,"y":y,"id":i,"radiusX":3,"radiusY":3,"force":1} for i,x,y in pts]})
        # Two fingers move apart to zoom into the timeline.
        touch("touchStart",[(0,cx-18,cy)])
        touch("touchStart",[(0,cx-18,cy),(1,cx+18,cy)])
        page.wait_for_timeout(100)
        for d in [25,35,45,58,72,84,98]:
            touch("touchMove",[(0,cx-d,cy),(1,cx+d,cy)])
            page.wait_for_timeout(45)
        touch("touchEnd",[])
        page.wait_for_timeout(450)
        zoomed=frame.locator("#visible-range").inner_text()
        print("PINCH OUT",first,"=>",zoomed,flush=True)
        assert zoomed!=first
        # Then pan horizontally once zoomed in.
        frame.locator("#plot").scroll_into_view_if_needed()
        box=frame.locator("#plot").bounding_box()
        x=box["x"]+box["width"]*.50;y=box["y"]+box["height"]*.45
        touch("touchStart",[(0,x,y)])
        for d in [12,25,40,55,72,90,110]:
            touch("touchMove",[(0,x+d,y)])
            page.wait_for_timeout(35)
        touch("touchEnd",[])
        page.wait_for_timeout(700)
        panned=frame.locator("#visible-range").inner_text()
        print("PAN",zoomed,"=>",panned,flush=True)
        assert panned!=zoomed
        # Pinch in (closing two fingers), zoom out.
        touch("touchStart",[(0,cx-80,cy)])
        touch("touchStart",[(0,cx-80,cy),(1,cx+80,cy)])
        page.wait_for_timeout(100)
        for d in [70,55,42,30,20,12]:
            touch("touchMove",[(0,cx-d,cy),(1,cx+d,cy)])
            page.wait_for_timeout(40)
        touch("touchEnd",[])
        page.wait_for_timeout(450)
        zoomout=frame.locator("#visible-range").inner_text()
        print("PINCH IN",panned,"=>",zoomout,flush=True)
        assert zoomout!=panned
        # Long press tracks a date and releases without leaving drag locked.
        frame.locator("#plot").scroll_into_view_if_needed()
        box=frame.locator("#plot").bounding_box()
        x=box["x"]+box["width"]*.40;y=box["y"]+box["height"]*.4
        touch("touchStart",[(0,x,y)])
        page.wait_for_timeout(800)
        tracked=frame.locator("#readout-date").inner_text()
        print("TRACK",tracked,flush=True)
        assert frame.locator("#floating-values").is_visible()
        assert frame.locator("#floating-values .floating-row").count()==5
        touch("touchEnd",[])
        # Vertical scrolling must reach the main document and not pan the time scale.
        def scrollpos():
            return page.evaluate("""()=>({doc:document.scrollingElement?.scrollTop||0,main:document.querySelector('[data-testid="stMain"]')?.scrollTop||0,body:document.body.scrollTop})""")
        before=scrollpos(); vr=frame.locator("#visible-range").inner_text()
        touch("touchStart",[(0,x,y+65)])
        for d in [15,35,55,75,95,115,135]:
            touch("touchMove",[(0,x,y+65-d)])
            page.wait_for_timeout(35)
        touch("touchEnd",[])
        page.wait_for_timeout(600)
        after=scrollpos()
        print("VERTICAL",before,after,"RANGE",vr,frame.locator("#visible-range").inner_text(),flush=True)
        assert after!=before
        assert frame.locator("#visible-range").inner_text()==vr
        # Legend and expand button are client-side.
        frame.locator(".legend-item").first.click()
        assert frame.locator(".legend-item").first.get_attribute("aria-pressed")=="false"
        frame.locator(".legend-item").first.click()
        assert frame.locator(".legend-item").first.get_attribute("aria-pressed")=="true"
        frame.get_by_role("button",name="Espandi",exact=True).click()
        page.wait_for_timeout(350)
        assert frame.get_by_role("button",name="Riduci",exact=True).is_visible()
        frame.get_by_role("button",name="Riduci",exact=True).click()
        page.wait_for_timeout(350)
        assert frame.get_by_role("button",name="Espandi",exact=True).is_visible()
        frame.get_by_role("button",name="Tutto",exact=True).click()
        page.wait_for_timeout(300)
        # Verify the full app's mobile layout and no page-level horizontal overflow.
        print("FRAME",loc.bounding_box(),"ROOT",frame.locator("#root").bounding_box(),"ERRORS",errors,flush=True)
        assert frame.locator("#root").evaluate("el=>el.scrollWidth<=el.clientWidth+2")
        frame.locator("#plot").scroll_into_view_if_needed()
        if screenshot: page.screenshot(path=screenshot,full_page=False)
        page.get_by_role("tab",name="Robustezza",exact=True).click(timeout=15000)
        roll=page.locator('iframe[title*="portfolio_lab_touch_chart"]').last.content_frame
        roll.locator("#plot canvas").first.wait_for(state="visible",timeout=30000)
        print("ROLLING",roll.locator("#visible-range").inner_text(),flush=True)
        assert not errors,errors
        # Wider viewport keeps the same working component; classic mode is always available.
        page.set_viewport_size({"width":1280,"height":920})
        page.get_by_role("tab",name="Rendimenti e rischio",exact=True).click(timeout=15000)
        frame.locator("#plot canvas").first.wait_for(state="visible",timeout=30000)
        page.wait_for_timeout(500)
        assert frame.locator("#root").evaluate("el=>el.scrollWidth<=el.clientWidth+2")
        page.get_by_text("Plotly classico",exact=True).click(timeout=15000)
        loc.wait_for(state="detached",timeout=30000)
        assert page.get_by_test_id("stPlotlyChart").count()>=1
        print("BROWSER PASS",flush=True)
        browser.close()


def main():
    app=Path(__file__).resolve().parent
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
    url=f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory(prefix="portfolio_lab_browser_") as d:
        wrapper=Path(d)/"preview.py"
        wrapper.write_text(
            "import sys\nfrom pathlib import Path\nsys.path.insert(0,"+repr(str(app))+")\n"
            "import data_source\nfrom test_ui import fake_prices\ndata_source.yahoo_prices=fake_prices\n"
            "code=Path("+repr(str(app/"app.py"))+")\nexec(compile(code.read_bytes(),str(code),'exec'),globals())\n",
            encoding="utf-8"
        )
        log=Path(d)/"streamlit.log"
        with log.open("w") as out:
            server=subprocess.Popen([sys.executable,"-m","streamlit","run",str(wrapper),
                "--server.headless=true",f"--server.port={port}","--server.address=127.0.0.1",
                "--browser.gatherUsageStats=false"],cwd=app,stdout=out,stderr=subprocess.STDOUT)
            try:
                opener=build_opener(ProxyHandler({}))
                for _ in range(100):
                    try:
                        with opener.open(url+"/_stcore/health",timeout=1) as response:
                            if response.status==200: break
                    except OSError: pass
                    if server.poll() is not None: raise RuntimeError("Streamlit non avviato.")
                    time.sleep(.25)
                else: raise RuntimeError("Timeout avvio server.")
                run_browser(url,os.environ.get("CHROMIUM_PATH"),os.environ.get("TOUCH_SCREENSHOT"))
            finally:
                server.terminate()
                try: server.wait(timeout=10)
                except subprocess.TimeoutExpired: server.kill();server.wait()

if __name__=="__main__":
    main()
