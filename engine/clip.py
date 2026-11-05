"""Turn a downloaded video or image into the site's media files.

  Daily item (writes content/daily/<date>/<id>.mp4 + .jpg):
    python3 engine/clip.py SOURCE --day 2026-11-05 --id A1 [--start 3.5] [--dur 5]
  Pick a start time first (writes <source>_sheet.jpg, one tile per second, tile N = second N from 0):
    python3 engine/clip.py SOURCE --sheet
  Topic clip (writes content/topics/<slug>/media/<name>.mp4 + .jpg):
    python3 engine/clip.py SOURCE --topic my-topic --name kimi_k3_a [--start 12] [--dur 6]

SOURCE can be a video (mp4/mov/webm/gif ...) or an image (jpg/png/webp).
Video: cut [start, start+dur], drop audio, longest side <= 1280 (tall: width <= 720),
H.264, web-ready; poster = first frame. Image: saved as .jpg only (shown as a still).
Needs ffmpeg on PATH.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMAGES = {'.jpg', '.jpeg', '.png', '.webp', '.avif', '.bmp'}
SCALE = "scale='if(gt(iw,ih),min(1280,iw),min(720,iw))':-2"


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit('ffmpeg 失败：\n' + r.stderr[-1500:])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('source')
    ap.add_argument('--day')
    ap.add_argument('--id')
    ap.add_argument('--topic')
    ap.add_argument('--name')
    ap.add_argument('--start', type=float, default=0.0, help='起点秒数，默认 0')
    ap.add_argument('--dur', type=float, default=5.0, help='时长秒数，默认 5（建议 4–6）')
    ap.add_argument('--sheet', action='store_true', help='只出逐秒缩略图，帮你挑 --start')
    a = ap.parse_args()
    if not shutil.which('ffmpeg'):
        sys.exit('找不到 ffmpeg。先安装它，或把已经剪好的 mp4 和 jpg 直接放进去。')
    src = Path(a.source)
    if a.sheet:
        if not src.exists():
            sys.exit(f'找不到素材文件：{src}')
        sheet = src.with_name(src.stem + '_sheet.jpg')
        run(['ffmpeg', '-y', '-v', 'error', '-i', str(src), '-vf', 'fps=1,scale=320:-2,tile=6x10', '-frames:v', '1', '-q:v', '4', str(sheet)])
        print(f'已写入 {sheet}：每格 1 秒，从左到右、从上到下，第 N 格（从 0 数）是第 N 秒；只显示前 60 秒')
        return
    if a.day and a.id:
        out = ROOT / 'content' / 'daily' / a.day / a.id
    elif a.topic and a.name:
        out = ROOT / 'content' / 'topics' / a.topic / 'media' / a.name
    else:
        sys.exit('要么给 --day 和 --id（日报条目），要么给 --topic 和 --name（专题片段）')
    src = Path(a.source)
    if not src.exists():
        sys.exit(f'找不到素材文件：{src}')
    out.parent.mkdir(parents=True, exist_ok=True)
    jpg, mp4 = out.with_suffix('.jpg'), out.with_suffix('.mp4')

    if src.suffix.lower() in IMAGES:
        run(['ffmpeg', '-y', '-v', 'error', '-i', str(src), '-vf', SCALE, '-q:v', '3', '-frames:v', '1', str(jpg)])
        if mp4.exists():
            print(f'注意：{mp4.relative_to(ROOT)} 还在，页面会继续放它；不要的话删掉。')
        print(f'已写入 {jpg.relative_to(ROOT)}（静态图）')
        return
    run(['ffmpeg', '-y', '-v', 'error', '-ss', str(a.start), '-t', str(a.dur), '-i', str(src), '-an',
         '-vf', SCALE + ',fps=30', '-c:v', 'libx264', '-preset', 'slow', '-crf', '26', '-pix_fmt', 'yuv420p',
         '-movflags', '+faststart', str(mp4)])
    run(['ffmpeg', '-y', '-v', 'error', '-i', str(mp4), '-frames:v', '1', '-q:v', '3', str(jpg)])
    mb = mp4.stat().st_size / 1024 / 1024
    print(f'已写入 {mp4.relative_to(ROOT)}（{mb:.1f} MB）和 {jpg.relative_to(ROOT)}')
    if mb > 8:
        print('提醒：超过 8 MB，首页会加载慢；可以剪短 --dur。')


if __name__ == '__main__':
    main()
