import io
import tempfile
import uuid
from dataclasses import dataclass
from urllib.parse import urlparse

from minio import Minio
from minio.error import S3Error

from app.core.config import get_settings


@dataclass
class UploadedObject:
    object_name: str
    file_url: str


class StorageService:
    def __init__(self) -> None:
        settings = get_settings()
        self.bucket = settings.minio_bucket
        self.public_url = settings.minio_public_url.rstrip('/')
        self.client = Minio(
            endpoint=settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_secure,
        )

    def ensure_bucket(self) -> None:
        if not self.client.bucket_exists(self.bucket):
            self.client.make_bucket(self.bucket)
        import json
        policy = json.dumps({
            "Version": "2012-10-17",
            "Statement": [{
                "Effect": "Allow",
                "Principal": {"AWS": ["*"]},
                "Action": ["s3:GetObject"],
                "Resource": [f"arn:aws:s3:::{self.bucket}/*"],
            }],
        })
        self.client.set_bucket_policy(self.bucket, policy)

    def upload_bytes(self, content: bytes, content_type: str, prefix: str, filename: str) -> UploadedObject:
        self.ensure_bucket()
        ext = filename.rsplit('.', 1)[-1] if '.' in filename else 'bin'
        object_name = f"{prefix}/{uuid.uuid4()}.{ext}"
        self.client.put_object(
            bucket_name=self.bucket,
            object_name=object_name,
            data=io.BytesIO(content),
            length=len(content),
            content_type=content_type,
        )
        return UploadedObject(
            object_name=object_name,
            file_url=f"{self.public_url}/{self.bucket}/{object_name}",
        )

    def upload_file(self, path: str, content_type: str, prefix: str) -> UploadedObject:
        self.ensure_bucket()
        ext = path.rsplit('.', 1)[-1] if '.' in path else 'bin'
        object_name = f"{prefix}/{uuid.uuid4()}.{ext}"
        self.client.fput_object(
            bucket_name=self.bucket,
            object_name=object_name,
            file_path=path,
            content_type=content_type,
        )
        return UploadedObject(
            object_name=object_name,
            file_url=f"{self.public_url}/{self.bucket}/{object_name}",
        )

    def download_to_tempfile(self, file_url: str) -> str:
        """Download object from MinIO by public URL and return local tempfile path."""
        parsed = urlparse(file_url)
        expected_prefix = f'/{self.bucket}/'
        if not parsed.path.startswith(expected_prefix):
            raise ValueError('Unsupported file url for MinIO download')
        object_name = parsed.path[len(expected_prefix):]
        if not object_name:
            raise ValueError('Invalid file url object path')

        response = self.client.get_object(self.bucket, object_name)
        suffix = ''
        if '.' in object_name:
            suffix = f".{object_name.rsplit('.', 1)[-1]}"
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        try:
            for chunk in response.stream(1024 * 1024):
                tmp.write(chunk)
            tmp.flush()
            return tmp.name
        finally:
            tmp.close()
            response.close()
            response.release_conn()


storage_service = StorageService()
