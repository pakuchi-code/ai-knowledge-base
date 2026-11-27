from functools import cached_property
from hashlib import file_digest
from mimetypes import guess_type
from pathlib import Path
from urllib.parse import quote

from app.shared.config.minio_config import minio_config


class MinIOGateway:
    @property
    def bucket_name(self) -> str:
        return minio_config.bucket_name

    @property
    def image_dir(self) -> str:
        return minio_config.minio_img_dir

    @cached_property
    def _client(self):
        from minio import Minio

        return Minio(
            minio_config.endpoint,
            access_key=minio_config.access_key,
            secret_key=minio_config.secret_key,
            secure=minio_config.minio_secure,
        )

    def client(self):
        return self._client

    def object_name(self, stem: str, image_name: str) -> str:
        prefix = self.image_dir.strip("/")
        return "/".join(part for part in (prefix, stem, image_name) if part)

    def build_image_url(self, stem: str, image_name: str) -> str:
        protocol = "https" if minio_config.minio_secure else "http"
        object_name = quote(self.object_name(stem, image_name), safe="/")
        return f"{protocol}://{minio_config.endpoint}/{self.bucket_name}/{object_name}"

    def upload_image(self, stem: str, path: Path) -> str:
        with path.open("rb") as image:
            digest = file_digest(image, "sha256").hexdigest()
        name = f"{digest}-{path.name}"
        media_type = guess_type(path.name)[0] or "application/octet-stream"
        self.client().fput_object(
            self.bucket_name, self.object_name(stem, name), str(path), content_type=media_type
        )
        return self.build_image_url(stem, name)


minio_gateway = MinIOGateway()
