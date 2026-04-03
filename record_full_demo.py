"""Record full demo with real detection results."""
import os, time

CHROME = '/root/.cache/ms-playwright/chromium-1208/chrome-linux64/chrome'
BASE = 'http://localhost:8890'
OUT = os.path.dirname(os.path.abspath(__file__))


def run():
    from playwright.sync_api import sync_playwright

    vdir = os.path.join(OUT, '_rec')
    os.makedirs(vdir, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=CHROME,
            args=['--no-sandbox','--disable-gpu','--disable-dev-shm-usage'])
        ctx = browser.new_context(
            viewport={'width':1920,'height':1080},
            record_video_dir=vdir,
            record_video_size={'width':1920,'height':1080},
        )
        page = ctx.new_page()

        # 1. Dashboard with data
        print("[1/5] Dashboard...")
        page.goto(f'{BASE}/#/dashboard', wait_until='networkidle', timeout=20000)
        page.wait_for_timeout(4000)
        # Hover map regions
        for x, y in [(300,300),(380,350),(420,280),(350,400),(280,320)]:
            page.mouse.move(x, y)
            page.wait_for_timeout(800)
        # Hover stat cards
        for x in [200, 380, 560, 740, 920]:
            page.mouse.move(x, 130)
            page.wait_for_timeout(500)
        # Hover trend chart
        for x in range(620, 980, 40):
            page.mouse.move(x, 255)
            page.wait_for_timeout(300)
        page.wait_for_timeout(1500)

        # 2. Monitor page - show video
        print("[2/5] Monitor with video...")
        page.click('text=视频检测')
        page.wait_for_timeout(3000)
        # Click first video
        items = page.query_selector_all('text=.mp4')
        if items:
            items[0].click()
            page.wait_for_timeout(2000)
        # Show the video player area
        page.wait_for_timeout(2000)

        # 3. Alerts page with real alerts
        print("[3/5] Alerts with detections...")
        page.click('text=警报中心')
        page.wait_for_timeout(3000)
        # Hover over alert cards
        cards = page.query_selector_all('.alert-card')
        for card in cards[:4]:
            card.hover()
            page.wait_for_timeout(800)

        # Click first alert to see detail
        if cards:
            cards[0].click()
            page.wait_for_timeout(3000)
            # Close dialog
            close_btns = page.query_selector_all('.el-dialog__headerbtn')
            if close_btns:
                close_btns[-1].click()
                page.wait_for_timeout(1000)

        # Click second alert
        cards = page.query_selector_all('.alert-card')
        if len(cards) > 1:
            cards[1].click()
            page.wait_for_timeout(3000)
            close_btns = page.query_selector_all('.el-dialog__headerbtn')
            if close_btns:
                close_btns[-1].click()
                page.wait_for_timeout(1000)

        # 4. Settings page
        print("[4/5] Settings...")
        page.click('text=系统设置')
        page.wait_for_timeout(2500)

        # 5. Back to dashboard
        print("[5/5] Final dashboard...")
        page.click('text=仪表盘')
        page.wait_for_timeout(3000)

        # Scroll down to see alerts
        page.mouse.wheel(0, 300)
        page.wait_for_timeout(2000)

        print("Done!")
        ctx.close()
        browser.close()

    # Process video
    videos = [f for f in os.listdir(vdir) if f.endswith('.webm')]
    if videos:
        src = os.path.join(vdir, videos[0])
        webm = os.path.join(OUT, 'full_demo.webm')
        mp4 = os.path.join(OUT, 'full_demo.mp4')
        os.rename(src, webm)
        os.system(f'ffmpeg -y -i "{webm}" -c:v libx264 -preset fast -crf 22 -pix_fmt yuv420p -movflags +faststart "{mp4}" 2>/dev/null')
        webm_sz = os.path.getsize(webm) / 1024 / 1024
        mp4_sz = os.path.getsize(mp4) / 1024 / 1024 if os.path.exists(mp4) else 0
        print(f"\n{'='*50}")
        print(f"  WebM: {webm} ({webm_sz:.1f} MB)")
        print(f"  MP4:  {mp4} ({mp4_sz:.1f} MB)")
        print(f"{'='*50}")

    import shutil
    shutil.rmtree(vdir, ignore_errors=True)


if __name__ == '__main__':
    run()
