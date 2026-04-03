"""Record final demo: show pre-computed results, browse detection snapshots frame by frame."""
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
            args=['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage'])
        ctx = browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            record_video_dir=vdir,
            record_video_size={'width': 1920, 'height': 1080},
        )
        page = ctx.new_page()

        # 1. Dashboard (3s)
        print("[1] Dashboard...")
        page.goto(f'{BASE}/#/dashboard', wait_until='networkidle', timeout=20000)
        page.wait_for_timeout(2000)
        for x, y in [(350, 300), (400, 350), (300, 280)]:
            page.mouse.move(x, y)
            page.wait_for_timeout(400)
        page.wait_for_timeout(1500)

        # 2. Alerts - show all 135 detections
        print("[2] Alerts overview...")
        page.click('text=警报中心')
        page.wait_for_timeout(3000)

        # Hover cards
        cards = page.query_selector_all('.el-col .card')
        print(f"   {len(cards)} alert cards")
        for card in cards[:4]:
            try:
                card.hover()
                page.wait_for_timeout(400)
            except:
                pass

        # Open 3 alerts to show AI-annotated frames with bounding boxes
        for i in range(min(3, len(cards))):
            print(f"   Opening alert {i+1}...")
            cards2 = page.query_selector_all('.el-col .card')
            if len(cards2) > i:
                cards2[i].click()
                page.wait_for_timeout(3500)
                close = page.query_selector_all('.el-dialog__headerbtn')
                if close:
                    close[-1].click()
                    page.wait_for_timeout(800)

        # 3. Video Detection page - show video + snapshots
        print("[3] Monitor page...")
        page.click('text=视频检测')
        page.wait_for_timeout(2500)

        # Select video
        items = page.query_selector_all('text=.mp4')
        if items:
            items[0].click()
            page.wait_for_timeout(2000)

        # Scroll down to see detection snapshots
        page.mouse.wheel(0, 300)
        page.wait_for_timeout(2000)

        # Click snapshots to show annotated frames
        snaps = page.query_selector_all('img[src*="/snapshots/"]')
        print(f"   {len(snaps)} snapshots")
        for snap in snaps[:5]:
            try:
                snap.click()
                page.wait_for_timeout(2500)
                close = page.query_selector_all('.el-dialog__headerbtn')
                if close:
                    close[-1].click()
                    page.wait_for_timeout(600)
            except:
                pass

        page.mouse.wheel(0, -500)
        page.wait_for_timeout(1500)

        # 4. Settings (brief)
        print("[4] Settings...")
        page.click('text=系统设置')
        page.wait_for_timeout(2000)

        # 5. Final dashboard
        print("[5] Dashboard final...")
        page.click('text=仪表盘')
        page.wait_for_timeout(2000)
        page.mouse.wheel(0, 300)
        page.wait_for_timeout(2000)

        print("Done!")
        ctx.close()
        browser.close()

    # Process video
    videos = [f for f in os.listdir(vdir) if f.endswith('.webm')]
    if videos:
        src = os.path.join(vdir, videos[0])
        webm = os.path.join(OUT, 'ai_demo.webm')
        mp4 = os.path.join(OUT, 'ai_demo.mp4')
        os.rename(src, webm)
        os.system(f'ffmpeg -y -i "{webm}" -c:v libx264 -preset fast -crf 22 -pix_fmt yuv420p -movflags +faststart "{mp4}" 2>/dev/null')
        ws = os.path.getsize(webm) / 1024 / 1024
        ms = os.path.getsize(mp4) / 1024 / 1024 if os.path.exists(mp4) else 0
        print(f"\n{'='*50}")
        print(f"  ai_demo.webm  ({ws:.1f} MB)")
        print(f"  ai_demo.mp4   ({ms:.1f} MB)")
        print(f"{'='*50}")

    import shutil
    shutil.rmtree(vdir, ignore_errors=True)


if __name__ == '__main__':
    run()
