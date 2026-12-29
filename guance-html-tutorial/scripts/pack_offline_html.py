#!/usr/bin/env python3
"""
Pack a Guance customer HTML tutorial into a 100% offline single-file HTML
with compressed WebP or original Base64 images and automated QA checks.

Usage:
  python3 pack_offline_html.py \
    --src tutorial-src.html \
    --img-dir ./assets \
    --out ./output-tutorial.html \
    --allow-url "https://www.guance.com/learn/articles/logs-monitoring"
"""

import argparse
import base64
import os
import re
from html.parser import HTMLParser
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

FORBIDDEN_INTERNAL_TERMS = [
    "docs-page-generator",
    "guance-customer-tutorial",
    "guance-html-tutorial",
    "Skill",
    "内部参考",
    "原文档痛点",
    "AI 生成",
    "WorkBuddy",
]


def compress_to_webp(src_img: str, dst_webp: str, max_width: int, quality: int) -> None:
    cwebp = shutil.which("cwebp")
    if not cwebp:
        raise RuntimeError("未找到 cwebp，请安装 WebP 工具或添加 --keep-original 保留原图。")

    width = None
    sips = shutil.which("sips")
    if sips:
        out = subprocess.check_output([sips, "-g", "pixelWidth", src_img], text=True)
        m = re.search(r"pixelWidth:\s*(\d+)", out)
        if m:
            width = int(m.group(1))

    cmd = [cwebp, "-quiet", "-q", str(quality), "-sharp_yuv"]
    if width and width > max_width:
        cmd += ["-resize", str(max_width), "0"]
    cmd += [src_img, "-o", dst_webp]
    subprocess.run(cmd, check=True)


class ResourceAudit(HTMLParser):
    """Check common static resources separately from clickable links."""

    def __init__(self):
        super().__init__()
        self.errors = []
        self.images = 0
        self.ids = set()
        self.copy_targets = set()

    def handle_starttag(self, tag, attrs):
        fields = {k: v or "" for k, v in attrs}
        if "id" in fields:
            if fields["id"] in self.ids:
                self.errors.append("发现重复 DOM ID")
            self.ids.add(fields["id"])
        if "data-copy" in fields:
            self.copy_targets.add(fields["data-copy"])
        if tag == "img" and not ("data-zoom-target" in fields and "src" not in fields):
            self.images += 1
            if not fields.get("src", "").strip().lower().startswith("data:image/"):
                self.errors.append("图片必须内嵌为 data:image/")
        for key in ("src", "poster", "srcset", "href", "xlink:href", "data"):
            if key not in fields or (key == "data" and tag != "object"):
                continue
            value = fields[key].strip()
            if tag == "a" and key in ("href", "xlink:href"):
                if not value.startswith(("#", "https://", "http://")):
                    self.errors.append("请核对链接，仅支持页内锚点和已允许的 HTTP(S) 地址")
                continue
            if not value.startswith(("#", "data:")) or key == "srcset":
                self.errors.append(f"<{tag}> 的 {key} 可能引入外部资源，请改为单一内嵌资源")


def run_qa(html: str, allow_urls: list[str]) -> dict:
    errors = []

    # Unresolved image tokens
    leftover = re.findall(r"\{\{IMG:[^}]+\}\}", html)
    if leftover:
        errors.append(f"存在未替换的图片占位符: {leftover}")

    # Forbidden internal/AI traces
    for term in FORBIDDEN_INTERNAL_TERMS:
        if term in html:
            errors.append(f"检测到内部/AI 制作痕迹词: {term}")

    # External URLs audit
    allowed_prefixes = ["http://www.w3.org/2000/svg"] + allow_urls
    urls = re.findall(r"""https?://[^\s"'<>]+""", html, flags=re.I)
    unexpected = [u for u in urls if not any(u.startswith(p) for p in allowed_prefixes)]
    if unexpected:
        errors.append(f"检测到未授权外链（可能破坏离线可用性）: {unexpected[:10]}")

    audit = ResourceAudit()
    audit.feed(html)
    audit.close()
    errors.extend(audit.errors)

    # JavaScript syntax & innerHTML audit (if node is available)
    script_matches = re.findall(r"<script>\s*([\s\S]*?)\s*</script>", html)
    node = shutil.which("node")
    checked_ids = 0
    for idx, js in enumerate(script_matches):
        js_no_comments = re.sub(r"//.*$", "", js, flags=re.M)
        js_no_comments = re.sub(r"/\*[\s\S]*?\*/", "", js_no_comments)
        if "innerHTML" in js_no_comments or "outerHTML" in js_no_comments:
            errors.append(f"第 {idx + 1} 段 <script> 代码中存在 innerHTML/outerHTML，请改为安全的 DOM textContent 构建。")

        if node:
            res = subprocess.run(
                [node, "-e", "const fs=require('fs'); new Function(fs.readFileSync(0,'utf8'));"],
                input=js,
                text=True,
                capture_output=True,
            )
            if res.returncode != 0:
                errors.append(f"第 {idx + 1} 段 <script> JS 语法错误: {res.stderr.strip()}")

        get_ids = sorted(set(re.findall(r"""getElementById\(['"]([^'"]+)['"]\)""", js)))
        checked_ids += len(get_ids)
        missing_ids = [i for i in get_ids if i not in audit.ids]
        if missing_ids:
            errors.append(f"JS 引用的 DOM ID 不存在: {missing_ids}")

    missing_copy = sorted(audit.copy_targets - audit.ids)
    if missing_copy:
        errors.append(f"data-copy 目标 ID 不存在: {missing_copy}")

    if errors:
        raise RuntimeError("QA 质检未通过:\n- " + "\n- ".join(errors))

    return {
        "embedded_images": audit.images,
        "allowed_external_urls": len(urls),
        "checked_dom_ids": checked_ids,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Pack offline Guance customer HTML tutorial with WebP Base64 & QA")
    parser.add_argument("--src", required=True, help="Source HTML file containing {{IMG:name}} tokens")
    parser.add_argument("--keep-original", action="store_true", help="Embed original PNG/JPEG/WebP without conversion")
    parser.add_argument("--img-dir", default=".", help="Directory of PNG/JPG/WebP screenshots")
    parser.add_argument("--out", required=True, help="Output offline HTML path")
    parser.add_argument("--max-width", type=int, default=1440, help="Max image width in px (default: 1440)")
    parser.add_argument("--quality", type=int, default=88, help="WebP quality 1-100 (default: 88)")
    parser.add_argument("--allow-url", action="append", default=[], help="Allowed external reference URL prefix (repeatable)")
    args = parser.parse_args()

    if Path(args.src).resolve() == Path(args.out).resolve():
        parser.error("--out 不能覆盖源稿，请使用不同的文件名")
    if not 1 <= args.quality <= 100 or args.max_width < 1:
        parser.error("图片质量须为 1 到 100，最大宽度须大于 0")
    with open(args.src, encoding="utf-8") as f:
        html = f.read()

    tokens = sorted(set(re.findall(r"\{\{IMG:([^}]+)\}\}", html)))
    image_root = Path(args.img_dir).resolve()
    formats = {".png": "image/png", ".webp": "image/webp", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
    with tempfile.TemporaryDirectory() as tmpdir:
        for key in tokens:
            if not key.strip() or "/" in key or "\\" in key or ":" in key or key in (".", ".."):
                raise ValueError("图片占位符只允许文件名，不含目录或扩展名")
            candidates = [image_root / (key + ext) for ext in formats]
            found = next((p for p in candidates if p.is_file()), None)
            if not found:
                raise FileNotFoundError(f"找不到图片素材 {key}，请检查 --img-dir")
            if found.resolve().parent != image_root:
                raise ValueError("图片必须位于指定素材目录")
            if found.suffix != ".webp" and not args.keep_original:
                target = Path(tmpdir) / "converted.webp"
                compress_to_webp(str(found), str(target), args.max_width, args.quality)
                found = target
            b64 = base64.b64encode(found.read_bytes()).decode("ascii")
            html = html.replace("{{IMG:" + key + "}}", f"data:{formats[found.suffix]};base64,{b64}")

    stats = run_qa(html, args.allow_url)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(html)

    size_kb = os.path.getsize(args.out) / 1024
    print(f"OK! Output: {args.out} ({size_kb:.1f} KB) | Stats: {stats}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
