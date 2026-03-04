from typing import Any

import httpx

from app.core.config import get_settings


class FigmaService:
    BASE_URL = 'https://api.figma.com/v1'

    def __init__(self) -> None:
        settings = get_settings()
        self.file_key = settings.figma_file_key
        self.token = settings.figma_token
        self._templates_cache: dict[str, dict[str, Any]] | None = None

    @property
    def enabled(self) -> bool:
        return bool(self.file_key and self.token)

    async def _get(self, path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        headers = {'X-Figma-Token': self.token}
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(f'{self.BASE_URL}{path}', headers=headers, params=params)
            response.raise_for_status()
            return response.json()

    async def get_file(self) -> dict[str, Any]:
        if not self.enabled:
            raise RuntimeError('Figma integration is disabled. Set FIGMA_TOKEN and FIGMA_FILE_KEY.')
        return await self._get(f'/files/{self.file_key}')

    async def get_frame(self, node_id: str) -> dict[str, Any]:
        if not self.enabled:
            raise RuntimeError('Figma integration is disabled. Set FIGMA_TOKEN and FIGMA_FILE_KEY.')
        return await self._get(f'/files/{self.file_key}/nodes', params={'ids': node_id})

    @staticmethod
    def _figma_color_to_hex(fill: dict[str, Any]) -> str:
        color = fill.get('color', {})
        r = round(color.get('r', 0) * 255)
        g = round(color.get('g', 0) * 255)
        b = round(color.get('b', 0) * 255)
        return f'#{r:02x}{g:02x}{b:02x}'

    def extract_template_styles(self, payload: dict[str, Any]) -> dict[str, dict[str, Any]]:
        document = payload.get('document', {})
        templates: dict[str, dict[str, Any]] = {
            'Classic': {
                'fontFamily': 'Georgia, serif',
                'titleSize': 56,
                'bodySize': 38,
                'backgroundColor': '#ffffff',
                'textColor': '#111111',
            },
            'Bold': {
                'fontFamily': 'Impact, Haettenschweiler, Arial Narrow Bold, sans-serif',
                'titleSize': 64,
                'bodySize': 42,
                'backgroundColor': '#111111',
                'textColor': '#ffffff',
            },
            'Minimal': {
                'fontFamily': 'Helvetica, Arial, sans-serif',
                'titleSize': 52,
                'bodySize': 34,
                'backgroundColor': '#f7f7f7',
                'textColor': '#222222',
            },
        }

        stack = [document]
        first_fill_hex = None
        first_font = None
        width = None
        height = None
        while stack:
            node = stack.pop()
            children = node.get('children', [])
            stack.extend(children)
            if width is None and node.get('absoluteBoundingBox'):
                box = node['absoluteBoundingBox']
                width = box.get('width')
                height = box.get('height')
            fills = node.get('fills') or []
            if first_fill_hex is None:
                for fill in fills:
                    if fill.get('type') == 'SOLID':
                        first_fill_hex = self._figma_color_to_hex(fill)
                        break
            style = node.get('style') or {}
            if first_font is None and style.get('fontFamily'):
                first_font = style.get('fontFamily')

        if first_fill_hex:
            for key in templates:
                templates[key]['backgroundColor'] = first_fill_hex
        if first_font:
            for key in templates:
                templates[key]['fontFamily'] = first_font
        if width and height:
            for key in templates:
                templates[key]['figmaFrameSize'] = {'width': width, 'height': height}

        return templates

    async def get_template_styles(self, force_refresh: bool = False) -> dict[str, dict[str, Any]]:
        if self._templates_cache is not None and not force_refresh:
            return self._templates_cache

        if not self.enabled:
            self._templates_cache = self.extract_template_styles({})
            return self._templates_cache

        payload = await self.get_file()
        self._templates_cache = self.extract_template_styles(payload)
        return self._templates_cache

    async def get_design_overrides(self, template_name: str) -> dict[str, Any]:
        templates = await self.get_template_styles()
        template = templates.get(template_name, templates.get('Classic', {}))
        return {
            'font_family': template.get('fontFamily'),
            'title_size': template.get('titleSize'),
            'body_size': template.get('bodySize'),
            'text_color': template.get('textColor'),
            'background_color': template.get('backgroundColor'),
        }


figma_service = FigmaService()
