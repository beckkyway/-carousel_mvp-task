import html
import os
import tempfile
import zipfile
import base64
import mimetypes
from pathlib import Path

from playwright.async_api import async_playwright
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.redis import set_status
from app.models.carousel import Carousel
from app.models.export import Export
from app.models.slide import Slide
from app.services.figma_service import figma_service
from app.services.storage_service import storage_service


class ExportService:
    TEMPLATE_STYLES = {
        'Classic': {
            'title_weight': 700,
            'font_family': 'Georgia, serif',
            'title_size': 72,
            'body_size': 44,
            'text_color': '#111111',
            'background_color': '#ffffff',
        },
        'Bold': {
            'title_weight': 900,
            'font_family': 'Arial Black, Gadget, sans-serif',
            'title_size': 72,
            'body_size': 44,
            'text_color': '#ffffff',
            'background_color': '#111111',
        },
        'Minimal': {
            'title_weight': 500,
            'font_family': 'Helvetica, Arial, sans-serif',
            'title_size': 72,
            'body_size': 44,
            'text_color': '#222222',
            'background_color': '#f7f7f7',
        },
    }

    def __init__(self) -> None:
        self._figma_loaded = False

    async def run_export(
        self,
        export_id: int,
        image_format: str = 'png',
        slide_ids: list[int] | None = None,
        as_zip: bool = True,
    ) -> None:
        async with SessionLocal() as db:
            export = await db.get(Export, export_id)
            if not export:
                return
            carousel = await db.get(Carousel, export.carousel_id)
            if not carousel:
                export.status = 'failed'
                export.error = 'Carousel not found'
                await db.commit()
                return
            export.status = 'running'
            export.error = None
            await db.commit()
            await set_status(f'export:{export.id}', 'running')

            try:
                await self._load_figma_templates_once()
                slides = (
                    (
                        await db.execute(
                            select(Slide).where(Slide.carousel_id == carousel.id).order_by(Slide.order.asc())
                        )
                    )
                    .scalars()
                    .all()
                )
                if slide_ids:
                    id_set = set(slide_ids)
                    slides = [item for item in slides if item.id in id_set]
                if not slides:
                    raise ValueError('No slides to export')

                with tempfile.TemporaryDirectory() as tmpdir:
                    design_settings = dict(carousel.design_settings or {})
                    temp_background_path: str | None = None
                    design_settings, temp_background_path = self._prepare_design_assets(design_settings)
                    slide_overrides = design_settings.get('slide_overrides') or {}
                    slide_asset_map = self._prepare_slide_overrides_assets(slide_overrides)
                    try:
                        image_paths = await self._render_images(
                            tmpdir,
                            carousel.title,
                            slides,
                            design_settings,
                            slide_asset_map=slide_asset_map,
                            image_format=image_format,
                        )
                    finally:
                        if temp_background_path:
                            try:
                                os.remove(temp_background_path)
                            except OSError:
                                pass
                    if not as_zip and len(image_paths) == 1:
                        content_type = self._content_type(image_format)
                        uploaded = storage_service.upload_file(image_paths[0], content_type, 'exports')
                    else:
                        zip_path = os.path.join(tmpdir, f'carousel_{carousel.id}.zip')
                        with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
                            for image_path in image_paths:
                                zf.write(image_path, arcname=Path(image_path).name)
                        uploaded = storage_service.upload_file(zip_path, 'application/zip', 'exports')
                    export.status = 'done'
                    export.file_url = uploaded.file_url
                    export.error = None
                    await db.commit()
                    await set_status(f'export:{export.id}', 'done')
            except Exception as exc:  # noqa: BLE001
                export.status = 'failed'
                export.error = str(exc)
                await db.commit()
                await set_status(f'export:{export.id}', 'failed')

    def _prepare_design_assets(self, design: dict) -> tuple[dict, str | None]:
        if not isinstance(design, dict):
            return {}, None
        background_type = design.get('background_type')
        background_asset_url = design.get('background_asset_url')
        if background_type != 'asset' or not background_asset_url:
            return design, None
        try:
            local_path = storage_service.download_to_tempfile(background_asset_url)
        except Exception:  # noqa: BLE001
            return design, None
        mime, _ = mimetypes.guess_type(local_path)
        if not mime:
            mime = 'image/jpeg'
        with open(local_path, 'rb') as source:
            encoded = base64.b64encode(source.read()).decode('ascii')
        updated = dict(design)
        updated['background_asset_data_uri'] = f'data:{mime};base64,{encoded}'
        return updated, local_path

    def _prepare_slide_overrides_assets(self, slide_overrides: dict) -> dict[str, str]:
        """Download and base64-encode per-slide background images. Returns {url: data_uri}."""
        url_to_data: dict[str, str] = {}
        if not isinstance(slide_overrides, dict):
            return url_to_data
        for override in slide_overrides.values():
            if not isinstance(override, dict):
                continue
            if override.get('background_type') != 'asset':
                continue
            url = override.get('background_asset_url')
            if not url or url in url_to_data:
                continue
            try:
                local_path = storage_service.download_to_tempfile(url)
                mime, _ = mimetypes.guess_type(local_path)
                if not mime:
                    mime = 'image/jpeg'
                with open(local_path, 'rb') as f:
                    encoded = base64.b64encode(f.read()).decode('ascii')
                url_to_data[url] = f'data:{mime};base64,{encoded}'
                try:
                    os.remove(local_path)
                except OSError:
                    pass
            except Exception:  # noqa: BLE001
                pass
        return url_to_data

    async def _load_figma_templates_once(self) -> None:
        if self._figma_loaded:
            return
        if not figma_service.enabled:
            self._figma_loaded = True
            return

        try:
            payload = await figma_service.get_file()
        except Exception:  # noqa: BLE001
            self._figma_loaded = True
            return
        extracted = figma_service.extract_template_styles(payload)
        for template_name, template in extracted.items():
            if template_name not in self.TEMPLATE_STYLES:
                continue
            font_family = template.get('fontFamily')
            title_size = template.get('titleSize')
            body_size = template.get('bodySize')
            text_color = template.get('textColor')
            background_color = template.get('backgroundColor')
            if font_family:
                self.TEMPLATE_STYLES[template_name]['font_family'] = font_family
            if isinstance(title_size, int):
                self.TEMPLATE_STYLES[template_name]['title_size'] = max(24, min(140, title_size))
            if isinstance(body_size, int):
                self.TEMPLATE_STYLES[template_name]['body_size'] = max(18, min(100, body_size))
            if text_color:
                self.TEMPLATE_STYLES[template_name]['text_color'] = text_color
            if background_color:
                self.TEMPLATE_STYLES[template_name]['background_color'] = background_color
        self._figma_loaded = True

    @staticmethod
    def _content_type(image_format: str) -> str:
        if image_format == 'jpg':
            return 'image/jpeg'
        if image_format == 'webp':
            return 'image/webp'
        return 'image/png'

    async def _render_images(
        self,
        tmpdir: str,
        title: str,
        slides: list[Slide],
        design: dict,
        slide_asset_map: dict[str, str] | None = None,
        image_format: str = 'png',
    ) -> list[str]:
        output: list[str] = []
        screenshot_type = 'jpeg' if image_format == 'jpg' else image_format
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page(viewport={'width': 1080, 'height': 1350})
            for slide in slides:
                slide_html = self._build_slide_html(title, slide, design, slide_asset_map=slide_asset_map or {})
                await page.set_content(slide_html, wait_until='networkidle')
                image_path = os.path.join(tmpdir, f'{slide.order:02d}.{image_format}')
                await page.screenshot(path=image_path, type=screenshot_type, full_page=False)
                output.append(image_path)
            await browser.close()
        return output

    def _build_slide_html(
        self,
        carousel_title: str,
        slide: Slide,
        design: dict,
        slide_asset_map: dict[str, str] | None = None,
    ) -> str:
        template = design.get('template', 'Classic')
        template_style = self.TEMPLATE_STYLES.get(template, self.TEMPLATE_STYLES['Classic'])
        align = design.get('alignment', 'left')
        padding = int(design.get('padding', 24))
        show_header = bool(design.get('show_header', True))
        show_footer = bool(design.get('show_footer', True))
        header_text = (design.get('header_text') or carousel_title).strip()
        footer_text = (design.get('footer_text') or slide.footer).strip()
        layout = design.get('layout', 'text_top')
        tone = design.get('tone', 'light')
        background_type = design.get('background_type', 'color')
        background_color = design.get('background_color') or template_style.get('background_color', '#ffffff')
        background_asset_url = design.get('background_asset_url')
        background_asset_data_uri = design.get('background_asset_data_uri')
        darken = bool(design.get('darken', False))
        text_color = design.get('text_color') or template_style.get('text_color', '#111111')
        font_family = design.get('font_family') or template_style['font_family']
        title_size = int(design.get('title_size') or template_style.get('title_size', 48))
        body_size = int(design.get('body_size') or template_style.get('body_size', 26))

        # Separate colors/fonts for title and body
        title_color = design.get('title_color') or text_color
        body_color = design.get('body_color') or text_color
        title_font_family = design.get('title_font_family') or font_family
        body_font_family = design.get('body_font_family') or font_family

        if tone == 'dark':
            text_color = '#f8fafc'
            title_color = '#f8fafc'
            body_color = '#f8fafc'
            if background_type == 'color' and 'background_color' not in design:
                background_color = '#0f172a'
        elif tone == 'color':
            if background_type == 'color' and 'background_color' not in design:
                background_color = background_color or '#2dd4bf'
        elif tone == 'halftone':
            if background_type == 'color' and 'background_color' not in design:
                background_color = '#e2e8f0'

        # Check for per-slide background override
        slide_overrides = design.get('slide_overrides') or {}
        slide_override = slide_overrides.get(str(slide.order)) or {}
        slide_asset_map = slide_asset_map or {}

        if slide_override.get('background_type') == 'asset':
            override_url = slide_override.get('background_asset_url', '')
            override_data_uri = slide_asset_map.get(override_url, '')
            asset_src = override_data_uri or override_url
            if asset_src:
                background_css = f"background-image:url('{html.escape(asset_src)}');background-size:cover;background-position:center;"
            else:
                background_css = f'background:{background_color};'
        elif background_type == 'asset' and (background_asset_data_uri or background_asset_url):
            asset_url = background_asset_data_uri or background_asset_url
            background_css = f"background-image:url('{html.escape(asset_url)}');background-size:cover;background-position:center;"
        else:
            background_css = f'background:{background_color};'

        effective_title_color = '#fff' if darken else title_color
        effective_body_color = '#fff' if darken else body_color

        overlay = '<div class="overlay"></div>' if darken else ''
        header_html = f'<div class="header">{html.escape(header_text)}</div>' if show_header else ''
        footer_html = f'<div class="footer">{html.escape(footer_text)}</div>' if show_footer else ''
        side_layout = layout == 'sides'
        body_style_extra = 'max-width: 48%; margin-left: auto;' if side_layout else ''
        main_justify = {
            'text_top': 'flex-start',
            'text_bottom': 'flex-end',
            'center': 'center',
            'sides': 'center',
        }.get(layout, 'flex-start')
        if layout == 'text_bottom':
            main_order = 'order: 2;'
        else:
            main_order = ''

        return f"""
<!doctype html>
<html>
<head>
  <meta charset=\"utf-8\" />
  <style>
    * {{ box-sizing: border-box; }}
    html, body {{ margin: 0; width: 1080px; height: 1350px; }}
    body {{
      {background_css}
      font-family: {font_family};
      color: {'#fff' if darken else text_color};
      position: relative;
    }}
    .overlay {{ position: absolute; inset: 0; background: rgba(0,0,0,0.35); }}
    .wrap {{
      position: relative;
      z-index: 2;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      width: 100%;
      height: 100%;
      padding: {padding}px;
      text-align: {align};
    }}
    .header {{ font-size: 34px; opacity: 0.9; }}
    .main {{ display: flex; flex-direction: column; gap: 28px; justify-content: {main_justify}; {main_order} }}
    .title {{ font-size: {title_size}px; line-height: 1.04; font-weight: {template_style['title_weight']}; color: {effective_title_color}; font-family: {title_font_family}; }}
    .body {{ font-size: {body_size}px; line-height: 1.25; white-space: pre-wrap; color: {effective_body_color}; font-family: {body_font_family}; {body_style_extra} }}
    .footer {{ font-size: 30px; opacity: 0.92; }}
  </style>
</head>
<body>
  {overlay}
  <div class=\"wrap\">
    {header_html}
    <div class=\"main\">
      <div class=\"title\">{html.escape(slide.title)}</div>
      <div class=\"body\">{html.escape(slide.body)}</div>
    </div>
    {footer_html}
  </div>
</body>
</html>
""".strip()


export_service = ExportService()
