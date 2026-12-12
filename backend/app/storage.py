from pathlib import Path

from .config import settings


class LocalStorage:
    name = "local"

    def _path(self, key: str) -> Path:
        p = (settings.upload_dir / key).resolve()
        if settings.upload_dir.resolve() not in p.parents:
            raise ValueError("clé invalide")
        return p

    def put(self, key: str, data: bytes, content_type: str) -> None:
        p = self._path(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)

    def get(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)


class R2Storage:
    name = "r2"

    def __init__(self):
        import boto3
        endpoint = settings.r2_endpoint_url or f"https://{settings.r2_account_id}.r2.cloudflarestorage.com"
        self.bucket = settings.r2_bucket
        self.s3 = boto3.client(
            "s3", endpoint_url=endpoint, region_name="auto",
            aws_access_key_id=settings.r2_access_key_id, aws_secret_access_key=settings.r2_secret_access_key,
        )

    def put(self, key: str, data: bytes, content_type: str) -> None:
        self.s3.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=content_type)

    def get(self, key: str) -> bytes:
        return self.s3.get_object(Bucket=self.bucket, Key=key)["Body"].read()

    def delete(self, key: str) -> None:
        self.s3.delete_object(Bucket=self.bucket, Key=key)


def r2_configured() -> bool:
    s = settings
    return bool((s.r2_account_id or s.r2_endpoint_url) and s.r2_access_key_id and s.r2_secret_access_key and s.r2_bucket)


def get_storage(name: str):
    if name == "r2":
        if not r2_configured():
            raise RuntimeError("Ce fichier est sur R2 mais les variables R2_* ne sont pas renseignées.")
        return R2Storage()
    return LocalStorage()


def active_storage():
    return get_storage("r2" if r2_configured() else "local")
