import json
import os
import subprocess
import tempfile
from typing import Any
from urllib.parse import urlparse

import httpx
from openai import AsyncOpenAI
from sqlalchemy import delete, select

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.redis import set_status
from app.models.carousel import Carousel
from app.models.generation import Generation
from app.models.slide import Slide
from app.schemas.generation import LLMSlide, LLMSlidesResponse
from app.services.storage_service import storage_service


settings = get_settings()
openai_client = AsyncOpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None


class GenerationService:
    MAX_BODY_CHARS = 520

    async def run_generation(self, generation_id: int) -> None:
        async with SessionLocal() as db:
            generation = await db.get(Generation, generation_id)
            if not generation:
                return
            carousel = await db.get(Carousel, generation.carousel_id)
            if not carousel:
                generation.status = 'failed'
                generation.error = 'Carousel not found'
                await db.commit()
                return

            generation.status = 'running'
            carousel.status = 'generating'
            await db.commit()
            await set_status(f'generation:{generation.id}', 'running')

            try:
                if not openai_client:
                    raise RuntimeError('OPENAI_API_KEY is not configured')
                source_text, source_payload_patch = await self._resolve_source_text(
                    carousel.source_type,
                    carousel.source_payload,
                )
                if source_payload_patch:
                    merged = dict(carousel.source_payload or {})
                    merged.update(source_payload_patch)
                    carousel.source_payload = merged
                llm_response, tokens = await self._call_llm(
                    source_text=source_text,
                    language=carousel.language,
                    slides_count=carousel.slides_count,
                    style_hint=carousel.style_hint,
                )

                parsed = LLMSlidesResponse.model_validate(llm_response)
                if len(parsed.slides) != carousel.slides_count:
                    raise ValueError(
                        f'LLM returned {len(parsed.slides)} slides, expected {carousel.slides_count}'
                    )

                await db.execute(delete(Slide).where(Slide.carousel_id == carousel.id))
                for raw_slide in parsed.slides:
                    slide = LLMSlide.model_validate(raw_slide)
                    body = slide.body.strip()
                    if len(body) > self.MAX_BODY_CHARS:
                        body = body[: self.MAX_BODY_CHARS - 1].rstrip() + '…'
                    db.add(
                        Slide(
                            carousel_id=carousel.id,
                            order=slide.order,
                            title=slide.title.strip(),
                            body=body,
                            footer=slide.footer.strip(),
                        )
                    )

                generation.status = 'done'
                generation.tokens_spent = tokens
                generation.error = None
                carousel.status = 'ready'
                await db.commit()
                await set_status(f'generation:{generation.id}', 'done')
            except Exception as exc:  # noqa: BLE001
                generation.status = 'failed'
                generation.error = str(exc)
                carousel.status = 'failed'
                await db.commit()
                await set_status(f'generation:{generation.id}', 'failed')

    async def _resolve_source_text(
        self,
        source_type: str,
        source_payload: dict[str, Any],
    ) -> tuple[str, dict[str, Any]]:
        if source_type == 'text':
            text = (source_payload.get('text') or '').strip()
            if not text:
                raise ValueError('source_payload.text is required for text source')
            return text, {}

        transcript = (source_payload.get('transcript') or '').strip()
        if transcript:
            theme = (source_payload.get('detected_theme') or '').strip()
            if not theme:
                theme = await self._extract_theme(transcript)
            prepared = self._compose_source_with_theme(transcript, theme)
            return prepared, {'detected_theme': theme}

        video_url = (source_payload.get('video_url') or '').strip()
        if not video_url:
            raise ValueError('source_payload.transcript or source_payload.video_url is required for video source')

        generated_transcript = await self._transcribe_video(video_url)
        if not generated_transcript:
            raise ValueError('Failed to transcribe video from source_payload.video_url')
        theme = await self._extract_theme(generated_transcript)
        prepared = self._compose_source_with_theme(generated_transcript, theme)
        return prepared, {
            'transcript': generated_transcript,
            'detected_theme': theme,
            'transcript_source': 'openai_audio',
        }

    @staticmethod
    def _compose_source_with_theme(transcript: str, theme: str) -> str:
        if theme:
            return f'Выделенная тема видео: {theme}\n\nТранскрипт:\n{transcript}'
        return transcript

    async def _extract_theme(self, transcript: str) -> str:
        if not openai_client:
            return ''
        snippet = transcript[:9000]
        response = await openai_client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {
                    'role': 'system',
                    'content': 'You extract a concise topic from transcript. Return plain text only.',
                },
                {
                    'role': 'user',
                    'content': (
                        'Определи тему видео и ключевой фокус в 1-2 предложениях. '
                        'Добавь 3-5 ключевых слов через запятую.\n\n'
                        f'Транскрипт:\n{snippet}'
                    ),
                },
            ],
            temperature=0.2,
        )
        return (response.choices[0].message.content or '').strip()

    async def _transcribe_video(self, video_url: str) -> str:
        if not openai_client:
            raise RuntimeError('OPENAI_API_KEY is not configured')
        temp_path = await self._download_video_to_temp(video_url)
        try:
            with open(temp_path, 'rb') as handle:
                result = await openai_client.audio.transcriptions.create(
                    model=settings.openai_transcription_model,
                    file=handle,
                )
            text = (getattr(result, 'text', None) or '').strip()
            return text
        finally:
            try:
                os.remove(temp_path)
            except OSError:
                pass

    async def _download_video_to_temp(self, video_url: str) -> str:
        if self._is_youtube_url(video_url):
            return self._download_youtube_audio(video_url)

        if video_url.startswith(storage_service.public_url):
            return storage_service.download_to_tempfile(video_url)

        timeout = httpx.Timeout(120.0, connect=15.0)
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            response = await client.get(video_url)
            response.raise_for_status()
            content_type = (response.headers.get('content-type') or '').lower()
            if 'video' not in content_type and 'octet-stream' not in content_type:
                raise ValueError('video_url must point to a video file')
            content_length = int(response.headers.get('content-length') or '0')
            if content_length and content_length > 100 * 1024 * 1024:
                raise ValueError('video file too large for transcription (max 100MB)')
            suffix = '.mp4'
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(response.content)
                return tmp.name

    @staticmethod
    def _is_youtube_url(url: str) -> bool:
        host = (urlparse(url).hostname or '').lower()
        return 'youtube.com' in host or 'youtu.be' in host or 'm.youtube.com' in host

    @staticmethod
    def _download_youtube_audio(video_url: str) -> str:
        with tempfile.TemporaryDirectory() as tmpdir:
            output_template = os.path.join(tmpdir, '%(id)s.%(ext)s')
            command = [
                'yt-dlp',
                '--no-playlist',
                '--restrict-filenames',
                '--extract-audio',
                '--audio-format',
                'm4a',
                '--output',
                output_template,
                video_url,
            ]
            result = subprocess.run(command, capture_output=True, text=True, timeout=180, check=False)
            if result.returncode != 0:
                stderr = (result.stderr or '').strip()
                raise ValueError(f'Failed to download YouTube audio: {stderr[:400]}')

            files = [name for name in os.listdir(tmpdir) if os.path.isfile(os.path.join(tmpdir, name))]
            if not files:
                raise ValueError('Failed to download YouTube audio: no output file')

            files.sort()
            source = os.path.join(tmpdir, files[0])
            size = os.path.getsize(source)
            if size > 100 * 1024 * 1024:
                raise ValueError('YouTube audio is too large for transcription (max 100MB)')

            suffix = '.m4a'
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as target:
                with open(source, 'rb') as src_handle:
                    target.write(src_handle.read())
                return target.name

    async def _call_llm(
        self,
        source_text: str,
        language: str,
        slides_count: int,
        style_hint: str,
    ) -> tuple[dict[str, Any], int]:
        system_prompt = (
            'You are an expert Instagram carousel copywriter. '\
            'Return strict JSON only. No markdown, no comments.'
        )
        user_prompt = (
            f'Create exactly {slides_count} slides in language "{language}". '\
            f'Style hint: "{style_hint or "neutral"}". '\
            'Each slide must fit Instagram 1080x1350 and be concise. '\
            'Use max 80 chars for title and max 500 chars for body. '\
            'Return this JSON schema: '\
            '{"slides":[{"order":1,"title":"","body":"","footer":""}]} '\
            f'Source text:\n{source_text}'
        )
        response = await openai_client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt},
            ],
            response_format={'type': 'json_object'},
            temperature=0.7,
        )
        content = response.choices[0].message.content or '{}'
        payload = json.loads(content)
        tokens_spent = response.usage.total_tokens if response.usage else 0
        return payload, tokens_spent

    async def estimate_total_tokens(self, carousel_id: str) -> int:
        async with SessionLocal() as db:
            query = select(Generation).where(Generation.carousel_id == carousel_id)
            records = (await db.execute(query)).scalars().all()
            return sum(item.tokens_spent for item in records)

    @staticmethod
    def estimate_tokens_for_carousel(carousel: Carousel) -> int:
        source_text = ''
        payload = carousel.source_payload or {}
        if carousel.source_type == 'text':
            source_text = (payload.get('text') or '').strip()
        else:
            source_text = (payload.get('transcript') or payload.get('video_url') or '').strip()
        char_budget = len(source_text) + len(carousel.style_hint or '')
        base = 280
        per_slide = 160 * max(1, carousel.slides_count)
        source_component = max(120, char_budget // 3)
        return min(12000, base + per_slide + source_component)


generation_service = GenerationService()
