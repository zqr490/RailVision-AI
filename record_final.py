"""Record final demo: focus on video detection with real AI results."""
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

        # 1. Dashboard (brief)
        print("[1] Dashboard...")
        page.goto(f'{BASE}/#/dashboard', wait_until='networkidle', timeout=20000)
        page.wait_for_timeout(3000)
        # Quick map hover
        for x, y in [(350, 320), (400, 280), (320, 380)]:
            page.mouse.move(x, y)
            page.wait_for_timeout(600)
        page.wait_for_timeout(1500)

        # 2. Video Detection (MAIN FOCUS)
        print("[2] Video Detection...")
        page.click('text=视频检测')
        page.wait_for_timeout(3000)

        # Select first video (daytime - has detections)
        items = page.query_selector_all('text=.mp4')
        if items:
            items[0].click()
            page.wait_for_timeout(2000)

        # Show video playing
        video_el = page.query_selector('video')
        if video_el:
            try:
                video_el.click()
                page.wait_for_timeout(3000)
            except:
                pass

        page.wait_for_timeout(3000)

        # 3. Alerts (focus - show real AI detection results)
        print("[3] Alerts with AI detections...")
        page.click('text=警报中心')
        page.wait_for_timeout(3000)

        # Find alert cards (they are .card divs inside the grid)
        cards = page.query_selector_all('.el-col .card')
        print(f"   Found {len(cards)} alert cards")
        if not cards:
            cards = page.query_selector_all('[style*="cursor"]')
            print(f"   Fallback: {len(cards)} clickable elements")

        for i, card in enumerate(cards[:4]):
            try:
                card.hover()
                page.wait_for_timeout(600)
            except:
                pass

        # Click alerts to show AI detection snapshots
        for idx in range(min(3, len(cards))):
            try:
                print(f"   Opening alert {idx+1}...")
                cards2 = page.query_selector_all('.el-col .card')
                if len(cards2) > idx:
                    cards2[idx].click()
                    page.wait_for_timeout(4000)
                    close_btns = page.query_selector_all('.el-dialog__headerbtn')
                    if close_btns:
                        close_btns[-1].click()
                        page.wait_for_timeout(1000)
            except Exception as e:
                print(f"   Error: {e}")

        page.wait_for_timeout(1500)

        # 4. Settings (brief)
        print("[4] Settings...")
        page.click('text=系统设置')
        page.wait_for_timeout(2500)

        # 5. Back to dashboard to show updated stats
        print("[5] Dashboard final...")
        page.click('text=仪表盘')
        page.wait_for_timeout(2000)

        # Scroll to recent alerts
        page.mouse.wheel(0, 400)
        page.wait_for_timeout(2500)

        print("Done!")
        ctx.close()
        browser.close()

    # Process video
    videos = [f for f in os.listdir(vdir) if f.endswith('.webm')]
    if videos:
        src = os.path.join(vdir, videos[0])
        webm = os.path.join(OUT, 'final_demo.webm')
        mp4 = os.path.join(OUT, 'final_demo.mp4')
        os.rename(src, webm)
        os.system(f'ffmpeg -y -i "{webm}" -c:v libx264 -preset fast -crf 22 -pix_fmt yuv420p -movflags +faststart "{mp4}" 2>/dev/null')
        ws = os.path.getsize(webm) / 1024 / 1024
        ms = os.path.getsize(mp4) / 1024 / 1024 if os.path.exists(mp4) else 0
        print(f"\n{'='*50}")
        print(f"  final_demo.webm  ({ws:.1f} MB)")
        print(f"  final_demo.mp4   ({ms:.1f} MB)")
        print(f"{'='*50}")

    import shutil
    shutil.rmtree(vdir, ignore_errors=True)


if __name__ == '__main__':
    run()
