#!/usr/bin/env python3
"""Minimal e2e smoke: create -> generate -> edit -> export."""

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000/api'
API_KEY = sys.argv[2] if len(sys.argv) > 2 else ''


def req(method: str, path: str, payload=None):
    url = f'{BASE}{path}'
    body = None
    headers = {'Content-Type': 'application/json'}
    if API_KEY:
        headers['X-API-Key'] = API_KEY
    if payload is not None:
        body = json.dumps(payload).encode('utf-8')
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = response.read().decode('utf-8')
            return json.loads(data) if data else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode('utf-8', errors='ignore')
        raise RuntimeError(f'HTTP {exc.code} {path}: {raw}') from exc


def wait_generation(generation_id: int):
    for _ in range(120):
        data = req('GET', f'/generations/{generation_id}')
        if data['status'] in ('done', 'failed'):
            return data
        time.sleep(2)
    raise RuntimeError('generation timeout')


def wait_export(export_id: int):
    for _ in range(180):
        data = req('GET', f'/exports/{export_id}')
        if data['status'] in ('done', 'failed'):
            return data
        time.sleep(2)
    raise RuntimeError('export timeout')


def main():
    carousel = req('POST', '/carousels', {
        'title': 'Smoke carousel',
        'source_type': 'text',
        'source_payload': {'text': 'Проверка MVP: создаем карусель, редактируем, экспортируем.'},
        'slides_count': 6,
        'language': 'ru',
        'style_hint': 'Коротко и практично'
    })
    carousel_id = carousel['id']

    estimate = req('GET', f"/generations/estimate?{urllib.parse.urlencode({'carousel_id': carousel_id})}")
    print('estimate_tokens=', estimate.get('estimated_tokens'))

    generation = req('POST', '/generations', {'carousel_id': carousel_id})
    generation_final = wait_generation(generation['id'])
    if generation_final['status'] != 'done':
        raise RuntimeError(f"generation failed: {generation_final.get('error')}")

    slides = req('GET', f'/carousels/{carousel_id}/slides')
    first = slides[0]
    req('PATCH', f"/carousels/{carousel_id}/slides/{first['id']}", {
        'title': 'Smoke updated title',
        'body': first['body'][:200],
        'footer': 'CTA smoke'
    })

    req('PATCH', f'/carousels/{carousel_id}/design', {
        'template': 'Classic',
        'show_header': True,
        'show_footer': True,
        'header_text': 'Smoke header',
        'footer_text': 'Smoke footer',
        'apply_to_all': True
    })

    export = req('POST', '/exports', {
        'carousel_id': carousel_id,
        'format': 'png',
        'as_zip': True
    })
    export_final = wait_export(export['id'])
    if export_final['status'] != 'done':
        raise RuntimeError(f"export failed: {export_final.get('error')}")

    print('OK carousel_id=', carousel_id)
    print('zip_url=', export_final.get('file_url'))


if __name__ == '__main__':
    main()
